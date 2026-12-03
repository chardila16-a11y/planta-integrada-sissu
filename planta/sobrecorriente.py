"""Alertas por sobrecorriente en la subestación principal A.

Versión optimizada de la Tarea 4: el historial se indexa en un conjunto, de
modo que averiguar si una corriente ya fue registrada cuesta O(1) en promedio
en lugar de recorrer las 30 000 lecturas en cada consulta (O(N)).
"""

import math

from planta.configuracion import UMBRAL_SOBRECORRIENTE_A

# Corrientes registradas por el transformador de corriente, en amperios
LECTURAS_BASE_A = [1.5, 2.0, 12.8, 4.5, 30.2, 1.1] * 5000


def es_corriente_posible(valor_a):
    """Una corriente eficaz medida es un número finito y no negativo."""
    return math.isfinite(valor_a) and valor_a >= 0.0


class MonitorSobrecorriente:
    """Historial de corrientes con un índice de acceso directo."""

    def __init__(self, lecturas_a=LECTURAS_BASE_A,
                 umbral_a=UMBRAL_SOBRECORRIENTE_A):
        self.umbral_a = umbral_a
        self.historial_a = [valor_a for valor_a in lecturas_a
                            if es_corriente_posible(valor_a)]
        self.indice_a = set(self.historial_a)

    def registrar_lectura(self, valor_a):
        """Agrega una lectura válida al historial y al índice en O(1)."""
        if es_corriente_posible(valor_a):
            self.historial_a.append(valor_a)
            self.indice_a.add(valor_a)
            return True
        return False

    def buscar_valor_critico(self, valor_a, mostrar=True):
        """Indica si el valor ya fue registrado y alerta si es sobrecorriente.

        Una lectura imposible (negativa, infinita o NaN) se informa como
        falla de medición y devuelve ``False``.
        """
        if not es_corriente_posible(valor_a):
            if mostrar:
                print(f"FALLA DE MEDICIÓN: {valor_a} A no es una corriente "
                      "posible. Revise el transformador de corriente.")
            return False
        existe = valor_a in self.indice_a
        if existe and valor_a > self.umbral_a and mostrar:
            print(f"ALERTA DE SOBRECORRIENTE EN LA SUBESTACIÓN: {valor_a} A "
                  f"supera el límite de {self.umbral_a} A.")
        return existe
