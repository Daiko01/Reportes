# app/models.py
from .extensions import db

# --- TABLAS MAESTRAS (Datos que no cambian a menudo) ---

class Empleador(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rut = db.Column(db.String(12), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)

class AFP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    comision_decimal = db.Column(db.Float, nullable=False)

class Sindicato(db.Model):
    """
    ¡NUEVA TABLA!
    Parametriza los sindicatos y sus descuentos.
    """
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    descuento = db.Column(db.Integer, nullable=False)

class CargasTramo(db.Model):
    """
    ¡NUEVA TABLA!
    Parametriza los tramos de Asignación Familiar.
    """
    id = db.Column(db.Integer, primary_key=True)
    tramo = db.Column(db.String(1), unique=True, nullable=False)
    monto_por_carga = db.Column(db.Integer, nullable=False)
    renta_maxima = db.Column(db.Integer, nullable=False) # Límite superior de este tramo

class Trabajador(db.Model):
    """
    MODIFICADO
    Ahora incluye Sindicato (por ID) y Cargas Familiares.
    """
    id = db.Column(db.Integer, primary_key=True)
    rut = db.Column(db.String(12), unique=True, nullable=False)
    nombre = db.Column(db.String(150), nullable=False)
    estado_previsional = db.Column(db.String(50), default='Activo')
    
    # Conexión a AFP
    afp_id = db.Column(db.Integer, db.ForeignKey('afp.id'), nullable=True)
    afp = db.relationship('AFP')
    
    # --- CAMPOS MODIFICADOS ---
    # ELIMINADOS: es_sindicalizado, monto_cuota_sindical
    
    # AÑADIDO: Conexión a Sindicato
    sindicato_id = db.Column(db.Integer, db.ForeignKey('sindicato.id'), nullable=True)
    sindicato = db.relationship('Sindicato')
    
    # AÑADIDO: Cargas Familiares
    tiene_cargas = db.Column(db.Boolean, default=False)
    numero_cargas = db.Column(db.Integer, default=0)

# --- TABLAS DE MOVIMIENTOS (Datos que cambian cada mes) ---

class PlanillaMensual(db.Model):
    """
    ¡MODIFICADO PROFUNDAMENTE!
    Esta tabla ahora contiene TODOS los datos variables Y contractuales
    de un trabajador para un mes específico.
    """
    id = db.Column(db.Integer, primary_key=True)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    
    empleador_id = db.Column(db.Integer, db.ForeignKey('empleador.id'), nullable=False)
    trabajador_id = db.Column(db.Integer, db.ForeignKey('trabajador.id'), nullable=False)
    
    empleador = db.relationship('Empleador')
    trabajador = db.relationship('Trabajador')
    
    # --- NUEVOS CAMPOS (Puntos 1.3, 1.5, 1.6) ---
    sueldo_imponible = db.Column(db.Integer, default=0)
    tipo_contrato = db.Column(db.String(50), default='Indefinido') # "Fijo" o "Indefinido"
    fecha_inicio = db.Column(db.Date, nullable=True)
    fecha_termino = db.Column(db.Date, nullable=True) # Nulo si es Indefinido
    esta_finiquitado = db.Column(db.Boolean, default=False)
    fecha_finiquito = db.Column(db.Date, nullable=True) # Nulo si no está finiquitado
    
    # --- CAMPOS VARIABLES (Punto de tu aclaración) ---
    dias_trabajados = db.Column(db.Integer, default=30)
    adicional_salud_apv = db.Column(db.Integer, default=0)
    cesantia_licencia_medica = db.Column(db.Integer, default=0)
    aportes = db.Column(db.Integer, default=0) 
    
    # --- NUEVO CAMPO (Punto 1.4) ---
    cotiza_cesantia_pensionado = db.Column(db.Boolean, default=False) # Checkbox manual para pensionados

    # --- CAMPOS CALCULADOS (¡AUTOMÁTICOS!) ---
    # Estos se calculan y guardan en el backend
    descuento_afp = db.Column(db.Integer, default=0)
    descuento_salud = db.Column(db.Integer, default=0)
    seguro_cesantia = db.Column(db.Integer, default=0) # El 0.6% del trabajador
    sindicato = db.Column(db.Integer, default=0)
    
    # ¡NUEVO CAMPO! Asignación familiar por este trabajador
    asignacion_familiar_calculada = db.Column(db.Integer, default=0) 
    
    # --- Propiedades (Cálculos en Python) ---
    @property
    def total_descuentos(self):
        return (
            self.descuento_afp +
            self.descuento_salud +
            self.adicional_salud_apv +
            self.seguro_cesantia +
            self.sindicato +
            self.cesantia_licencia_medica
        )
    
    @property
    def saldo(self):
        # Aportes - Descuentos + Asignación (que es un abono)
        return self.aportes - self.total_descuentos + self.asignacion_familiar_calculada

class ReporteResumen(db.Model):
    """
    MODIFICADO
    Ahora es solo un "marcador" para saber que un período existe.
    No almacena ningún cálculo ni dato manual.
    """
    id = db.Column(db.Integer, primary_key=True)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    
    empleador_id = db.Column(db.Integer, db.ForeignKey('empleador.id'), nullable=False)
    empleador = db.relationship('Empleador')

class CierreMensual(db.Model):
    """
    SIN CAMBIOS
    Sigue siendo nuestro candado maestro.
    """
    id = db.Column(db.Integer, primary_key=True)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    esta_cerrado = db.Column(db.Boolean, default=False, nullable=False) 
    fecha_cierre = db.Column(db.DateTime, nullable=True) 
    empleador_id = db.Column(db.Integer, db.ForeignKey('empleador.id'), nullable=False)
    empleador = db.relationship('Empleador')
    __table_args__ = (db.UniqueConstraint('empleador_id', 'mes', 'ano', name='uq_cierre_periodo'),)