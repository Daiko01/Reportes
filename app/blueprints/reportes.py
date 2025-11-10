# app/blueprints/reportes.py
from flask import (
    Blueprint, render_template, make_response, request, redirect, url_for, 
    flash, send_file, current_app
)
from app.extensions import db
from app.models import (
    Empleador, Trabajador, PlanillaMensual, AFP, ReporteResumen, CierreMensual,
    Sindicato, CargasTramo,
    MutualSeguridad, CajaCompensacion 
)
from weasyprint import HTML, CSS
import datetime
import math
import io       
import zipfile  
# ¡NUEVO! Importar joinedload
from sqlalchemy.orm import joinedload
from flask_login import login_required
bp = Blueprint('reportes', __name__)

MESES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'), (5, 'Mayo'), (6, 'Junio'),
    (7, 'Julio'), (8, 'Agosto'), (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre')
]

# --- (Funciones helper get_mes_anterior, check_periodo_cerrado, calcular_asignacion_familiar sin cambios) ---
def get_mes_anterior(mes, ano):
    if mes == 1: return 12, ano - 1
    else: return mes - 1, ano
def check_periodo_cerrado(empleador_id, mes, ano):
    cierre = CierreMensual.query.filter_by(
        empleador_id=empleador_id, mes=mes, ano=ano, esta_cerrado=True
    ).first()
    return cierre is not None
def calcular_asignacion_familiar(sueldo_imponible, num_cargas):
    if num_cargas == 0: return 0
    tramo = CargasTramo.query.filter(CargasTramo.renta_maxima >= sueldo_imponible).order_by(CargasTramo.renta_maxima.asc()).first()
    if tramo: return tramo.monto_por_carga * num_cargas
    else: return 0 

# --- (Rutas /generar-reporte-redirect, /masivos, /cargar, /cargar/grid, /editar/grid sin cambios) ---
@bp.route("/generar-reporte-redirect", methods=["POST"])
@login_required
def generar_reporte_redirect():
    if request.method == 'POST':
        empleador_id = request.form.get('empleador_id', type=int)
        mes = request.form.get('mes', type=int)
        ano = request.form.get('ano', type=int)
        if not empleador_id or not mes or not ano:
            flash('Error: Debe seleccionar un empleador, mes y año.', 'error')
            return redirect(url_for('main.index'))
        return redirect(url_for('reportes.generar_reporte_pdf', empleador_id=empleador_id, ano=ano, mes=mes))
    return redirect(url_for('main.index'))
@bp.route("/masivos", methods=['GET', 'POST'])
@login_required
def reportes_masivos():
    if request.method == 'POST':
        mes = request.form.get('mes', type=int)
        ano = request.form.get('ano', type=int)
        if not mes or not ano:
            flash('Debe seleccionar un Mes y un Año.', 'error')
            return redirect(url_for('reportes.reportes_masivos'))
        empleador_ids_query = db.session.query(PlanillaMensual.empleador_id).filter_by(mes=mes, ano=ano).distinct()
        empleador_ids = [id_tupla[0] for id_tupla in empleador_ids_query.all()]
        if not empleador_ids:
            flash(f'No se encontraron reportes para el período {mes}/{ano}.', 'info')
            return redirect(url_for('reportes.reportes_masivos'))
        empleadores_encontrados = Empleador.query.filter(Empleador.id.in_(empleador_ids)).order_by(Empleador.nombre).all()
        return render_template("reportes_masivos_resultados.html", empleadores=empleadores_encontrados, mes=mes, ano=ano, mes_nombre=dict(MESES).get(mes))
    hoy = datetime.date.today()
    return render_template("reportes_masivos_form.html", meses=MESES, mes_actual=hoy.month, ano_actual=hoy.year)
@bp.route("/cargar", methods=['GET', 'POST'])
@login_required
def cargar_lote_selector():
    if request.method == 'POST':
        empleador_id = request.form.get('empleador_id', type=int)
        mes = request.form.get('mes', type=int)
        ano = request.form.get('ano', type=int)
        if not empleador_id or not mes or not ano:
            flash('Debe seleccionar Empleador, Mes y Año.', 'error')
            return redirect(url_for('reportes.cargar_lote_selector'))
        if check_periodo_cerrado(empleador_id, mes, ano):
            mes_nombre = dict(MESES).get(mes, mes)
            flash(f"Período Cerrado. La planilla de {mes_nombre}/{ano} no se puede modificar. " \
                  f"Para editarla, vaya a 'Gestionar' -> 'Cerrar/Re-abrir Mes' y haga clic en [Re-abrir].", 'error')
            return redirect(url_for('reportes.cargar_lote_selector'))
        existentes = PlanillaMensual.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).count()
        if existentes > 0:
            return redirect(url_for('reportes.editar_lote_grid', empleador_id=empleador_id, mes=mes, ano=ano))
        else:
            return redirect(url_for('reportes.cargar_lote_grid', empleador_id=empleador_id, mes=mes, ano=ano))
    empleadores = Empleador.query.all()
    hoy = datetime.date.today()
    return render_template("cargar_lote_selector.html", empleadores=empleadores, meses=MESES, mes_actual=hoy.month, ano_actual=hoy.year)
@bp.route("/cargar/grid/<int:empleador_id>/<int:mes>/<int:ano>")
@login_required
def cargar_lote_grid(empleador_id, mes, ano):
    empleador = db.get_or_404(Empleador, empleador_id)
    mes_ant, ano_ant = get_mes_anterior(mes, ano)
    planillas_anteriores = PlanillaMensual.query.filter_by(empleador_id=empleador_id, mes=mes_ant, ano=ano_ant).all()
    trabajadores_a_cargar = [p.trabajador for p in planillas_anteriores]
    todos_los_trabajadores = Trabajador.query.order_by(Trabajador.nombre).all()
    return render_template(
        "cargar_lote_grid.html",
        empleador=empleador, mes=mes, ano=ano,
        trabajadores_a_cargar=trabajadores_a_cargar,
        todos_los_trabajadores=todos_los_trabajadores,
        mes_anterior=f"{mes_ant}/{ano_ant}"
    )
@bp.route("/editar/grid/<int:empleador_id>/<int:mes>/<int:ano>")
@login_required
def editar_lote_grid(empleador_id, mes, ano):
    if check_periodo_cerrado(empleador_id, mes, ano):
        flash(f'Error: El período {mes}/{ano} está CERRADO.', 'error')
        return redirect(url_for('reportes.cargar_lote_selector'))
    empleador = db.get_or_404(Empleador, empleador_id)
    planillas_guardadas = PlanillaMensual.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).all()
    if not planillas_guardadas:
        flash(f'Error: Faltan datos de planilla para {mes}/{ano}. Por favor, elimine y recargue el período.', 'error')
        return redirect(url_for('gestion.pagina_cierre_mes'))
    todos_los_trabajadores = Trabajador.query.order_by(Trabajador.nombre).all()
    return render_template(
        "editar_lote_grid.html",
        empleador=empleador, mes=mes, ano=ano,
        planillas_guardadas=planillas_guardadas,
        todos_los_trabajadores=todos_los_trabajadores
    )

# --- (Función guardar_logica_planilla y rutas /guardar-lote, /actualizar-lote sin cambios) ---
def guardar_logica_planilla(empleador_id, mes, ano):
    trabajador_ids = request.form.getlist('trabajador_id')
    if not trabajador_ids:
        flash('No se enviaron trabajadores para guardar.', 'error')
        return None 
    nuevos_registros = []
    for id_str in trabajador_ids:
        trabajador_id = int(id_str)
        trabajador = db.get_or_404(Trabajador, trabajador_id)
        sueldo_imponible = request.form.get(f'sueldo_imponible_{trabajador_id}', type=int, default=0)
        tipo_contrato = request.form.get(f'tipo_contrato_{trabajador_id}', 'Indefinido')
        fecha_inicio_str = request.form.get(f'fecha_inicio_{trabajador_id}')
        fecha_termino_str = request.form.get(f'fecha_termino_{trabajador_id}')
        dias_trabajados = request.form.get(f'dias_trabajados_{trabajador_id}', type=int, default=30)
        aportes = request.form.get(f'aportes_{trabajador_id}', type=int, default=0)
        adicional_salud_apv = request.form.get(f'adicional_salud_apv_{trabajador_id}', type=int, default=0)
        cesantia_licencia_medica = request.form.get(f'cesantia_licencia_medica_{trabajador_id}', type=int, default=0)
        cotiza_cesantia_pensionado = (request.form.get(f'cotiza_cesantia_pensionado_{trabajador_id}') == 'on')
        fecha_inicio = datetime.datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date() if fecha_inicio_str else None
        fecha_termino = datetime.datetime.strptime(fecha_termino_str, '%Y-%m-%d').date() if fecha_termino_str else None
        if tipo_contrato == 'Indefinido': fecha_termino = None
        calc_descuento_salud = math.ceil(sueldo_imponible * 0.07)
        calc_descuento_afp = 0
        if trabajador.afp and trabajador.estado_previsional == 'Activo':
            calc_descuento_afp = int(sueldo_imponible * (0.10 + trabajador.afp.comision_decimal)+0.5)
        calc_seguro_cesantia = 0
        if tipo_contrato == 'Indefinido':
            if trabajador.estado_previsional != 'Pensionado' or cotiza_cesantia_pensionado:
                calc_seguro_cesantia = math.ceil(sueldo_imponible * 0.006)
        calc_sindicato = 0
        if trabajador.sindicato:
            calc_sindicato = trabajador.sindicato.descuento
        calc_asignacion_familiar = 0
        if trabajador.tiene_cargas:
            calc_asignacion_familiar = calcular_asignacion_familiar(sueldo_imponible, trabajador.numero_cargas)
        nuevo_registro = PlanillaMensual(
            empleador_id=empleador_id, trabajador_id=trabajador_id, mes=mes, ano=ano,
            sueldo_imponible=sueldo_imponible, tipo_contrato=tipo_contrato,
            fecha_inicio=fecha_inicio, fecha_termino=fecha_termino,
            dias_trabajados=dias_trabajados, aportes=aportes,
            adicional_salud_apv = adicional_salud_apv,
            cesantia_licencia_medica = cesantia_licencia_medica,
            cotiza_cesantia_pensionado=cotiza_cesantia_pensionado,
            descuento_afp=calc_descuento_afp, descuento_salud=calc_descuento_salud,
            seguro_cesantia=calc_seguro_cesantia, sindicato=calc_sindicato,
            asignacion_familiar_calculada=calc_asignacion_familiar
        )
        nuevos_registros.append(nuevo_registro)
    db.session.add_all(nuevos_registros)
    resumen = ReporteResumen(empleador_id=empleador_id, mes=mes, ano=ano)
    db.session.add(resumen)
    return len(nuevos_registros) 
@bp.route("/guardar-lote", methods=['POST'])
@login_required
def guardar_lote():
    empleador_id = request.form.get('empleador_id', type=int)
    mes = request.form.get('mes', type=int)
    ano = request.form.get('ano', type=int)
    if check_periodo_cerrado(empleador_id, mes, ano):
        flash(f'Error: El período {mes}/{ano} está CERRADO.', 'error')
        return redirect(url_for('reportes.cargar_lote_selector'))
    num_registros = guardar_logica_planilla(empleador_id, mes, ano)
    if num_registros is None: 
        return redirect(url_for('reportes.cargar_lote_grid', empleador_id=empleador_id, mes=mes, ano=ano))
    db.session.commit()
    flash(f'¡Éxito! Se guardaron {num_registros} registros y el resumen para {mes}/{ano}.', 'success')
    return redirect(url_for('reportes.cargar_lote_selector'))
@bp.route("/actualizar-lote", methods=['POST'])
@login_required
def actualizar_lote():
    empleador_id = request.form.get('empleador_id', type=int)
    mes = request.form.get('mes', type=int)
    ano = request.form.get('ano', type=int)
    if check_periodo_cerrado(empleador_id, mes, ano):
        flash(f'Error: El período {mes}/{ano} se cerró mientras editaba.', 'error')
        return redirect(url_for('reportes.cargar_lote_selector'))
    PlanillaMensual.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).delete()
    ReporteResumen.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).delete()
    num_registros = guardar_logica_planilla(empleador_id, mes, ano)
    if num_registros is None:
        return redirect(url_for('reportes.editar_lote_grid', empleador_id=empleador_id, mes=mes, ano=ano))
    db.session.commit()
    flash(f'¡Éxito! Período {mes}/{ano} ACTUALIZADO correctamente.', 'success')
    return redirect(url_for('reportes.cargar_lote_selector'))

# --- Lógica de generación de PDF (¡MODIFICADA!) ---
def _generar_pdf_bytes(empleador_id, ano, mes):
    """
    Función interna que genera los bytes de un PDF para un empleador/período.
    Devuelve (pdf_bytes, empleador) o (None, None) si falla.
    """
    # ¡MODIFICADO! Usamos joinedload para cargar Caja y Mutual junto con Empleador
    empleador = Empleador.query.options(
        db.joinedload(Empleador.caja_compensacion),
        db.joinedload(Empleador.mutual_seguridad)
    ).get_or_404(empleador_id)
    
    registros = PlanillaMensual.query.filter_by(empleador_id=empleador_id, ano=ano, mes=mes).order_by(PlanillaMensual.id).all()
    resumen_marcador = ReporteResumen.query.filter_by(empleador_id=empleador_id, ano=ano, mes=mes).first() 
    
    if not registros or not resumen_marcador:
        return None, None

    # 1. Totales de la Tabla (Sin cambios)
    totales_tabla = {
        'sueldo_imponible': sum(r.sueldo_imponible for r in registros),
        'descuento_afp': sum(r.descuento_afp for r in registros),
        'descuento_salud': sum(r.descuento_salud for r in registros),
        'adicional_salud_apv': sum(r.adicional_salud_apv for r in registros),
        'seguro_cesantia': sum(r.seguro_cesantia for r in registros),
        'sindicato': sum(r.sindicato for r in registros),
        'cesantia_licencia_medica': sum(r.cesantia_licencia_medica for r in registros),
        'total_descuentos': sum(r.total_descuentos for r in registros),
        'aportes': sum(r.aportes for r in registros),
        'saldo': sum(r.saldo for r in registros),
        'asignacion_familiar_calculada': sum(r.asignacion_familiar_calculada for r in registros),
    }
    
    # 2. Cálculos del Resumen Final (Sin cambios)
    total_imponible = totales_tabla['sueldo_imponible']
    total_imponible_sis = sum(
        r.sueldo_imponible for r in registros 
        if r.trabajador.estado_previsional != 'Pensionado'
    )
    TASA_SIS_PRIMA = 0.0188; TASA_CAP_IND = 0.001; TASA_EXP_VIDA = 0.009
    tasa_mutual_actual = empleador.tasa_mutual_decimal
    calc_aporte_patronal = math.floor(total_imponible * tasa_mutual_actual)
    total_imponible_fijo = sum(r.sueldo_imponible for r in registros if r.tipo_contrato == 'Fijo')
    total_imponible_indefinido = total_imponible - total_imponible_fijo
    calc_cesantia_fijo = math.floor(total_imponible_fijo * 0.03)
    calc_cesantia_indefinido = math.floor(total_imponible_indefinido * 0.024)
    calc_seguro_cesantia_patronal = calc_cesantia_fijo + calc_cesantia_indefinido
    calc_sis_prima = math.floor(total_imponible_sis * TASA_SIS_PRIMA)
    calc_capitalizacion_individual = math.floor(total_imponible_sis * TASA_CAP_IND)
    calc_expectativa_vida = math.floor(total_imponible_sis * TASA_EXP_VIDA)
    calc_sis = calc_capitalizacion_individual + calc_expectativa_vida
    sub_total_desc_tabla = totales_tabla['total_descuentos']
    sub_total_desc_final = (
        sub_total_desc_tabla + calc_aporte_patronal + calc_sis_prima + 
        calc_seguro_cesantia_patronal + calc_capitalizacion_individual + calc_expectativa_vida
    )
    aportes_conductor = totales_tabla['aportes']
    saldos_positivos = sum(r.saldo for r in registros if r.saldo > 0)
    total_descuentos_final = sub_total_desc_final  - aportes_conductor  + saldos_positivos
    total_asignacion = totales_tabla['asignacion_familiar_calculada']
    leyes_sociales_empleado = totales_tabla['total_descuentos'] - totales_tabla['sindicato']
    leyes_sociales_empleador = (
        calc_sis_prima + calc_seguro_cesantia_patronal + 
        calc_capitalizacion_individual + calc_expectativa_vida
    )
    total_leyes_sociales = (
        leyes_sociales_empleado + 
        leyes_sociales_empleador +
        calc_aporte_patronal - 
        total_asignacion
    )
    calculos_pie = {
        'sub_total_desc_tabla': sub_total_desc_tabla,
        'aporte_patronal': calc_aporte_patronal, 
        'sis': calc_sis_prima,
        'seguro_cesantia_patronal': calc_seguro_cesantia_patronal,
        'capitalizacion_individual': calc_capitalizacion_individual,
        'expectativa_vida': calc_expectativa_vida,
        'sub_total_desc_pie': sub_total_desc_final,
        'aportes_conductor': aportes_conductor,
        'saldos_positivos': saldos_positivos,
        'total_descuentos_final': total_descuentos_final,
        'asignacion_familiar': total_asignacion,
        'sindicato': totales_tabla['sindicato'],
        'total_leyes_sociales': total_leyes_sociales,
        'tasa_mutual_aplicada_porc': tasa_mutual_actual * 100 
    }
    
    # 3. Renderizado (Sin cambios)
    datos_reporte = {
        "empleador": empleador, "registros": registros, "resumen": calculos_pie,
        "mes_nombre": datetime.date(1900, mes, 1).strftime('%B').capitalize(),
        "ano": ano, "fecha_emision": datetime.datetime.now().strftime("%d/%m/%Y"),
        "hora_emision": datetime.datetime.now().strftime("%H:%M"),
        "totales": totales_tabla, 
    }
    
    html_renderizado = render_template("reporte_template.html", **datos_reporte)
    # ¡Importante! 'style.css' se renderiza desde app/templates/style.css
    css_string = render_template("style.css") 
    css = CSS(string=css_string)
    pdf_bytes = HTML(string=html_renderizado, base_url="app/templates").write_pdf(stylesheets=[css])
    
    return pdf_bytes, empleador

# --- (Ruta /pdf/<id> y /masivos/descargar-lote sin cambios) ---
@bp.route("/pdf/<int:empleador_id>/<int:ano>/<int:mes>")
@login_required
def generar_reporte_pdf(empleador_id, ano, mes):
    pdf_bytes, empleador = _generar_pdf_bytes(empleador_id, ano, mes)
    if not pdf_bytes:
        flash(f'No se encontraron datos de planilla o de resumen para {mes}/{ano}.', 'error')
        return redirect(url_for('main.index'))
    response = make_response(pdf_bytes)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=reporte_{ano}_{mes}.pdf'
    return response
@bp.route("/masivos/descargar-lote", methods=["POST"])
@login_required
def descargar_reportes_masivos_zip():
    try:
        mes = request.form.get('mes', type=int)
        ano = request.form.get('ano', type=int)
        empleador_ids = request.form.getlist('empleador_ids[]')
        if not mes or not ano or not empleador_ids:
            return "Error: Faltan datos (mes, año o empleadores).", 400
        memory_file = io.BytesIO()
        with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            for emp_id in empleador_ids:
                pdf_bytes, empleador = _generar_pdf_bytes(int(emp_id), ano, mes)
                if pdf_bytes and empleador:
                    filename = f"Reporte_{empleador.nombre.replace(' ', '_')}_{mes}_{ano}.pdf"
                    zf.writestr(filename, pdf_bytes)
        memory_file.seek(0)
        zip_filename = f"Reportes_Masivos_{mes}_{ano}.zip"
        return send_file(
            memory_file,
            download_name=zip_filename,
            as_attachment=True,
            mimetype='application/zip'
        )
    except Exception as e:
        current_app.logger.error(f"Error al generar ZIP: {e}")
        return "Error interno al generar el archivo ZIP.", 500