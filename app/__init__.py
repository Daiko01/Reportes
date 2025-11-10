# app/__init__.py
from flask import Flask
from .extensions import db
import datetime # <-- Este import ya debería estar
import math

# --- IMPORTANTE: Definimos las funciones de formato ---
# (¡Sin el decorador @app.template_filter!)
def format_rut(rut_str):
    """Formatea un RUT '12345678-9' a '12.345.678-9'."""
    if not rut_str: return ""
    partes = rut_str.split('-')
    if len(partes) != 2: return rut_str
    
    cuerpo = partes[0]
    verificador = partes[1]
    
    try:
        cuerpo_formateado = f"{int(cuerpo):,}".replace(",", ".")
    except ValueError:
        cuerpo_formateado = cuerpo
        
    return f"{cuerpo_formateado}-{verificador}"

def format_numero(num):
    """Formatea un número 529000 a '529.000'."""
    if num is None: return "0"
    try:
        return f"{int(num):,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(num)

# --- Lista de Meses (Global) ---
MESES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'), (5, 'Mayo'), (6, 'Junio'),
    (7, 'Julio'), (8, 'Agosto'), (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre')
]

# --- El "Factory" de la Aplicación ---
def create_app():
    app = Flask(__name__)
    
    # Configuración de la App
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/mi_app_reportes'
    app.config['SECRET_KEY'] = 'mi_llave_secreta_para_los_mensajes'
    
    # Inicializar extensiones
    db.init_app(app)
    
    # --- ¡CORRECCIÓN! ---
    # Registramos los filtros aquí, DESPUÉS de crear 'app'
    app.jinja_env.filters['format_rut'] = format_rut
    app.jinja_env.filters['format_numero'] = format_numero
    
    # Registrar los MESES como variable global en Jinja
    app.jinja_env.globals['MESES'] = MESES
    
    # --- ¡LÍNEA AÑADIDA PARA CORREGIR EL ERROR! ---
    app.jinja_env.globals['current_year'] = datetime.datetime.now().year

    with app.app_context():
        # Importar los Blueprints
        from .blueprints import main, gestion, reportes
        
        # Registrar los Blueprints
        app.register_blueprint(main.bp)
        app.register_blueprint(gestion.bp, url_prefix='/gestion') # http://.../gestion/trabajadores
        app.register_blueprint(reportes.bp, url_prefix='/reportes') # http://.../reportes/cargar
        
        return app