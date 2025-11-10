# app/utils.py
import re

def validar_rut(rut_str):
    """
    Valida un RUT chileno.
    Devuelve (True, rut_limpio_formato_db) si es válido, 
    o (False, "mensaje de error") si no.
    """
    if not rut_str:
        return (False, "El RUT es obligatorio.")

    # 1. Limpiar el RUT de puntos y guión
    rut_limpio = rut_str.upper().replace(".", "").replace("-", "")
    
    # 2. Validar formato básico (números + K o número al final)
    if not re.match(r"^\d{7,8}[0-9K]$", rut_limpio):
        return (False, f"El formato del RUT '{rut_str}' no es válido.")

    # 3. Validar longitud (máximo 12 caracteres con formato, 9 sin formato)
    if len(rut_limpio) > 9:
         return (False, f"El RUT '{rut_str}' es demasiado largo.")

    cuerpo = rut_limpio[:-1]
    dv_ingresado = rut_limpio[-1]

    # 4. Calcular Dígito Verificador
    try:
        suma = 0
        multiplo = 2
        for d in reversed(cuerpo):
            suma += int(d) * multiplo
            multiplo = (multiplo + 1) if multiplo < 7 else 2
        
        dv_calculado = 11 - (suma % 11)
        
        if dv_calculado == 11:
            dv_final = "0"
        elif dv_calculado == 10:
            dv_final = "K"
        else:
            dv_final = str(dv_calculado)

        # 5. Comparar y devolver
        if dv_ingresado == dv_final:
            # Éxito: Devolvemos el RUT en formato de almacenamiento (ej: 12345678-9)
            rut_formato_db = f"{cuerpo}-{dv_ingresado}"
            return (True, rut_formato_db)
        else:
            return (False, f"El RUT '{rut_str}' no es válido (dígito verificador incorrecto).")
    
    except ValueError:
        return (False, "Error al calcular el dígito verificador (caracteres no numéricos).")
    except Exception as e:
        return (False, f"Error inesperado al validar RUT: {e}")