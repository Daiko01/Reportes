# app/blueprints/gestion.py
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.extensions import db
from app.models import Empleador, Trabajador, PlanillaMensual, AFP, ReporteResumen, CierreMensual, Sindicato # ¡Sindicato importado!
import datetime

bp = Blueprint('gestion', __name__)

MESES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'), (5, 'Mayo'), (6, 'Junio'),
    (7, 'Julio'), (8, 'Agosto'), (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre')
]

def check_periodo_cerrado(empleador_id, mes, ano):
    cierre = CierreMensual.query.filter_by(
        empleador_id=empleador_id, mes=mes, ano=ano, esta_cerrado=True
    ).first()
    return cierre is not None

# --- RUTAS: Gestión de Trabajadores (¡MODIFICADO!) ---

@bp.route("/trabajadores")
def gestionar_trabajadores():
    # Ahora cargamos también la relación 'sindicato'
    trabajadores = Trabajador.query.options(db.joinedload(Trabajador.sindicato)).order_by(Trabajador.nombre).all()
    return render_template("gestionar_trabajadores.html", trabajadores=trabajadores)

@bp.route("/trabajadores/nuevo", methods=['GET', 'POST'])
def nuevo_trabajador():
    if request.method == 'POST':
        rut, nombre = request.form.get('rut'), request.form.get('nombre')
        afp_id = request.form.get('afp_id', type=int) 
        estado_previsional = request.form.get('estado_previsional', 'Activo')
        
        # --- ¡NUEVOS CAMPOS! ---
        sindicato_id = request.form.get('sindicato_id', type=int)
        tiene_cargas = (request.form.get('tiene_cargas') == 'on') # Checkbox
        numero_cargas = request.form.get('numero_cargas', type=int, default=0)
        
        # --- Lógica de Negocio ---
        if estado_previsional == 'Pensionado': afp_id = None
        if not tiene_cargas: numero_cargas = 0 # Si no tiene cargas, forzar 0
        if sindicato_id == 0: sindicato_id = None # Si selecciona "Sin Sindicato"

        # Validaciones (las de siempre)
        afps = AFP.query.order_by(AFP.nombre).all()
        sindicatos = Sindicato.query.order_by(Sindicato.nombre).all()
        if not rut or not nombre:
            flash('RUT y Nombre son obligatorios.', 'error')
            return render_template("form_trabajador.html", trabajador=request.form, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")
        if Trabajador.query.filter_by(rut=rut).first():
            flash(f'Error: Ya existe un trabajador con el RUT {rut}.', 'error')
            return render_template("form_trabajador.html", trabajador=request.form, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")
            
        trabajador = Trabajador(
            rut=rut, nombre=nombre, afp_id=afp_id, estado_previsional=estado_previsional,
            sindicato_id=sindicato_id,
            tiene_cargas=tiene_cargas,
            numero_cargas=numero_cargas
        )
        db.session.add(trabajador); db.session.commit()
        flash('¡Trabajador creado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_trabajadores'))
    
    # Método GET: Cargar AFPs y Sindicatos para los <select>
    afps = AFP.query.order_by(AFP.nombre).all()
    sindicatos = Sindicato.query.order_by(Sindicato.nombre).all()
    return render_template("form_trabajador.html", trabajador=None, afps=afps, sindicatos=sindicatos, titulo="Nuevo Trabajador")

@bp.route("/trabajadores/<int:id>/editar", methods=['GET', 'POST'])
def editar_trabajador(id):
    trabajador = db.get_or_404(Trabajador, id)
    
    if request.method == 'POST':
        trabajador.afp_id = request.form.get('afp_id', type=int)
        trabajador.estado_previsional = request.form.get('estado_previsional', 'Activo')
        
        # --- ¡NUEVOS CAMPOS! ---
        trabajador.sindicato_id = request.form.get('sindicato_id', type=int)
        trabajador.tiene_cargas = (request.form.get('tiene_cargas') == 'on')
        trabajador.numero_cargas = request.form.get('numero_cargas', type=int, default=0)

        # --- Lógica de Negocio ---
        if trabajador.estado_previsional == 'Pensionado': trabajador.afp_id = None
        if not trabajador.tiene_cargas: trabajador.numero_cargas = 0
        if trabajador.sindicato_id == 0: trabajador.sindicato_id = None
            
        db.session.commit()
        flash('¡Trabajador actualizado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_trabajadores'))
    
    # Método GET: Cargar AFPs y Sindicatos para los <select>
    afps = AFP.query.order_by(AFP.nombre).all()
    sindicatos = Sindicato.query.order_by(Sindicato.nombre).all()
    return render_template("form_trabajador.html", trabajador=trabajador, afps=afps, sindicatos=sindicatos, titulo=f"Editar {trabajador.nombre}")

# --- (Resto de las rutas: eliminar_trabajador, CRUD de Empleadores, Cierre de Mes... quedan EXACTAMENTE IGUAL) ---
@bp.route("/trabajadores/<int:id>/eliminar", methods=['POST'])
def eliminar_trabajador(id):
    trabajador = db.get_or_404(Trabajador, id)
    # --- MODIFICACIÓN: Revisar si tiene planillas O contratos antes de borrar ---
    # (Por ahora solo revisamos planilla)
    if PlanillaMensual.query.filter_by(trabajador_id=id).count() > 0:
        flash(f'Error: No se puede eliminar a {trabajador.nombre} porque tiene planillas históricas asociadas.', 'error')
    else:
        db.session.delete(trabajador); db.session.commit()
        flash(f'¡Trabajador {trabajador.nombre} eliminado con éxito!', 'success')
    return redirect(url_for('gestion.gestionar_trabajadores'))
@bp.route("/empleadores")
def gestionar_empleadores():
    empleadores = Empleador.query.order_by(Empleador.nombre).all()
    return render_template("gestionar_empleadores.html", empleadores=empleadores)
@bp.route("/empleadores/nuevo", methods=['GET', 'POST'])
def nuevo_empleador():
    if request.method == 'POST':
        rut, nombre = request.form.get('rut'), request.form.get('nombre')
        if not rut or not nombre:
            flash('RUT y Nombre son obligatorios.', 'error')
            return render_template("form_empleador.html", empleador=request.form, titulo="Nuevo Empleador")
        if Empleador.query.filter_by(rut=rut).first():
            flash(f'Error: Ya existe un empleador con el RUT {rut}.', 'error')
            return render_template("form_empleador.html", empleador=request.form, titulo="Nuevo Empleador")
        empleador = Empleador(rut=rut, nombre=nombre); db.session.add(empleador); db.session.commit()
        flash('¡Empleador creado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_empleadores'))
    return render_template("form_empleador.html", empleador=None, titulo="Nuevo Empleador")
@bp.route("/empleadores/<int:id>/editar", methods=['GET', 'POST'])
def editar_empleador(id):
    empleador = db.get_or_404(Empleador, id)
    if request.method == 'POST':
        empleador.rut = request.form.get('rut'); empleador.nombre = request.form.get('nombre')
        if not empleador.rut or not empleador.nombre:
            flash('RUT y Nombre son obligatorios.', 'error')
            return render_template("form_empleador.html", empleador=empleador, titulo=f"Editar {empleador.nombre}")
        db.session.commit()
        flash('¡Empleador actualizado con éxito!', 'success')
        return redirect(url_for('gestion.gestionar_empleadores'))
    return render_template("form_empleador.html", empleador=empleador, titulo=f"Editar {empleador.nombre}")
@bp.route("/empleadores/<int:id>/eliminar", methods=['POST'])
def eliminar_empleador(id):
    empleador = db.get_or_404(Empleador, id)
    if PlanillaMensual.query.filter_by(empleador_id=id).count() > 0:
        flash(f'Error: No se puede eliminar a {empleador.nombre} porque tiene planillas históricas asociadas.', 'error')
    else:
        db.session.delete(empleador); db.session.commit()
        flash(f'¡Empleador {empleador.nombre} eliminado con éxito!', 'success')
    return redirect(url_for('gestion.gestionar_empleadores'))
@bp.route("/cierre-mes")
def pagina_cierre_mes():
    periodos = ReporteResumen.query.order_by(ReporteResumen.ano.desc(), ReporteResumen.mes.desc(), ReporteResumen.empleador_id).all()
    lista_de_periodos = []
    for resumen in periodos:
        cierre = CierreMensual.query.filter_by(empleador_id=resumen.empleador_id, mes=resumen.mes, ano=resumen.ano).first()
        resumen.cierre = cierre 
        lista_de_periodos.append(resumen)
    return render_template("cierre_mes.html", periodos=lista_de_periodos, meses=dict(MESES))
@bp.route("/cerrar-mes", methods=['POST'])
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
def reabrir_mes():
    cierre_id = request.form.get('cierre_id', type=int)
    cierre = db.get_or_404(CierreMensual, cierre_id)
    cierre.esta_cerrado = False; cierre.fecha_cierre = None 
    db.session.commit()
    flash(f'¡Período {cierre.mes}/{cierre.ano} RE-ABIERTO exitosamente!', 'warning')
    return redirect(url_for('gestion.pagina_cierre_mes'))
@bp.route("/eliminar-periodo", methods=['POST'])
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