# app/blueprints/admin.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from app.extensions import db
from app.models import User
from app.forms import CreateUserForm, EditUserForm
from app.utils import validar_rut
from flask_login import login_required, current_user
from functools import wraps

bp = Blueprint('admin', __name__, url_prefix='/admin')

# --- DECORADOR DE ROL DE ADMINISTRADOR ---
def admin_required(f):
    """
    Decorador personalizado que verifica que el usuario actual
    tenga el rol de 'admin'.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Acceso no autorizado. Requiere permisos de Administrador.', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


@bp.route('/usuarios')
@login_required
@admin_required
def gestionar_usuarios():
    """Muestra la lista de todos los usuarios para el admin."""
    usuarios = User.query.order_by(User.nombre_completo).all()
    return render_template(
        'admin/gestionar_usuarios.html', 
        titulo="Gestionar Usuarios", 
        usuarios=usuarios
    )

@bp.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
@admin_required
def crear_usuario():
    """Maneja la creación de un nuevo usuario."""
    form = CreateUserForm()
    
    if form.validate_on_submit():
        # El RUT ya fue validado y limpiado por el formulario (validate_username)
        es_valido, rut_limpio_db = validar_rut(form.username.data)
        
        user = User(
            username=rut_limpio_db, # Guardamos el RUT limpio
            nombre_completo=form.nombre_completo.data,
            email=form.email.data,
            role=form.role.data,
            is_active=True # Nuevos usuarios activos por defecto
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        
        flash(f'Usuario "{user.nombre_completo}" creado con éxito.', 'success')
        return redirect(url_for('admin.gestionar_usuarios'))

    # En caso de GET o error de validación, se renderiza el formulario
    return render_template(
        'admin/form_usuario.html', 
        titulo="Crear Nuevo Usuario", 
        form=form,
        usuario=None # Pasamos None para indicar que es 'crear'
    )

@bp.route('/usuarios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_usuario(id):
    """Maneja la edición de un usuario existente."""
    user = User.query.get_or_404(id)
    
    # Pasamos los datos originales al formulario para la validación de duplicados
    form = EditUserForm(original_username=user.username, original_email=user.email)

    if form.validate_on_submit():
        # Actualizamos los datos (el RUT/username no se puede cambiar)
        user.nombre_completo = form.nombre_completo.data
        user.email = form.email.data
        user.role = form.role.data
        
        # No permitir que el admin se deshabilite a sí mismo
        if user.id == current_user.id and not form.is_active.data:
            flash('No puede deshabilitar su propia cuenta de administrador.', 'error')
        else:
            user.is_active = form.is_active.data
            
        db.session.commit()
        flash(f'Usuario "{user.nombre_completo}" actualizado con éxito.', 'success')
        return redirect(url_for('admin.gestionar_usuarios'))

    # Método GET: Llenamos el formulario con los datos actuales
    if request.method == 'GET':
        form.nombre_completo.data = user.nombre_completo
        form.email.data = user.email
        form.role.data = user.role
        form.is_active.data = user.is_active

    return render_template(
        'admin/form_usuario.html', 
        titulo=f"Editar Usuario: {user.nombre_completo}", 
        form=form,
        usuario=user # Pasamos el usuario para diferenciar 'crear' de 'editar'
    )

@bp.route('/usuarios/<int:id>/toggle_active', methods=['POST'])
@login_required
@admin_required
def toggle_active(id):
    """Ruta para habilitar/deshabilitar un usuario (botón en la lista)."""
    user = User.query.get_or_404(id)
    
    # El admin no puede deshabilitarse a sí mismo desde aquí
    if user.id == current_user.id:
        flash('No puede deshabilitar su propia cuenta.', 'error')
        return redirect(url_for('admin.gestionar_usuarios'))
        
    user.is_active = not user.is_active
    db.session.commit()
    
    estado = "habilitado" if user.is_active else "deshabilitado"
    flash(f'Usuario "{user.nombre_completo}" ha sido {estado}.', 'success')
    return redirect(url_for('admin.gestionar_usuarios'))