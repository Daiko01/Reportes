# run.py
from app import create_app
from app.extensions import db
import math
from datetime import date 

app = create_app()

# ==================================================================
# --- ¡HELPER DE CÁLCULO AÑADIDO! ---
# (Duplicamos la lógica de cálculo de cargas aquí para que 'init-db' funcione)
# ==================================================================
def calcular_asignacion_familiar(sueldo_imponible, num_cargas, CargasTramo):
    if num_cargas == 0:
        return 0
    tramo = CargasTramo.query.filter(
        CargasTramo.renta_maxima >= sueldo_imponible
    ).order_by(CargasTramo.renta_maxima.asc()).first()
    if tramo:
        return tramo.monto_por_carga * num_cargas
    else:
        return 0 
# ==================================================================


@app.cli.command("init-db")
def init_db_command():
    
    from app.models import (
        Empleador, AFP, Sindicato, CargasTramo, 
        Trabajador, PlanillaMensual, ReporteResumen, CierreMensual,
        CajaCompensacion, MutualSeguridad
    )
    
    """Limpia y crea la base de datos con datos de ejemplo REALES."""
    db.drop_all()
    db.create_all()
    
    # 1. Llenamos las tablas de Parámetros (AFPs, Sindicatos, Tramos)
    afps = {
        'Capital': AFP(nombre="Capital", comision_decimal=0.0144),
        'Cuprum': AFP(nombre="Cuprum", comision_decimal=0.0144),
        'Habitat': AFP(nombre="Habitat", comision_decimal=0.0127),
        'Modelo': AFP(nombre="Modelo", comision_decimal=0.0058),
        'PlanVital': AFP(nombre="PlanVital", comision_decimal=0.0116),
        'Provida': AFP(nombre="Provida", comision_decimal=0.0145),
        'UNO': AFP(nombre="UNO", comision_decimal=0.0049)
    }
    db.session.add_all(afps.values())
    
    sindicatos = {
        'S5': Sindicato(nombre="Sindicato 5", descuento=13000),
        'S6': Sindicato(nombre="Sindicato 6", descuento=8000),
        'S7': Sindicato(nombre="Sindicato 7", descuento=12000)
    }
    db.session.add_all(sindicatos.values())
    
    tramos_carga = [CargasTramo(tramo="A", monto_por_carga=22007, renta_maxima=620251), CargasTramo(tramo="B", monto_por_carga=13505, renta_maxima=905941), CargasTramo(tramo="C", monto_por_carga=4267, renta_maxima=1412957), CargasTramo(tramo="D", monto_por_carga=0, renta_maxima=9999999999)]
    db.session.add_all(tramos_carga)

    # Llenamos Cajas y Mutuales
    cajas = {
        'C18': CajaCompensacion(nombre="Caja 18 de Septiembre"),
        'Araucana': CajaCompensacion(nombre="Caja La Araucana"),
        'Andes': CajaCompensacion(nombre="Caja Los Andes"),
        'Heroes': CajaCompensacion(nombre="Caja Los Héroes"),
        'INP': CajaCompensacion(nombre="I.N.P")
    }
    db.session.add_all(cajas.values())
    
    mutuales = {
        'IST': MutualSeguridad(nombre="I.S.T"),
        'ACHS': MutualSeguridad(nombre="ACHS"),
        'CChC': MutualSeguridad(nombre="Mutual CChC"),
        'ISL': MutualSeguridad(nombre="ISL")
    }
    db.session.add_all(mutuales.values())
    
    db.session.commit()

    # 2. Creamos el Empleador REAL (¡MODIFICADO!)
    emp1 = Empleador(
        rut="76.797.884-7", 
        nombre="BUSES MARGA MARGA E.I.R.L.",
        sucursal="CASA MATRIZ QUILPUÉ", # <-- ¡NUEVO CAMPO!
        caja_compensacion=cajas['Andes'], 
        mutual_seguridad=mutuales['IST'],
        tasa_mutual_decimal=0.0348 
    )
    db.session.add(emp1)

    # 3. Creamos los Trabajadores (Sin cambios)
    t_list = [
        Trabajador(rut="10.486.549-6", nombre="MUÑOZ ROSAS LUIS HUMBERTO", afp=afps['Provida'], tiene_cargas=False),
        Trabajador(rut="12.001.107-3", nombre="OLIVARES ORDENES HECTOR ALONSO", afp=afps['Habitat'], tiene_cargas=False),
        # ... (resto de trabajadores)
        Trabajador(rut="09165544-6", nombre="GONZALEZ MENESES DANILO", afp=afps['Capital'], sindicato=sindicatos['S7'], tiene_cargas=True, numero_cargas=2),
        Trabajador(rut="09365837-K", nombre="ZAMORA CRUZ JULIO LREONARDO", estado_previsional="Pensionado", afp=None, sindicato=None, tiene_cargas=False),
        Trabajador(rut="12224222-6", nombre="DIAZ DIAZ ALVARO ANΤΟΝΙΟ", afp=afps['Habitat'], sindicato=None, tiene_cargas=False),
        Trabajador(rut="13950924-2", nombre="ARACENA PARADA INESMAN PATRICIO", afp=afps['Provida'], sindicato=sindicatos['S7'], tiene_cargas=False)
    ]
    db.session.add_all(t_list)
    db.session.commit()

    # 4. Creamos la Planilla REAL de 8/2025 (Sin cambios)
    t_gonzalez = Trabajador.query.filter_by(rut="09165544-6").first()
    t_zamora = Trabajador.query.filter_by(rut="09365837-K").first()
    t_diaz = Trabajador.query.filter_by(rut="12224222-6").first()
    t_aracena = Trabajador.query.filter_by(rut="13950924-2").first()
    
    p1_asig_fam = calcular_asignacion_familiar(529000, 2, CargasTramo)
    
    p1 = PlanillaMensual(mes=8, ano=2025, empleador=emp1, trabajador=t_gonzalez, sueldo_imponible=529000, tipo_contrato="Indefinido", fecha_inicio=date(2020,1,1), dias_trabajados=30, aportes=119000, 
                          descuento_afp=round(529000 * (0.10 + 0.0144)), 
                          descuento_salud=round(529000 * 0.07), 
                          seguro_cesantia=round(529000 * 0.006), 
                          sindicato=12000, asignacion_familiar_calculada=p1_asig_fam)
                          
    p2_zam = PlanillaMensual(mes=8, ano=2025, empleador=emp1, trabajador=t_zamora, sueldo_imponible=456014, tipo_contrato="Indefinido", fecha_inicio=date(2020,1,1), dias_trabajados=17, aportes=14000, 
                           cotiza_cesantia_pensionado=True, 
                           descuento_afp=0, 
                           descuento_salud=round(456014 * 0.07), 
                           seguro_cesantia=round(456014 * 0.006), 
                           sindicato=0, asignacion_familiar_calculada=0)
                           
    p3_dia = PlanillaMensual(mes=8, ano=2025, empleador=emp1, trabajador=t_diaz, sueldo_imponible=529000, tipo_contrato="Fijo", fecha_inicio=date(2025,8,1), dias_trabajados=30, aportes=84000, 
                           descuento_afp=round(529000 * (0.10 + 0.0127)), 
                           descuento_salud=round(529000 * 0.07), 
                           seguro_cesantia=0, 
                           sindicato=0, asignacion_familiar_calculada=0)
                           
    p4_ara = PlanillaMensual(mes=8, ano=2025, empleador=emp1, trabajador=t_aracena, sueldo_imponible=529000, tipo_contrato="Indefinido", fecha_inicio=date(2020,1,1), dias_trabajados=30, aportes=68000, 
                           descuento_afp=round(529000 * (0.10 + 0.0145)), 
                           descuento_salud=round(529000 * 0.07), 
                           seguro_cesantia=round(529000 * 0.006), 
                           sindicato=12000, asignacion_familiar_calculada=0)
                           
    db.session.add_all([p1, p2_zam, p3_dia, p4_ara])
    
    # 5. Creamos el Resumen de ejemplo (8/2025) (Sin cambios)
    resumen_ago = ReporteResumen(mes=8, ano=2025, empleador_id=1)
    db.session.add(resumen_ago)
    
    db.session.commit()
    print('¡Base de datos inicializada con éxito (V15 - Campo Sucursal)!')


if __name__ == '__main__':
    app.run()