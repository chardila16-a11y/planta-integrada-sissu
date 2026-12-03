"""Escenario 1: alertas por sobrecorriente en la subestación principal A.

Versión optimizada: consulta un conjunto (acceso directo, O(1)) en lugar de
recorrer las 30 000 lecturas del historial en cada llamada (O(N)).
"""
import math

UMBRAL_SOBRECORRIENTE_AMP = 25.0

# Corrientes registradas por el transformador de corriente, en amperios
historial_principal_a = [1.5, 2.0, 12.8, 4.5, 30.2, 1.1] * 5000

# Índice de acceso directo: se construye una sola vez
indice_lecturas = set(historial_principal_a)


def es_corriente_posible(valor):
    """Una corriente eficaz medida es un número finito y no negativo."""
    return math.isfinite(valor) and valor >= 0.0


def registrar_lectura(valor):
    """Agrega una lectura válida al historial y al índice en tiempo O(1)."""
    if es_corriente_posible(valor):
        historial_principal_a.append(valor)
        indice_lecturas.add(valor)


def buscar_valor_critico(valor):
    """Indica si el valor ya fue registrado y alerta si es sobrecorriente."""
    if not es_corriente_posible(valor):
        print(f"FALLA DE MEDICIÓN: {valor} A no es una corriente posible. "
              "Revise el transformador de corriente.")
        return False
    existe = valor in indice_lecturas
    if existe and valor > UMBRAL_SOBRECORRIENTE_AMP:
        print(f"ALERTA DE SOBRECORRIENTE EN LA SUBESTACIÓN: {valor} A supera "
              f"el límite de {UMBRAL_SOBRECORRIENTE_AMP} A.")
    return existe
