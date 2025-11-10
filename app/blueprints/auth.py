# app/blueprints/auth.py
from flask import Blueprint, render_template, redirect, url_for, flash, request
# ¡MODIFICADO! Añadir db, login_required
from flask_login import login_user, logout_user, current_user, login_required
from app.models import User
from app.extensions import db # <-- ¡NUEVO!
# ¡MODIFICADO! Importar los nuevos formularios
from app.forms import LoginForm, UpdateAccountForm, ChangePasswordForm

bp = Blueprint('auth', __name__)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    # ... (Esta función de login queda exactamente igual) ...
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Usuario o contraseña incorrectos', 'error')
            return redirect(url_for('auth.login'))
        login_user(user, remember=form.remember_me.data)
        flash('¡Inicio de sesión exitoso!', 'success')
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('main.index')
        return redirect(next_page)
    return render_template('login.html', titulo='Iniciar Sesión', form=form)


@bp.route('/logout')
def logout():
    # ... (Esta función de logout queda exactamente igual) ...
    logout_user()
    flash('Has cerrado sesión.', 'success')
    return redirect(url_for('auth.login'))


# ===========================================
# === ¡NUEVA RUTA DE PERFIL DE USUARIO! ===
# ===========================================

@bp.route('/perfil', methods=['GET', 'POST'])
@login_required
def perfil():
    """Maneja la actualización del perfil y cambio de contraseña."""
    
    # Instanciamos ambos formularios
    account_form = UpdateAccountForm()
    password_form = ChangePasswordForm()

    # --- Lógica para el Formulario de Actualizar Datos ---
    # Usamos el nombre del botón de submit para diferenciarlos
    if 'submit_account' in request.form and account_form.validate_on_submit():
        current_user.username = account_form.username.data
        current_user.nombre_completo = account_form.nombre_completo.data
        current_user.email = account_form.email.data
        db.session.commit()
        flash('¡Tu perfil ha sido actualizado!', 'success')
        return redirect(url_for('auth.perfil'))

    # --- Lógica para el Formulario de Cambiar Contraseña ---
    if 'submit_password' in request.form and password_form.validate_on_submit():
        # Primero, verificamos la contraseña actual
        if not current_user.check_password(password_form.password_actual.data):
            flash('La contraseña actual es incorrecta.', 'error')
            return redirect(url_for('auth.perfil'))
        
        # Si es correcta, guardamos la nueva contraseña
        current_user.set_password(password_form.password_nueva.data)
        db.session.commit()
        flash('¡Tu contraseña ha sido actualizada!', 'success')
        return redirect(url_for('auth.perfil'))

    # --- Lógica para la carga inicial de la página (GET) ---
    # Llenamos el formulario de datos con la info actual del usuario
    if request.method == 'GET':
        account_form.username.data = current_user.username
        account_form.nombre_completo.data = current_user.nombre_completo
        account_form.email.data = current_user.email
    
    # Renderizamos la plantilla, pasando ambos formularios
    return render_template(
        'perfil.html', 
        titulo='Mi Perfil', 
        account_form=account_form, 
        password_form=password_form
    )