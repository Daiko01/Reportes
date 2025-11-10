# app/__init__.py
from flask import Flask
from .extensions import db, login_manager, bcrypt 
import datetime
import math

# --- (funciones format_rut, format_numero y MESES sin cambios) ---
def format_rut(rut_str):
    if not rut_str: return ""
    partes = rut_str.split('-')
    if len(partes) != 2: return rut_str
    cuerpo = partes[0]; verificador = partes[1]
    try:
        cuerpo_formateado = f"{int(cuerpo):,}".replace(",", ".")
    except ValueError:
        cuerpo_formateado = cuerpo
    return f"{cuerpo_formateado}-{verificador}"

def format_numero(num):
    if num is None: return "0"
    try:
        return f"{int(num):,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(num)

MESES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'), (5, 'Mayo'), (6, 'Junio'),
    (7, 'Julio'), (8, 'Agosto'), (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre')
]

# --- El "Factory" de la Aplicación ---
def create_app():
    app = Flask(__name__)
    
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/mi_app_reportes'
    app.config['SECRET_KEY'] = 'mi_llave_secreta_para_los_mensajes'
    
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, inicie sesión para acceder a esta página.'
    login_manager.login_message_category = 'warning'

    app.jinja_env.filters['format_rut'] = format_rut
    app.jinja_env.filters['format_numero'] = format_numero
    
    app.jinja_env.globals['MESES'] = MESES
    app.jinja_env.globals['current_year'] = datetime.datetime.now().year

    from .models import User
    @login_manager.user_loader
    def load_user(user_id):
        # Usamos 'get' para que devuelva None si el ID no existe
        # y filtramos por 'is_active' para que usuarios deshabilitados no puedan loguearse
        return User.query.get(int(user_id))

    with app.app_context():
        # Importar los Blueprints
        from .blueprints import main, gestion, reportes, auth
        from .blueprints import admin  # <-- ¡AÑADIR ESTA LÍNEA!
        
        # Registrar los Blueprints
        app.register_blueprint(main.bp)
        app.register_blueprint(gestion.bp, url_prefix='/gestion')
        app.register_blueprint(reportes.bp, url_prefix='/reportes') 
        app.register_blueprint(auth.bp)
        app.register_blueprint(admin.bp) # <-- ¡AÑADIR ESTA LÍNEA! (El prefijo '/admin' está en el blueprint)
        
        return app