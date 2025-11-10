# app/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField # <-- ¡Añadir SelectField!
# ¡NUEVAS IMPORTACIONES!
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, Length
from flask_login import current_user
from app.models import User
from app.utils import validar_rut # <-- ¡IMPORTAMOS TU VALIDADOR DE RUT!

class LoginForm(FlaskForm):
    # ... (Formulario de Login sin cambios) ...
    username = StringField( 'Nombre de Usuario', validators=[DataRequired(message='El nombre de usuario es obligatorio.')] )
    password = PasswordField( 'Contraseña', validators=[DataRequired(message='La contraseña es obligatoria.')] )
    remember_me = BooleanField('Recordarme')
    submit = SubmitField('Iniciar Sesión')


class UpdateAccountForm(FlaskForm):
    # ... (Formulario de Perfil sin cambios) ...
    username = StringField( 'Nombre de Usuario', validators=[DataRequired(), Length(min=4, max=80)] )
    nombre_completo = StringField( 'Nombre Completo', validators=[DataRequired(), Length(min=4, max=150)] )
    email = StringField( 'Correo Electrónico', validators=[DataRequired(), Email(message='Correo electrónico no válido.')] )
    submit_account = SubmitField('Actualizar Datos')
    def validate_username(self, username):
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('Ese nombre de usuario ya está en uso. Por favor, elija otro.')
    def validate_email(self, email):
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Ese correo electrónico ya está en uso. Por favor, elija otro.')

class ChangePasswordForm(FlaskForm):
    # ... (Formulario de Cambiar Contraseña sin cambios) ...
    password_actual = PasswordField( 'Contraseña Actual', validators=[DataRequired(message='Campo obligatorio.')] )
    password_nueva = PasswordField( 'Nueva Contraseña', validators=[ DataRequired(message='Campo obligatorio.'), Length(min=6, message='La contraseña debe tener al menos 6 caracteres.') ] )
    password_confirmar = PasswordField( 'Confirmar Nueva Contraseña', validators=[ DataRequired(message='Campo obligatorio.'), EqualTo('password_nueva', message='Las contraseñas no coinciden.') ] )
    submit_password = SubmitField('Cambiar Contraseña')


# ===========================================
# === ¡NUEVOS FORMULARIOS PARA GESTIÓN DE USUARIOS! ===
# ===========================================

class CreateUserForm(FlaskForm):
    """Formulario para crear un nuevo usuario (admin)."""
    username = StringField(
        'RUT (será el nombre de usuario)',
        validators=[DataRequired(message='El RUT es obligatorio.')]
    )
    nombre_completo = StringField(
        'Nombre Completo',
        validators=[DataRequired(message='El nombre es obligatorio.')]
    )
    email = StringField(
        'Correo Electrónico',
        validators=[DataRequired(), Email(message='Correo electrónico no válido.')]
    )
    # Creamos roles 'user' (por defecto) y 'contador'
    role = SelectField(
        'Rol',
        choices=[
            ('user', 'Usuario'), # Rol por defecto
            ('contador', 'Contador'),
            ('admin', 'Administrador')
        ],
        default='user',
        validators=[DataRequired()]
    )
    password = PasswordField(
        'Contraseña',
        validators=[
            DataRequired(),
            Length(min=6, message='La contraseña debe tener al menos 6 caracteres.')
        ]
    )
    password_confirmar = PasswordField(
        'Confirmar Contraseña',
        validators=[
            DataRequired(),
            EqualTo('password', message='Las contraseñas no coinciden.')
        ]
    )
    submit = SubmitField('Crear Usuario')

    def validate_username(self, username):
        """Valida el RUT usando utils.py y verifica que no exista."""
        es_valido, rut_o_error = validar_rut(username.data)
        if not es_valido:
            raise ValidationError(rut_o_error)
        
        # rut_o_error ahora es el RUT limpio (ej: 12345678-9)
        user = User.query.filter_by(username=rut_o_error).first()
        if user:
            raise ValidationError('Ya existe un usuario con este RUT.')

    def validate_email(self, email):
        """Valida que el email no exista."""
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Ya existe un usuario con este correo electrónico.')

class EditUserForm(FlaskForm):
    """Formulario para editar un usuario (admin)."""
    # El RUT (username) se mostrará pero no será editable
    nombre_completo = StringField(
        'Nombre Completo',
        validators=[DataRequired(message='El nombre es obligatorio.')]
    )
    email = StringField(
        'Correo Electrónico',
        validators=[DataRequired(), Email(message='Correo electrónico no válido.')]
    )
    role = SelectField(
        'Rol',
        choices=[
            ('user', 'Usuario'),
            ('contador', 'Contador'),
            ('admin', 'Administrador')
        ],
        validators=[DataRequired()]
    )
    is_active = BooleanField('Usuario Activo (habilitado)')
    submit = SubmitField('Actualizar Usuario')

    def __init__(self, original_username, original_email, *args, **kwargs):
        """Guardamos los valores originales para validarlos."""
        super(EditUserForm, self).__init__(*args, **kwargs)
        self.original_username = original_username
        self.original_email = original_email

    def validate_email(self, email):
        """Valida que el nuevo email no esté en uso por OTRO usuario."""
        if email.data != self.original_email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Ese correo electrónico ya está en uso.')