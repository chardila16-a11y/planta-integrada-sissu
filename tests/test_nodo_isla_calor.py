"""Pruebas del firmware del nodo de isla de calor con sensores simulados.

Cada prueba ejecuta ``nodo_isla_calor/main.py`` sin cambios y revisa lo que
muestran el LCD y los LED. Los tiempos se cuentan en lecturas de 2 s.
"""

from tests.simulador_nodo import Simulador, condiciones_fijas

CAMBIO_S = 20


def alertas(ciclo):
    """Lista de alertas confirmadas en el registro por UART del ciclo."""
    return ciclo["estado"].split("verificando=")[0]


def lecturas_hasta(ciclos, condicion, desde_s=CAMBIO_S):
    """Lecturas desde ``desde_s`` hasta que se cumple la condición."""
    posteriores = [c for c in ciclos if c["t_lectura_s"] >= desde_s]
    for numero, ciclo in enumerate(posteriores, start=1):
        if condicion(ciclo):
            return numero, ciclo["t_lectura_s"] - desde_s
    return None, None


def test_arranque_pendiente_hasta_la_septima_lectura():
    ciclos = Simulador(condiciones_fijas(26.0, 60.0, 2.0), 16).ejecutar()
    for ciclo in ciclos[:6]:
        assert ciclo["lcd"][3] == "PENDIENTE: T HR UV"
        assert all(rojo == 0 for _, rojo in ciclo["leds"].values())
    assert ciclos[0]["leds"]["T"] != ciclos[1]["leds"]["T"]   # parpadeo
    assert ciclos[6]["lcd"][3] == "ESTADO: NORMAL"
    assert abs(ciclos[6]["t_lectura_s"] - 13.7) <= 0.2


def test_caso_calor_humedo():
    ciclo = Simulador(condiciones_fijas(30.0, 75.0, 2.0), 16).ejecutar()[-1]
    assert ciclo["lcd"][1] == "IC: 36.3C P. EXTREMA"
    assert ciclo["lcd"][3] == "ALERTA: CALOR HUMEDO"
    assert ciclo["leds"] == {"T": (1, 0), "HR": (0, 1), "UV": (1, 0)}


def test_caso_todas_en_alerta():
    ciclo = Simulador(condiciones_fijas(35.0, 70.0, 9.0), 16).ejecutar()[-1]
    assert ciclo["lcd"][1] == "IC: 50.3C PELIGRO"
    assert all(led == (0, 1) for led in ciclo["leds"].values())


def test_uv_en_el_limite_coincide_con_el_lcd():
    uv = 33 * 171 / 1023                 # potenciómetro de Wokwi en 171
    ciclo = Simulador(condiciones_fijas(26.0, 60.0, uv), 16).ejecutar()[-1]
    assert ciclo["lcd"][2] == "UV:  5.5  ALTO"
    assert ciclo["lcd"][3] == "ALERTA: UV ALTO"


def test_escalon_de_temperatura():
    def escalon(t_s):
        t_c = 34.0 if CAMBIO_S <= t_s < 50 else 26.0
        return {"ds18b20": t_c, "dht22": (t_c, 60.0), "uv": 2.0}

    ciclos = Simulador(escalon, 80).ejecutar()
    n_hr, t_hr = lecturas_hasta(ciclos, lambda c: "HUMEDO" in alertas(c))
    n_t, t_t = lecturas_hasta(ciclos, lambda c: "TEMP" in alertas(c))
    assert (n_hr, n_t) == (5, 6)
    assert abs(t_hr - 9.7) <= 0.2 and abs(t_t - 11.7) <= 0.2
    n_t, _ = lecturas_hasta(ciclos, lambda c: "TEMP" not in alertas(c), 50)
    n_hr, _ = lecturas_hasta(ciclos, lambda c: "HUMEDO" not in alertas(c), 50)
    assert (n_t, n_hr) == (4, 5)


def test_pico_aislado_no_activa_alertas():
    def pico(t_s):
        t_c = 40.0 if CAMBIO_S <= t_s < CAMBIO_S + 2 else 26.0
        return {"ds18b20": t_c, "dht22": (26.0, 60.0), "uv": 2.0}

    ciclos = Simulador(pico, 40).ejecutar()
    maximo_c = max(float(c["uart"].split("T=")[1].split()[0]) for c in ciclos)
    assert maximo_c == 28.8
    assert all(alertas(c) == "alertas=[]  " for c in ciclos)


def test_falla_del_ds18b20_usa_el_respaldo_del_dht22():
    def falla(t_s):
        ds18b20 = None if t_s >= CAMBIO_S else 34.0
        return {"ds18b20": ds18b20, "dht22": (34.0, 30.0), "uv": 2.0}

    ciclos = Simulador(falla, 32).ejecutar()
    despues = [c for c in ciclos if c["t_lectura_s"] >= CAMBIO_S]
    assert despues[0]["lcd"][0].startswith("T* 34.0C")
    assert any(c["lcd"][3] == "FALLA: DS18B20" for c in despues)
    assert all(c["leds"]["T"] == (0, 1) for c in despues)


def test_falla_del_dht22_deja_la_humedad_sin_datos():
    def falla(t_s):
        dht22 = None if t_s >= CAMBIO_S else (34.0, 30.0)
        return {"ds18b20": 34.0, "dht22": dht22, "uv": 2.0}

    ultimo = Simulador(falla, 32).ejecutar()[-1]
    assert ultimo["lcd"][1] == "IC: --.-C SIN DATOS"
    assert ultimo["leds"]["HR"] == (0, 0)
    assert ultimo["leds"]["T"] == (0, 1)
