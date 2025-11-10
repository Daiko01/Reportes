# app/blueprints/main.py
from flask import Blueprint, render_template
from sqlalchemy import func
from app.extensions import db
from app.models import Trabajador, ReporteResumen, CierreMensual
import datetime
from flask_login import login_required

# Creamos el Blueprint
bp = Blueprint('main', __name__)

# --- RUTA DE INICIO (El Dashboard Simplificado) ---
@bp.route("/")
@login_required
def index():
    """Muestra el Dashboard principal."""
    
    # KPI 1: Total Trabajadores Activos
    total_trabajadores_activos = Trabajador.query.filter_by(
        estado_previsional='Activo'
    ).count()
    
    # KPI 2: Próximo Cierre (o Períodos Abiertos)
    total_periodos = ReporteResumen.query.count()
    total_cerrados = CierreMensual.query.filter_by(esta_cerrado=True).count()
    periodos_abiertos = total_periodos - total_cerrados

    kpis = {
        'trabajadores_activos': total_trabajadores_activos,
        'periodos_abiertos': periodos_abiertos
    }
    
    # (Quitamos la lógica del gráfico por ahora para simplificar)
    
    return render_template(
        "index.html", # <-- Flask buscará en 'app/templates/index.html'
        kpis=kpis
    )