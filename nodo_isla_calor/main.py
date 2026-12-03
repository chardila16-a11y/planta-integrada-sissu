"""Sistema de alerta temprana por isla de calor urbana en Villavicencio.

ESP32-DevKitC con MicroPython (simulado en Wokwi). Mide la temperatura del
aire (DS18B20), la humedad relativa (DHT22) y el índice UV (GUVA-S12SD),
calcula el índice de calor de la NOAA y alerta con LED, buzzer y un LCD 20x4.

Convención de nombres: cada magnitud lleva su unidad como sufijo (``_C``
grados Celsius, ``_V`` voltios, ``_MS`` milisegundos). Los valores que se
muestran y se comparan se guardan en décimas (sufijo ``_d``).
"""
from machine import Pin, ADC, PWM, I2C
import time
import math
import onewire
import ds18x20
import dht
from lcd_i2c import LcdI2C

# ----------------------------- Pines ---------------------------------
PIN_DS18B20 = 27         # bus 1-Wire (pull-up de 4,7 kOhm a 3,3 V)
PIN_DHT22 = 15           # bus de un hilo del DHT22
PIN_UV = 34              # entrada analógica ADC1 (canal 6)
PIN_SDA = 21             # I2C del LCD
PIN_SCL = 22
PIN_BUZZER = 4           # salida PWM
PINES_LED = {            # variable: (pin del LED verde, pin del LED rojo)
    "T": (32, 33),
    "HR": (25, 26),
    "UV": (18, 19),
}

# ---------------- Umbrales de seguridad ------------------------------
# Referencia de la OMS para interiores, usada como alerta temprana
T_MAX_C = 32.0
T_HISTERESIS_C = 1.0     # la alerta de temperatura se apaga en 31,0 °C
# Categorías del índice de calor del NWS (NOAA)
IC_PRECAUCION_C = 26.7   # 80 °F, "precaución"
IC_EXTREMA_C = 32.2      # 90 °F, "precaución extrema"
IC_PELIGRO_C = 39.4      # 103 °F, "peligro"
IC_EXTREMO_C = 51.7      # 125 °F, "peligro extremo"
IC_T_VALIDA_C = 50.0     # por encima, la ecuación de la NOAA no es válida
IC_VALIDO_MAX_C = 70.0   # resultados mayores salen de la tabla de Steadman
UV_MAX = 6               # índice UV entero de la categoría "alta" (OMS)
UV_GANANCIA_POR_V = 10.0  # índice UV por voltio (1 / 0,1 V); se calibra
UV_OFFSET_V = 0.0        # voltaje de salida en oscuridad; se calibra

# -------------- Parámetros contra falsas alarmas ---------------------
N_PROMEDIO = 5           # muestras del promedio móvil
CICLOS_CONFIRMACION = 3  # evaluaciones seguidas para fijar o cambiar estado
PERIODO_MS = 2000        # el DHT22 necesita al menos 2 s entre lecturas
FALLAS_MAX = 3           # lecturas fallidas seguidas para quedar sin datos
# Estado inicial: una variable queda PENDIENTE (LED verde parpadeando) hasta
# reunir N_PROMEDIO muestras y CICLOS_CONFIRMACION evaluaciones coherentes.


# -------------- Valores que se muestran y se comparan ----------------
def decimas(x):
    """Redondea a una décima y devuelve un entero (31,96 -> 320).

    El LCD muestra este valor y el algoritmo compara este mismo número, así
    que la pantalla y la decisión no pueden discrepar cerca de un umbral.
    """
    return None if x is None else int(math.floor(x * 10 + 0.5))


T_MAX_D = decimas(T_MAX_C)
T_HISTERESIS_D = decimas(T_HISTERESIS_C)
LIMITES_IC_D = [decimas(x) for x in (IC_PRECAUCION_C, IC_EXTREMA_C,
                                     IC_PELIGRO_C, IC_EXTREMO_C)]
TEXTO_IC = ("NORMAL", "PRECAUCION", "P. EXTREMA", "PELIGRO", "PEL. EXTR.")
NIVEL_IC_ALERTA = 2      # "precaución extrema" o una categoría mayor


class PromedioMovil:
    """Suaviza la señal con el promedio de las últimas n muestras."""

    def __init__(self, n):
        self.n = n
        self.datos = []

    def agregar(self, valor):
        """Agrega una muestra y devuelve el promedio actual."""
        self.datos.append(valor)
        if len(self.datos) > self.n:
            self.datos.pop(0)
        return sum(self.datos) / len(self.datos)

    def lleno(self):
        """True cuando el promedio ya tiene n muestras."""
        return len(self.datos) >= self.n


class Alerta:
    """Estado confirmado de una variable.

    El estado es None (pendiente), False (normal) o True (alerta). Tanto la
    primera decisión como cada cambio posterior exigen que la condición se
    mantenga durante varios ciclos seguidos.
    """

    def __init__(self, fuera_de_rango, de_vuelta_en_rango, ciclos):
        self.fuera_de_rango = fuera_de_rango
        self.de_vuelta_en_rango = de_vuelta_en_rango
        self.ciclos = ciclos
        self.reiniciar()

    def evaluar(self, v):
        """Actualiza el estado con los valores ``v`` y lo devuelve."""
        if self.estado is None:
            # Primera decisión: normal o alerta, cualquiera de las dos
            # confirmada
            if self.fuera_de_rango(v):
                self.contador += 1
                self.dentro = 0
            else:
                self.dentro += 1
                self.contador = 0
            if self.contador >= self.ciclos:
                self.estado = True
            elif self.dentro >= self.ciclos:
                self.estado = False
            if self.estado is not None:
                self.contador = 0
                self.dentro = 0
            return self.estado
        if self.estado:
            cambio = self.de_vuelta_en_rango(v)
        else:
            cambio = self.fuera_de_rango(v)
        self.contador = self.contador + 1 if cambio else 0
        if self.contador >= self.ciclos:
            self.estado = not self.estado
            self.contador = 0
        return self.estado

    def verificando(self):
        """True si la condición de cambio se cumple, pero no se confirma."""
        return self.estado is not None and self.contador > 0

    def reiniciar(self):
        """Sin datos válidos el estado vuelve a pendiente."""
        self.estado = None
        self.contador = 0
        self.dentro = 0


# --------------------------- Periféricos -----------------------------
bus_1wire = ds18x20.DS18X20(onewire.OneWire(Pin(PIN_DS18B20)))
sondas = bus_1wire.scan()            # admite varias sondas en el mismo pin
sensor_dht = dht.DHT22(Pin(PIN_DHT22))
adc_uv = ADC(Pin(PIN_UV))
adc_uv.atten(ADC.ATTN_11DB)          # rango de entrada de 0 a ~3,3 V
buzzer = PWM(Pin(PIN_BUZZER), freq=2000)
buzzer.duty_u16(0)
lcd = LcdI2C(I2C(0, scl=Pin(PIN_SCL), sda=Pin(PIN_SDA), freq=400000),
             0x27, 20, 4)
leds = {}
for nombre in PINES_LED:
    verde, rojo = PINES_LED[nombre]
    leds[nombre] = (Pin(verde, Pin.OUT), Pin(rojo, Pin.OUT))


# ------------------------------ Lecturas -----------------------------
def leer_dht22():
    """Devuelve (temperatura, humedad) del DHT22."""
    sensor_dht.measure()
    t_c, hr = sensor_dht.temperature(), sensor_dht.humidity()
    # Una trama vacía (todo en cero) pasa la suma de verificación
    if hr == 0 and t_c == 0:
        raise OSError("trama vacía del DHT22")
    return t_c, hr


def leer_ds18b20():
    """Devuelve la temperatura del primer DS18B20 del bus, en °C."""
    if not sondas:
        raise OSError("DS18B20 no encontrado")
    bus_1wire.convert_temp()
    time.sleep_ms(750)               # conversión de 12 bits
    return bus_1wire.read_temp(sondas[0])


def leer_uv():
    """Índice UV del GUVA-S12SD: (voltaje - offset) / 0,1 V.

    Limitación: un sensor desconectado también da una lectura cercana a 0.
    """
    voltaje_v = adc_uv.read_u16() * 3.3 / 65535
    return max(0.0, (voltaje_v - UV_OFFSET_V) * UV_GANANCIA_POR_V)


# ----------------------------- Cálculos ------------------------------
def indice_calor(t_c, hr):
    """Índice de calor de la NOAA (ecuación de Rothfusz) en °C.

    Devuelve None si las condiciones están fuera del rango de validez.
    """
    if t_c > IC_T_VALIDA_C or not 0 <= hr <= 100:
        return None
    t = t_c * 9 / 5 + 32
    ic = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + hr * 0.094)
    if (ic + t) / 2 >= 80:
        ic = (-42.379 + 2.04901523 * t + 10.14333127 * hr
              - 0.22475541 * t * hr - 0.00683783 * t * t
              - 0.05481717 * hr * hr + 0.00122874 * t * t * hr
              + 0.00085282 * t * hr * hr - 0.00000199 * t * t * hr * hr)
        if hr < 13 and 80 <= t <= 112:
            ic -= ((13 - hr) / 4) * math.sqrt((17 - abs(t - 95)) / 17)
        elif hr > 85 and 80 <= t <= 87:
            ic += ((hr - 85) / 10) * ((87 - t) / 5)
    ic_c = (ic - 32) * 5 / 9
    return ic_c if ic_c <= IC_VALIDO_MAX_C else None


def nivel_ic(ic_d):
    """Categoría del NWS (0 a 4) para un índice de calor en décimas."""
    nivel = 0
    for limite in LIMITES_IC_D:
        if ic_d >= limite:
            nivel += 1
    return nivel


def categoria_ic(ic_d):
    """Texto de la categoría del índice de calor."""
    return TEXTO_IC[nivel_ic(ic_d)]


def nivel_uv(uv_d):
    """Índice UV entero (OMS) a partir de la décima que muestra el LCD.

    Redondea al entero más cercano, con las mitades hacia arriba (5,5 -> 6).
    """
    return (uv_d + 5) // 10


def categoria_uv(uv_d):
    """Texto de la categoría del índice UV según la OMS."""
    u = nivel_uv(uv_d)
    if u <= 2:
        return "BAJO"
    if u <= 5:
        return "MODERADO"
    if u <= 7:
        return "ALTO"
    if u <= 10:
        return "MUY ALTO"
    return "EXTREMO"


# ----------------------------- Actuadores ----------------------------
def indicar(variable, en_alerta):
    """Estado confirmado: LED verde (normal) o rojo (alerta)."""
    verde, rojo = leds[variable]
    verde.value(0 if en_alerta else 1)
    rojo.value(1 if en_alerta else 0)


def parpadear(variable, encendido):
    """Estado pendiente: el LED verde parpadea y el rojo queda apagado."""
    verde, rojo = leds[variable]
    verde.value(1 if encendido else 0)
    rojo.value(0)


def apagar(variable):
    """Sin datos válidos: ambos LED apagados (estado desconocido)."""
    verde, rojo = leds[variable]
    verde.value(0)
    rojo.value(0)


def pitar(veces):
    """Emite pitidos de 150 ms con el buzzer a 2 kHz."""
    for _ in range(veces):
        buzzer.duty_u16(32768)       # 50 % de ciclo útil a 2 kHz
        time.sleep_ms(150)
        buzzer.duty_u16(0)
        time.sleep_ms(150)


def autoprueba():
    """Enciende todos los indicadores al arrancar."""
    lcd.escribir_linea(0, "Alerta isla de calor")
    lcd.escribir_linea(1, "Villavicencio, Meta")
    lcd.escribir_linea(2, "ESP32 + MicroPython")
    lcd.escribir_linea(3, "Iniciando...")
    for verde, rojo in leds.values():
        verde.value(1)
        rojo.value(1)
    pitar(1)
    time.sleep_ms(500)
    for verde, rojo in leds.values():
        verde.value(0)
        rojo.value(0)


def texto(d, formato):
    """Valor en décimas convertido al texto del LCD."""
    return "--.-" if d is None else formato.format(d / 10)


# --------------------------- Programa principal ----------------------
def main():
    """Lazo principal: leer, filtrar, decidir, mostrar y alertar."""
    promedios = {"T": PromedioMovil(N_PROMEDIO),
                 "HR": PromedioMovil(N_PROMEDIO),
                 "UV": PromedioMovil(N_PROMEDIO)}
    alertas = {
        # Temperatura del aire por encima de 32 °C (histéresis de 1 °C)
        "T": Alerta(lambda v: v["T"] >= T_MAX_D,
                    lambda v: v["T"] <= T_MAX_D - T_HISTERESIS_D,
                    CICLOS_CONFIRMACION),
        # Humedad que agrava el calor: el índice de calor supera a la
        # temperatura y su categoría es "precaución extrema" o mayor (NWS)
        "HR": Alerta(lambda v: (nivel_ic(v["IC"]) >= NIVEL_IC_ALERTA
                                and v["IC"] > v["T"]),
                     lambda v: (nivel_ic(v["IC"]) < NIVEL_IC_ALERTA
                                or v["IC"] <= v["T"]),
                     CICLOS_CONFIRMACION),
        # Radiación UV: la alerta sigue la categoría entera del LCD
        "UV": Alerta(lambda v: nivel_uv(v["UV"]) >= UV_MAX,
                     lambda v: nivel_uv(v["UV"]) < UV_MAX,
                     CICLOS_CONFIRMACION),
    }
    necesita = {"T": ("T",), "HR": ("T", "HR", "IC"), "UV": ("UV",)}
    # promedios que deben estar completos antes de evaluar cada alerta
    promedia = {"T": ("T",), "HR": ("T", "HR"), "UV": ("UV",)}
    mensaje = {"T": "TEMP. ALTA", "HR": "CALOR HUMEDO", "UV": "UV ALTO"}
    valores = {"T": None, "HR": None, "UV": None}
    sin_dato = {"T": 0, "HR": 0, "UV": 0}   # ciclos seguidos sin lectura
    fallas = {"DS18B20": 0, "DHT22": 0}     # lecturas fallidas seguidas
    avisadas = []                           # fallas anunciadas con el buzzer
    ciclo = 0
    autoprueba()

    while True:
        inicio_ms = time.ticks_ms()
        lectura = {}

        # 1. Lectura de los sensores y registro de fallas
        try:
            t_dht, lectura["HR"] = leer_dht22()
            fallas["DHT22"] = 0
        except Exception as e:
            t_dht = None
            fallas["DHT22"] += 1
            print("Falla del DHT22:", e)
        try:
            lectura["T"] = leer_ds18b20()
            fallas["DS18B20"] = 0
        except Exception as e:
            fallas["DS18B20"] += 1
            print("Falla del DS18B20:", e)
        respaldo = "T" not in lectura and t_dht is not None
        if respaldo:                        # DS18B20 sin respuesta: DHT22
            lectura["T"] = t_dht
        lectura["UV"] = leer_uv()

        # 2. Filtrado: una falla aislada conserva el último promedio; tras
        #    FALLAS_MAX ciclos seguidos la variable queda sin datos
        for nombre in ("T", "HR", "UV"):
            if nombre in lectura:
                valores[nombre] = promedios[nombre].agregar(lectura[nombre])
                sin_dato[nombre] = 0
            else:
                sin_dato[nombre] += 1
                if sin_dato[nombre] >= FALLAS_MAX:
                    valores[nombre] = None
                    promedios[nombre] = PromedioMovil(N_PROMEDIO)

        # Valores en décimas: los mismos que muestra el LCD y que se comparan
        t_d = decimas(valores["T"])
        hr_d = decimas(valores["HR"])
        uv_d = decimas(valores["UV"])
        ic_d = None
        if t_d is not None and hr_d is not None:
            ic_d = decimas(indice_calor(t_d / 10, hr_d / 10))
        v = {"T": t_d, "HR": hr_d, "UV": uv_d, "IC": ic_d}

        # 3. Decisión: pendiente, normal o alerta (con confirmación)
        mensajes = []
        pendientes = []
        verificando = []
        for nombre in ("T", "HR", "UV"):
            if any(v[k] is None for k in necesita[nombre]):
                alertas[nombre].reiniciar()     # sin datos: desconocido
                apagar(nombre)
                continue
            if all(promedios[k].lleno() for k in promedia[nombre]):
                estado = alertas[nombre].evaluar(v)
            else:
                estado = None                   # promedio incompleto
            if estado is None:
                pendientes.append(nombre)
                parpadear(nombre, ciclo % 2 == 0)
                continue
            indicar(nombre, estado)
            if estado:
                mensajes.append(mensaje[nombre])
            if alertas[nombre].verificando():   # cambio sin confirmar
                verificando.append(nombre)

        # 4. Presentación en el LCD (20x4); T* = dato del sensor de respaldo
        etiqueta_t = "T*" if respaldo else "T:"
        fila0 = (etiqueta_t + texto(t_d, "{:5.1f}") + "C  HR:"
                 + texto(hr_d, "{:5.1f}") + "%")
        lcd.escribir_linea(0, fila0)
        if ic_d is not None:
            lcd.escribir_linea(1, "IC:{:5.1f}C {}".format(
                ic_d / 10, categoria_ic(ic_d)))
        elif t_d is not None and hr_d is not None:
            lcd.escribir_linea(1, "IC: FUERA DE RANGO")
        else:
            lcd.escribir_linea(1, "IC: --.-C SIN DATOS")
        if uv_d is not None:
            lcd.escribir_linea(2, "UV:{:5.1f}  {}".format(
                uv_d / 10, categoria_uv(uv_d)))
        confirmadas = [s for s in ("DS18B20", "DHT22")
                       if fallas[s] >= FALLAS_MAX]
        avisos = (["FALLA: " + s for s in confirmadas]
                  + ["ALERTA: " + m for m in mensajes])
        if verificando:
            avisos.append("VERIFICANDO: " + " ".join(verificando))
        if pendientes:
            avisos.append("PENDIENTE: " + " ".join(pendientes))
        lcd.escribir_linea(3, avisos[ciclo % len(avisos)] if avisos
                           else "ESTADO: NORMAL")

        # 5. Alarma sonora y registro por UART
        if any(s not in avisadas for s in confirmadas):
            pitar(1)                        # un pitido por cada falla nueva
        avisadas = confirmadas
        if mensajes:
            pitar(2)
        print("T={} C  HR={} %  IC={} C  UV={} (indice {})".format(
            texto(t_d, "{:.1f}"), texto(hr_d, "{:.1f}"),
            texto(ic_d, "{:.1f}"), texto(uv_d, "{:.1f}"),
            "--" if uv_d is None else nivel_uv(uv_d)))
        print("  alertas={}  verificando={}  pendientes={}  fallas={}  "
              "respaldo_T={}".format(mensajes, verificando, pendientes,
                                     confirmadas, respaldo))

        ciclo += 1
        espera_ms = PERIODO_MS - time.ticks_diff(time.ticks_ms(), inicio_ms)
        if espera_ms > 0:
            time.sleep_ms(espera_ms)


main()
