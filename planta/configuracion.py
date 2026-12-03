"""Umbrales de operación compartidos por los módulos de la planta.

Convención de nombres: cada magnitud física lleva su unidad como sufijo
(``_V`` voltios, ``_A`` amperios). Las constantes van en mayúsculas y las
variables en minúsculas con el mismo sufijo (``voltaje_v``, ``corriente_a``).
"""

# Banco de baterías de 24 V del nodo UNAD, medido con el sensor INA219
BANCO_CORTE_BAJA_V = 21.0
BANCO_FLOTACION_MAX_V = 27.5
BANCO_APERTURA_V = 30.0
BANCO_MAX_CICLOS = 20

# Alimentador de la subestación principal A
UMBRAL_SOBRECORRIENTE_A = 25.0

# Consultas al mapa de registros del controlador MPPT
MAX_INTENTOS_CONSULTA = 3
