# app/models.py
from .extensions import db, bcrypt # <-- ¡MODIFICADO! Importamos bcrypt
from flask_login import UserMixin # <-- ¡NUEVO!

# --- TABLAS MAESTRAS (Caja y Mutual) ---

class CajaCompensacion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)

class MutualSeguridad(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)

# --- TABLA EMPLEADOR (MODIFICADA) ---

class Empleador(db.Model):
    """
    MODIFICADO
    Añadido campo 'sucursal'.
    """
    id = db.Column(db.Integer, primary_key=True)
    rut = db.Column(db.String(12), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    
    # ¡NUEVO CAMPO!
    sucursal = db.Column(db.String(100), nullable=True, default='Casa Matriz')

    caja_compensacion_id = db.Column(db.Integer, db.ForeignKey('caja_compensacion.id'), nullable=True)
    mutual_seguridad_id = db.Column(db.Integer, db.ForeignKey('mutual_seguridad.id'), nullable=True)
    
    tasa_mutual_decimal = db.Column(db.Float, nullable=False, default=0.0093) 
    
    caja_compensacion = db.relationship('CajaCompensacion')
    mutual_seguridad = db.relationship('MutualSeguridad')

# --- (Resto de los modelos: AFP, Sindicato, CargasTramo, Trabajador, etc. quedan igual) ---

class AFP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    comision_decimal = db.Column(db.Float, nullable=False)

class Sindicato(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    descuento = db.Column(db.Integer, nullable=False)

class CargasTramo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tramo = db.Column(db.String(1), unique=True, nullable=False)
    monto_por_carga = db.Column(db.Integer, nullable=False)
    renta_maxima = db.Column(db.Integer, nullable=False) 

class Trabajador(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rut = db.Column(db.String(12), unique=True, nullable=False)
    nombre = db.Column(db.String(150), nullable=False)
    estado_previsional = db.Column(db.String(50), default='Activo')
    
    afp_id = db.Column(db.Integer, db.ForeignKey('afp.id'), nullable=True)
    afp = db.relationship('AFP')
    
    sindicato_id = db.Column(db.Integer, db.ForeignKey('sindicato.id'), nullable=True)
    sindicato = db.relationship('Sindicato')
    
    tiene_cargas = db.Column(db.Boolean, default=False)
    numero_cargas = db.Column(db.Integer, default=0)

class PlanillaMensual(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    
    empleador_id = db.Column(db.Integer, db.ForeignKey('empleador.id'), nullable=False)
    trabajador_id = db.Column(db.Integer, db.ForeignKey('trabajador.id'), nullable=False)
    
    empleador = db.relationship('Empleador')
    trabajador = db.relationship('Trabajador')
    
    sueldo_imponible = db.Column(db.Integer, default=0)
    tipo_contrato = db.Column(db.String(50), default='Indefinido') 
    fecha_inicio = db.Column(db.Date, nullable=True)
    fecha_termino = db.Column(db.Date, nullable=True) 
    esta_finiquitado = db.Column(db.Boolean, default=False)
    fecha_finiquito = db.Column(db.Date, nullable=True) 
    
    dias_trabajados = db.Column(db.Integer, default=30)
    adicional_salud_apv = db.Column(db.Integer, default=0)
    cesantia_licencia_medica = db.Column(db.Integer, default=0)
    aportes = db.Column(db.Integer, default=0) 
    
    cotiza_cesantia_pensionado = db.Column(db.Boolean, default=False) 

    descuento_afp = db.Column(db.Integer, default=0)
    descuento_salud = db.Column(db.Integer, default=0)
    seguro_cesantia = db.Column(db.Integer, default=0) 
    sindicato = db.Column(db.Integer, default=0)
    asignacion_familiar_calculada = db.Column(db.Integer, default=0) 
    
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
        return self.aportes - self.total_descuentos + self.asignacion_familiar_calculada

class ReporteResumen(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    
    empleador_id = db.Column(db.Integer, db.ForeignKey('empleador.id'), nullable=False)
    empleador = db.relationship('Empleador')

class CierreMensual(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    esta_cerrado = db.Column(db.Boolean, default=False, nullable=False) 
    fecha_cierre = db.Column(db.DateTime, nullable=True) 
    empleador_id = db.Column(db.Integer, db.ForeignKey('empleador.id'), nullable=False)
    empleador = db.relationship('Empleador')
    __table_args__ = (db.UniqueConstraint('empleador_id', 'mes', 'ano', name='uq_cierre_periodo'),)

    # ===========================================
    # === USUARIO ===
    # ===========================================
class User(db.Model, UserMixin):
    """
    Modelo de Usuario para el login.
    El username AHORA es el RUT (sin formato).
    """
    id = db.Column(db.Integer, primary_key=True)
    # El username será el RUT (ej: 12345678-9)
    username = db.Column(db.String(12), unique=True, nullable=False)
    nombre_completo = db.Column(db.String(150), nullable=True)
    email = db.Column(db.String(150), unique=True, nullable=True)
    password_hash = db.Column(db.String(128), nullable=False)
    # Roles: 'admin', 'contador', 'user'
    role = db.Column(db.String(50), nullable=False, default='user')
    # --- ¡NUEVO CAMPO! ---
    # Esto es usado por Flask-Login para deshabilitar cuentas
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def set_password(self, password):
        """Genera un hash seguro para la contraseña y la guarda."""
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        """Verifica si la contraseña ingresada coincide con el hash."""
        return bcrypt.check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'