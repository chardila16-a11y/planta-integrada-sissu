"""Pruebas de la protección del banco de baterías de 24 V."""

from planta.banco_baterias import (
    APERTURA,
    CORTE_CARGA,
    DISIPADOR,
    FLOTACION,
    clasificar_voltaje,
    simular_proteccion,
)


def test_limites_de_clasificacion():
    assert clasificar_voltaje(20.99) == CORTE_CARGA
    assert clasificar_voltaje(21.0) == FLOTACION
    assert clasificar_voltaje(27.5) == FLOTACION
    assert clasificar_voltaje(27.51) == DISIPADOR
    assert clasificar_voltaje(30.0) == DISIPADOR
    assert clasificar_voltaje(30.01) == APERTURA


def test_el_lazo_respeta_el_maximo_de_ciclos():
    eventos = simular_proteccion(24.0, max_ciclos=20, mostrar=False)
    assert len(eventos) == 20
    assert all(evento[2] != APERTURA for evento in eventos)


def test_la_sobretension_abre_el_fusible_y_detiene_el_lazo():
    eventos = simular_proteccion(30.5, max_ciclos=20, mostrar=False)
    assert eventos == [(1, 30.5, APERTURA)]


def test_el_corte_recupera_el_voltaje():
    eventos = simular_proteccion(20.0, max_ciclos=2, mostrar=False)
    assert [evento[2] for evento in eventos] == [CORTE_CARGA, FLOTACION]
