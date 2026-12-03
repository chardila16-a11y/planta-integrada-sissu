"""Protección por software del banco de baterías de 24 V (sensor INA219).

La cadena de decisiones evalúa primero la condición más peligrosa. El número
de ciclos está limitado porque, en régimen normal, el voltaje oscila entre
21 V y 27,5 V sin llegar nunca a 30 V y el lazo no terminaría.
"""

from planta.configuracion import (
    BANCO_APERTURA_V,
    BANCO_CORTE_BAJA_V,
    BANCO_FLOTACION_MAX_V,
    BANCO_MAX_CICLOS,
)

APERTURA = "PELIGRO: Sobretensión extrema. Fusible abierto."
CORTE_CARGA = "Protección: Desconexión de carga por descarga"
FLOTACION = "Protección: Sistema operativo en flotación"
DISIPADOR = "Protección: Disipador térmico activado"

# Variación simulada del voltaje que produce cada acción, en V por ciclo
VARIACION_V = {CORTE_CARGA: 1.0, FLOTACION: 0.2, DISIPADOR: -1.5}


def clasificar_voltaje(voltaje_v):
    """Devuelve la acción de protección que corresponde al voltaje."""
    if voltaje_v > BANCO_APERTURA_V:
        return APERTURA
    if voltaje_v < BANCO_CORTE_BAJA_V:
        return CORTE_CARGA
    if voltaje_v <= BANCO_FLOTACION_MAX_V:
        return FLOTACION
    return DISIPADOR


def simular_proteccion(voltaje_inicial_v, max_ciclos=BANCO_MAX_CICLOS,
                       mostrar=True):
    """Ejecuta el lazo de protección y devuelve la lista de eventos.

    Cada evento es ``(ciclo, voltaje_v, accion)``. El lazo termina al abrir
    el fusible o al cumplir ``max_ciclos``.
    """
    eventos = []
    voltaje_v = voltaje_inicial_v
    for ciclo in range(1, max_ciclos + 1):
        accion = clasificar_voltaje(voltaje_v)
        eventos.append((ciclo, round(voltaje_v, 2), accion))
        if mostrar:
            print(f"Ciclo {ciclo:2d}: {voltaje_v:5.2f} V -> {accion}")
        if accion == APERTURA:
            break
        voltaje_v += VARIACION_V[accion]
    return eventos
