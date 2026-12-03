"""Mapa de registros del controlador de carga solar Phocos CIS-MPPT.

Cada dirección hexadecimal apunta a un sub-diccionario con la fuente de
hardware, el valor máximo seguro y la bandera de sistema. Las claves internas
(``hardware_source``, ``max_safe_value`` y ``system_flag``) se conservan tal
como las define la guía de la Tarea 3 para no romper el formato de datos.
"""

from planta.configuracion import MAX_INTENTOS_CONSULTA

MAPA_MPPT = {
    "0x10": {
        "hardware_source": "PV_ARRAY",
        "max_safe_value": 150.0,
        "system_flag": True,
    },
    "0x11": {
        "hardware_source": "BATTERY",
        "max_safe_value": 60.0,
        "system_flag": True,
    },
    "0x15": {
        "hardware_source": "LOAD_RELAY",
        "max_safe_value": 20.0,
        "system_flag": False,
    },
}


def buscar_registro(consulta, mapa=MAPA_MPPT):
    """Busca un registro por dirección (``0x11``) o por nombre (``BATTERY``).

    Devuelve la tupla ``(direccion, datos)`` o ``(None, None)`` si no existe.
    Usa ``.get()`` para que una clave ausente no detenga el programa.
    """
    consulta = consulta.strip()
    datos = mapa.get(consulta.lower())
    if datos is not None:
        return consulta.lower(), datos
    for direccion, parametros in mapa.items():
        if parametros.get("hardware_source") == consulta.upper():
            return direccion, parametros
    return None, None


def describir_registro(direccion, datos):
    """Arma el texto que se muestra al encontrar un registro."""
    return (f"Registro encontrado en {direccion}:\n"
            f"  hardware_source : {datos.get('hardware_source', 'N/D')}\n"
            f"  max_safe_value  : {datos.get('max_safe_value', 'N/D')}\n"
            f"  system_flag     : {datos.get('system_flag', 'N/D')}")


def consultar_interactivo(leer=input, max_intentos=MAX_INTENTOS_CONSULTA):
    """Pide una dirección o un nombre hasta encontrarlo o agotar intentos.

    ``leer`` es la función que obtiene el texto; por defecto ``input``.
    Devuelve la dirección encontrada o ``None``.
    """
    for intento in range(1, max_intentos + 1):
        consulta = leer("Ingrese dirección (ej. 0x10) o nombre de registro "
                        "(ej. BATTERY): ")
        direccion, datos = buscar_registro(consulta)
        if datos is not None:
            print(describir_registro(direccion, datos))
            return direccion
        print(f"Registro no encontrado. Intento {intento} de "
              f"{max_intentos}.")
    print("Se alcanzó el máximo de intentos. Consulta finalizada.")
    return None
