"""Pruebas del mapa de registros del controlador MPPT."""

from planta.registros import MAPA_MPPT, buscar_registro, consultar_interactivo


def test_busqueda_por_direccion():
    direccion, datos = buscar_registro("0x11")
    assert direccion == "0x11"
    assert datos["hardware_source"] == "BATTERY"


def test_busqueda_sin_distinguir_mayusculas_ni_espacios():
    assert buscar_registro("  0X10 ")[0] == "0x10"
    assert buscar_registro("load_relay")[0] == "0x15"


def test_registro_inexistente():
    assert buscar_registro("0x99") == (None, None)


def test_estructura_de_cada_registro():
    for datos in MAPA_MPPT.values():
        assert set(datos) == {"hardware_source", "max_safe_value",
                              "system_flag"}


def test_consulta_interactiva_encuentra_en_el_segundo_intento(capsys):
    respuestas = iter(["0x99", "BATTERY"])
    assert consultar_interactivo(leer=lambda _: next(respuestas)) == "0x11"
    assert "Intento 1 de 3" in capsys.readouterr().out


def test_consulta_interactiva_agota_los_intentos(capsys):
    assert consultar_interactivo(leer=lambda _: "0x99") is None
    assert "máximo de intentos" in capsys.readouterr().out
