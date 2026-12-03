# Tarea 3 - Escenario 5: Controlador de carga solar Phocos CIS-MPPT
mppt_phocos = {
    "0x10": {"hardware_source": "PV_ARRAY", "max_safe_value": 150.0, "system_flag": True},
    "0x11": {"hardware_source": "BATTERY", "max_safe_value": 60.0, "system_flag": True},
    "0x15": {"hardware_source": "LOAD_RELAY", "max_safe_value": 20.0, "system_flag": False}
}

MAX_INTENTOS = 3

def buscar_registro(consulta):
    consulta = consulta.strip()
    # Busqueda por direccion hexadecimal con .get()
    datos = mppt_phocos.get(consulta.lower())
    if datos is not None:
        return consulta.lower(), datos
    # Busqueda por nombre de registro (hardware_source)
    for direccion, parametros in mppt_phocos.items():
        if parametros.get("hardware_source") == consulta.upper():
            return direccion, parametros
    return None, None

for intento in range(1, MAX_INTENTOS + 1):
    consulta = input("Ingrese direccion (ej. 0x10) o nombre de registro (ej. BATTERY): ")
    direccion, datos = buscar_registro(consulta)
    if datos is not None:
        print(f"\nRegistro encontrado en {direccion}:")
        print(f"  hardware_source : {datos.get('hardware_source', 'N/D')}")
        print(f"  max_safe_value  : {datos.get('max_safe_value', 'N/D')}")
        print(f"  system_flag     : {datos.get('system_flag', 'N/D')}")
        break
    else:
        print(f"Registro no encontrado. Intento {intento} de {MAX_INTENTOS}.\n")
else:
    print("Se alcanzo el maximo de intentos. Programa finalizado.")
