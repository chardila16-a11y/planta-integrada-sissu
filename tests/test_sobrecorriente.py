"""Pruebas de las alertas de sobrecorriente optimizadas."""

import math

from planta.sobrecorriente import (
    LECTURAS_BASE_A,
    MonitorSobrecorriente,
    es_corriente_posible,
)


def busqueda_lineal(historial_a, valor_a):
    """Algoritmo original de la Tarea 4: recorre todo el historial."""
    existe = False
    for lectura in historial_a:
        if lectura == valor_a:
            existe = True
    return existe


def test_mismo_resultado_que_la_busqueda_lineal():
    monitor = MonitorSobrecorriente()
    for valor_a in (1.5, 2.0, 12.8, 4.5, 30.2, 1.1, 25.0, 99.9, 0.0):
        esperado = busqueda_lineal(LECTURAS_BASE_A, valor_a)
        assert monitor.buscar_valor_critico(valor_a, mostrar=False) == \
            esperado


def test_alerta_solo_si_existe_y_supera_el_umbral(capsys):
    monitor = MonitorSobrecorriente()
    monitor.buscar_valor_critico(30.2)
    assert "ALERTA DE SOBRECORRIENTE" in capsys.readouterr().out
    monitor.buscar_valor_critico(12.8)
    assert capsys.readouterr().out == ""


def test_lecturas_imposibles(capsys):
    monitor = MonitorSobrecorriente()
    for valor_a in (-3.0, math.inf, math.nan):
        assert not es_corriente_posible(valor_a)
        assert monitor.buscar_valor_critico(valor_a) is False
    assert capsys.readouterr().out.count("FALLA DE MEDICIÓN") == 3


def test_registrar_lectura_nueva():
    monitor = MonitorSobrecorriente()
    assert monitor.buscar_valor_critico(27.4, mostrar=False) is False
    assert monitor.registrar_lectura(27.4) is True
    assert monitor.buscar_valor_critico(27.4, mostrar=False) is True
    assert monitor.registrar_lectura(-1.0) is False
