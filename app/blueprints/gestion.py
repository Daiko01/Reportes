# app/blueprints/gestion.py
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.extensions import db
from app.models import (
    Empleador, Trabajador, PlanillaMensual, AFP, ReporteResumen, CierreMensual, 
    Sindicato, CajaCompensacion, MutualSeguridad
)
from app.utils import validar_rut # <-- ¡NUEVA IMPORTACIÓN!
import datetime
from flask_login import login_required

bp = Blueprint('gestion', __name__)

MESES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'), (5, 'Mayo'), (6, 'Junio'),
    (7, 'Julio'), (8, 'Agosto'), (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre')
]

# --- (check_periodo_cerrado sin cambios) ---
def check_periodo_cerrado(empleador_id, mes, ano):
    cierre = CierreMensual.query.filter_by(
        empleador_id=empleador_id, mes=mes, ano=ano, esta_cerrado=True
    ).first()
    return cierre is not None

# --- RUTAS: Gestión de Trabajadores (¡MODIFICADAS!) ---

@bp.route("/trabajadores")
@login_required
def gestionar_trabajadores():
    trabajadores = Trabajador.query.options(db.joinedload(Trabajador.sindicato)).order_by(Trabajador.nombre).all()
    return render_template("gestionar_trabajadores.html", trabajadores=trabajadores)

@bp.route("/trabajadores/nuevo", methods=['GET', 'POST'])
@login_required
def nuevo_trabajador():
    if request.method == 'POST':
        rut_raw = request.form.get('rut') # Obtenemos el RUT "sucio"
        nombre = request.form.get('nombre')
        afp_id = request.form.get('afp_id', type=int) 
        estado_previsional = request.form.get('estado_previsional', 'Activo')
        sindicato_id = request.form.get('sindicato_id', type=int)
        tiene_cargas = (request.form.get('tiene_cargas') == 'on') 
        numero_cargas = request.form.get('numero_cargas', type=int, default=0)
        
        # --- ¡NUEVA VALIDACIÓN DE RUT! (Req 4 y 5) ---
        es_valido, rut_o_error = validar_rut(rut_raw)
        
        # Preparamos los <select> para recargar en caso de error
        afps = AFP.query.order_by(AFP.nombre).all()
        sindicatos = Sindicato.query.order_by(Sindicato.nombre).all()

        if not es_valido:
            flash(rut_o_error, 'error') # rut_o_error es el mensaje de error
            return render_template("form_trabajador.html", trabajador=request.form, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")
        
        rut_limpio_db = rut_o_error # rut_o_error es el RUT limpio (ej: 12345678-9)
        # --- Fin Validación RUT ---

        if estado_previsional == 'Pensionado': afp_id = None
        if not tiene_cargas: numero_cargas = 0 
        if sindicato_id == 0: sindicato_id = None 

        if not nombre:
            flash('Nombre es obligatorio.', 'error')
            return render_template("form_trabajador.html", trabajador=request.form, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")
        
        # ¡MODIFICADO! Usamos rut_limpio_db para la Búsqueda
        if Trabajador.query.filter_by(rut=rut_limpio_db).first():
            flash(f'Error: Ya existe un trabajador con el RUT {rut_limpio_db}.', 'error')
            return render_template("form_trabajador.html", trabajador=request.form, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")
            
        trabajador = Trabajador(
            rut=rut_limpio_db, # ¡MODIFICADO! Guardamos el RUT limpio
            nombre=nombre, afp_id=afp_id, estado_previsional=estado_previsional,
            sindicato_id=sindicato_id,
            tiene_cargas=tiene_cargas,
            numero_cargas=numero_cargas
        )
        db.session.add(trabajador); db.session.commit()
        flash('¡Trabajador creado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_trabajadores'))
    
    afps = AFP.query.order_by(AFP.nombre).all()
    sindicatos = Sindicato.query.order_by(Sindicato.nombre).all()
    return render_template("form_trabajador.html", trabajador=None, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")

@bp.route("/trabajadores/<int:id>/editar", methods=['GET', 'POST'])
@login_required
def editar_trabajador(id):
    # (La edición no permite cambiar el RUT, así que la lógica de validación no es necesaria aquí)
    trabajador = db.get_or_404(Trabajador, id)
    
    if request.method == 'POST':
        trabajador.afp_id = request.form.get('afp_id', type=int)
        trabajador.estado_previsional = request.form.get('estado_previsional', 'Activo')
        trabajador.sindicato_id = request.form.get('sindicato_id', type=int)
        trabajador.tiene_cargas = (request.form.get('tiene_cargas') == 'on')
        trabajador.numero_cargas = request.form.get('numero_cargas', type=int, default=0)

        if trabajador.estado_previsional == 'Pensionado': trabajador.afp_id = None
        if not trabajador.tiene_cargas: trabajador.numero_cargas = 0
        if trabajador.sindicato_id == 0: trabajador.sindicato_id = None
            
        db.session.commit()
        flash('¡Trabajador actualizado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_trabajadores'))
    
    afps = AFP.query.order_by(AFP.nombre).all()
    sindicatos = Sindicato.query.order_by(Sindicato.nombre).all()
    return render_template("form_trabajador.html", trabajador=trabajador, afps=afps, sindicatos=sindicatos, titulo=f"Editar {trabajador.nombre}")

# --- (eliminar_trabajador sin cambios) ---
@bp.route("/trabajadores/<int:id>/eliminar", methods=['POST'])
@login_required
def eliminar_trabajador(id):
    trabajador = db.get_or_404(Trabajador, id)
    if PlanillaMensual.query.filter_by(trabajador_id=id).count() > 0:
        flash(f'Error: No se puede eliminar a {trabajador.nombre} porque tiene planillas históricas asociadas.', 'error')
    else:
        db.session.delete(trabajador); db.session.commit()
        flash(f'¡Trabajador {trabajador.nombre} eliminado con éxito!', 'success')
    return redirect(url_for('gestion.gestionar_trabajadores'))

# --- RUTAS: Gestión de Empleadores (¡MODIFICADAS!) ---

@bp.route("/empleadores")
@login_required
def gestionar_empleadores():
    empleadores = Empleador.query.options(
        db.joinedload(Empleador.caja_compensacion), 
        db.joinedload(Empleador.mutual_seguridad)
    ).order_by(Empleador.nombre).all()
    return render_template("gestionar_empleadores.html", empleadores=empleadores)

@bp.route("/empleadores/nuevo", methods=['GET', 'POST'])
@login_required
def nuevo_empleador():
    if request.method == 'POST':
        rut_raw = request.form.get('rut') # Obtenemos el RUT "sucio"
        nombre = request.form.get('nombre')
        sucursal = request.form.get('sucursal', 'Casa Matriz')
        caja_id = request.form.get('caja_compensacion_id', type=int)
        mutual_id = request.form.get('mutual_seguridad_id', type=int)
        
        # --- ¡NUEVA VALIDACIÓN DE RUT! (Req 4 y 5) ---
        es_valido, rut_o_error = validar_rut(rut_raw)
        
        # Preparamos los <select> para recargar en caso de error
        cajas = CajaCompensacion.query.order_by(CajaCompensacion.nombre).all()
        mutuales = MutualSeguridad.query.order_by(MutualSeguridad.nombre).all()

        if not es_valido:
            flash(rut_o_error, 'error') # rut_o_error es el mensaje de error
            return render_template("form_empleador.html", empleador=request.form, empleador_data=request.form, titulo="Nuevo Empleador", cajas=cajas, mutuales=mutuales)
        
        rut_limpio_db = rut_o_error # rut_o_error es el RUT limpio (ej: 12345678-9)
        # --- Fin Validación RUT ---

        tasa_ingresada_str = request.form.get('tasa_mutual_ingresada', '0.93')
        try:
            tasa_mutual_decimal = float(tasa_ingresada_str) / 100.0
        except ValueError:
            tasa_mutual_decimal = 0.0093 

        if caja_id == 0: caja_id = None
        if mutual_id == 0: mutual_id = None

        if not nombre:
            flash('Nombre es obligatorio.', 'error')
            return render_template("form_empleador.html", empleador=request.form, empleador_data=request.form, titulo="Nuevo Empleador", cajas=cajas, mutuales=mutuales)
        
        # ¡MODIFICADO! Usamos rut_limpio_db para la Búsqueda
        if Empleador.query.filter_by(rut=rut_limpio_db).first():
            flash(f'Error: Ya existe un empleador con el RUT {rut_limpio_db}.', 'error')
            return render_template("form_empleador.html", empleador=request.form, empleador_data=request.form, titulo="Nuevo Empleador", cajas=cajas, mutuales=mutuales)
        
        empleador = Empleador(
            rut=rut_limpio_db, # ¡MODIFICADO! Guardamos el RUT limpio
            nombre=nombre, 
            sucursal=sucursal,
            caja_compensacion_id=caja_id, 
            mutual_seguridad_id=mutual_id,
            tasa_mutual_decimal=tasa_mutual_decimal
        )
        db.session.add(empleador)
        db.session.commit()
        
        flash('¡Empleador creado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_empleadores'))
    
    cajas = CajaCompensacion.query.order_by(CajaCompensacion.nombre).all()
    mutuales = MutualSeguridad.query.order_by(MutualSeguridad.nombre).all()
    empleador_default = {"tasa_mutual_decimal": 0.0093, "sucursal": "Casa Matriz"}
    return render_template("form_empleador.html", empleador=None, empleador_data=empleador_default, titulo="Nuevo Empleador", cajas=cajas, mutuales=mutuales)

@bp.route("/empleadores/<int:id>/editar", methods=['GET', 'POST'])
@login_required
def editar_empleador(id):
    # (La edición no permite cambiar el RUT, así que la lógica de validación no es necesaria aquí)
    empleador = db.get_or_404(Empleador, id)
    
    if request.method == 'POST':
        empleador.nombre = request.form.get('nombre')
        empleador.sucursal = request.form.get('sucursal', 'Casa Matriz')
        empleador.caja_compensacion_id = request.form.get('caja_compensacion_id', type=int)
        empleador.mutual_seguridad_id = request.form.get('mutual_seguridad_id', type=int)
        
        tasa_ingresada_str = request.form.get('tasa_mutual_ingresada', '0.93')
        try:
            empleador.tasa_mutual_decimal = float(tasa_ingresada_str) / 100.0
        except ValueError:
            empleador.tasa_mutual_decimal = 0.0093 

        if empleador.caja_compensacion_id == 0: empleador.caja_compensacion_id = None
        if empleador.mutual_seguridad_id == 0: empleador.mutual_seguridad_id = None

        if not empleador.nombre:
            flash('Nombre es obligatorio.', 'error')
            cajas = CajaCompensacion.query.order_by(CajaCompensacion.nombre).all()
            mutuales = MutualSeguridad.query.order_by(MutualSeguridad.nombre).all()
            return render_template("form_empleador.html", empleador=empleador, empleador_data=empleador, titulo=f"Editar {empleador.nombre}", cajas=cajas, mutuales=mutuales)
        
        db.session.commit()
        flash('¡Empleador actualizado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_empleadores'))
    
    cajas = CajaCompensacion.query.order_by(CajaCompensacion.nombre).all()
    mutuales = MutualSeguridad.query.order_by(MutualSeguridad.nombre).all()
    return render_template("form_empleador.html", empleador=empleador, empleador_data=empleador, titulo=f"Editar {empleador.nombre}", cajas=cajas, mutuales=mutuales)

# --- (Resto de las rutas: eliminar_empleador, cierre_mes, etc. sin cambios) ---
@bp.route("/empleadores/<int:id>/eliminar", methods=['POST'])
@login_required
def eliminar_empleador(id):
    empleador = db.get_or_404(Empleador, id)
    if PlanillaMensual.query.filter_by(empleador_id=id).count() > 0:
        flash(f'Error: No se puede eliminar a {empleador.nombre} porque tiene planillas históricas asociadas.', 'error')
    else:
        db.session.delete(empleador); db.session.commit()
        flash(f'¡Empleador {empleador.nombre} eliminado con éxito!', 'success')
    return redirect(url_for('gestion.gestionar_empleadores'))
@bp.route("/cierre-mes")
@login_required
def pagina_cierre_mes():
    periodos = ReporteResumen.query.order_by(ReporteResumen.ano.desc(), ReporteResumen.mes.desc(), ReporteResumen.empleador_id).all()
    lista_de_periodos = []
    for resumen in periodos:
        cierre = CierreMensual.query.filter_by(empleador_id=resumen.empleador_id, mes=resumen.mes, ano=resumen.ano).first()
        resumen.cierre = cierre 
        lista_de_periodos.append(resumen)
    return render_template("cierre_mes.html", periodos=lista_de_periodos, meses=dict(MESES))
@bp.route("/cerrar-mes", methods=['POST'])
@login_required
def cerrar_mes():
    empleador_id = request.form.get('empleador_id', type=int)
    mes = request.form.get('mes', type=int)
    ano = request.form.get('ano', type=int)
    cierre_id_str = request.form.get('cierre_id')
    cierre = None
    if cierre_id_str != 'None':
        cierre = db.get_or_404(CierreMensual, int(cierre_id_str))
    if cierre:
        cierre.esta_cerrado = True; cierre.fecha_cierre = datetime.datetime.now()
    else:
        cierre = CierreMensual(empleador_id=empleador_id, mes=mes, ano=ano, esta_cerrado=True, fecha_cierre=datetime.datetime.now())
        db.session.add(cierre)
    db.session.commit()
    flash(f'¡Período {mes}/{ano} CERRADO exitosamente!', 'success')
    return redirect(url_for('gestion.pagina_cierre_mes'))
@bp.route("/reabrir-mes", methods=['POST'])
@login_required
def reabrir_mes():
    cierre_id = request.form.get('cierre_id', type=int)
    cierre = db.get_or_404(CierreMensual, cierre_id)
    cierre.esta_cerrado = False; cierre.fecha_cierre = None 
    db.session.commit()
    flash(f'¡Período {cierre.mes}/{cierre.ano} RE-ABIERTO exitosamente!', 'warning')
    return redirect(url_for('gestion.pagina_cierre_mes'))
@bp.route("/eliminar-periodo", methods=['POST'])
@login_required
def eliminar_periodo():
    empleador_id = request.form.get('empleador_id', type=int)
    mes = request.form.get('mes', type=int)
    ano = request.form.get('ano', type=int)
    if check_periodo_cerrado(empleador_id, mes, ano):
        flash(f'Error: El período {mes}/{ano} está CERRADO. Debe re-abrirlo antes de poder eliminarlo.', 'error')
        return redirect(url_for('gestion.pagina_cierre_mes'))
    PlanillaMensual.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).delete()
    ReporteResumen.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).delete()
    CierreMensual.query.filter_by(empleador_id=empleador_id, mes=mes, ano=ano).delete()
    db.session.commit()
    flash(f'¡Período {mes}/{ano} eliminado exitosamente!', 'success')
    return redirect(url_for('gestion.pagina_cierre_mes'))