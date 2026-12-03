"""Simulador del nodo de isla de calor para probar el firmware en CPython.

Reemplaza los módulos de MicroPython (``machine``, ``time``, ``onewire``,
``ds18x20`` y ``dht``) por versiones que entregan lecturas programadas en el
tiempo, ejecuta ``nodo_isla_calor/main.py`` sin cambios y registra, en cada
ciclo, las cuatro filas del LCD, los LED y los pitidos del buzzer. Las filas
del LCD se reconstruyen decodificando los bytes que el controlador
``lcd_i2c.py`` envía por I2C.
"""

import os
import sys
import types

CARPETA_NODO = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "nodo_isla_calor")
PINES_LED = {"T": (32, 33), "HR": (25, 26), "UV": (18, 19)}
INICIO_FILA = (0x00, 0x40, 0x14, 0x54)
MODULOS_SIMULADOS = ("machine", "time", "onewire", "ds18x20", "dht",
                     "lcd_i2c")


class FinDeSimulacion(BaseException):
    """Detiene el lazo infinito del firmware (no la atrapa ``except``)."""


class PantallaLcd:
    """Decodifica el protocolo de 4 bits del PCF8574 y guarda la DDRAM."""

    def __init__(self):
        self.ddram = {}
        self.direccion = 0
        self.modo_4_bits = False
        self.nibble_alto = None
        self.anterior = 0

    def recibir(self, dato):
        """Procesa un byte escrito en el expansor I2C."""
        if self.anterior & 0x04 and not dato & 0x04:
            self._capturar(dato & 0xF0, dato & 0x01)
        self.anterior = dato

    def _capturar(self, nibble, rs):
        if not self.modo_4_bits:
            if nibble == 0x20:
                self.modo_4_bits = True
            return
        if self.nibble_alto is None:
            self.nibble_alto = nibble
            return
        valor = self.nibble_alto | (nibble >> 4)
        self.nibble_alto = None
        if rs:
            self.ddram[self.direccion] = valor
            self.direccion += 1
        elif valor == 0x01:
            self.ddram = {}
            self.direccion = 0
        elif valor & 0x80:
            self.direccion = valor & 0x7F

    def filas(self):
        """Devuelve el texto de las cuatro filas de 20 caracteres."""
        texto = []
        for inicio in INICIO_FILA:
            codigos = [self.ddram.get(inicio + k, 32) for k in range(20)]
            texto.append("".join("°" if c == 0xDF else chr(c)
                                 for c in codigos).rstrip())
        return texto


class Simulador:
    """Ejecuta el firmware con un escenario de lecturas en el tiempo.

    ``escenario`` es una función ``f(t_s)`` que devuelve un diccionario con
    las claves ``ds18b20`` (°C o None si falla), ``dht22`` (tupla
    ``(t_c, hr)`` o None si falla) y ``uv`` (índice UV).
    """

    def __init__(self, escenario, duracion_s, carpeta=CARPETA_NODO):
        self.escenario = escenario
        self.carpeta = carpeta
        self.fin_ms = duracion_s * 1000
        self.ahora_ms = 0
        self.pines = {}
        self.lcd = PantallaLcd()
        self.pitidos = 0
        self.t_lectura_s = 0.0
        self.ciclos = []
        self.lineas_uart = []

    # ---------------------------------------------------- reloj simulado
    def _dormir(self, ms):
        self.ahora_ms += ms
        if self.ahora_ms >= self.fin_ms:
            raise FinDeSimulacion

    def _lectura(self):
        return self.escenario(self.ahora_ms / 1000)

    # ------------------------------------------------- módulos simulados
    def _modulos(self):
        sim = self

        reloj = types.ModuleType("time")
        reloj.ticks_ms = lambda: int(sim.ahora_ms)
        reloj.ticks_diff = lambda a, b: a - b
        reloj.sleep_ms = sim._dormir
        reloj.sleep = lambda s: sim._dormir(int(s * 1000))

        class Pin:
            OUT = 1
            IN = 0

            def __init__(self, numero, modo=None, valor=None):
                self.numero = numero
                self.estado = 0
                sim.pines[numero] = self

            def value(self, valor=None):
                if valor is None:
                    return self.estado
                self.estado = valor
                return None

        class ADC:
            ATTN_11DB = 3

            def __init__(self, pin):
                self.pin = pin

            def atten(self, atenuacion):
                self.atenuacion = atenuacion

            def read_u16(self):
                voltaje_v = sim._lectura()["uv"] / 10
                return int(round(voltaje_v * 65535 / 3.3))

        class PWM:
            def __init__(self, pin, freq=0):
                self.ciclo = 0

            def duty_u16(self, ciclo):
                if ciclo and not self.ciclo:
                    sim.pitidos += 1
                self.ciclo = ciclo

        class I2C:
            def __init__(self, bus, scl=None, sda=None, freq=0):
                self.bus = bus

            def writeto(self, direccion, datos):
                for dato in datos:
                    sim.lcd.recibir(dato)

        machine = types.ModuleType("machine")
        machine.Pin, machine.ADC, machine.PWM, machine.I2C = Pin, ADC, PWM, I2C

        onewire = types.ModuleType("onewire")
        onewire.OneWire = lambda pin: pin

        class DS18X20:
            def __init__(self, bus):
                self.bus = bus

            def scan(self):
                return [b"\x28sonda01"]

            def convert_temp(self):
                if sim._lectura()["ds18b20"] is None:
                    sim.t_lectura_s = sim.ahora_ms / 1000
                    raise OSError("CRC del DS18B20")

            def read_temp(self, rom):
                sim.t_lectura_s = sim.ahora_ms / 1000
                valor = sim._lectura()["ds18b20"]
                if valor is None:
                    raise OSError("CRC del DS18B20")
                return valor

        ds18x20 = types.ModuleType("ds18x20")
        ds18x20.DS18X20 = DS18X20

        class DHT22:
            def __init__(self, pin):
                self.dato = None

            def measure(self):
                self.dato = sim._lectura()["dht22"]
                if self.dato is None:
                    raise OSError("ETIMEDOUT")

            def temperature(self):
                return self.dato[0]

            def humidity(self):
                return self.dato[1]

        dht = types.ModuleType("dht")
        dht.DHT22 = DHT22
        return {"machine": machine, "time": reloj, "onewire": onewire,
                "ds18x20": ds18x20, "dht": dht}

    # ------------------------------------------------- registro por ciclo
    def _imprimir(self, *partes):
        linea = " ".join(str(p) for p in partes)
        self.lineas_uart.append(linea)
        if linea.startswith("  alertas="):
            self.ciclos.append({
                "t_s": round(self.ahora_ms / 1000, 2),
                "t_lectura_s": round(self.t_lectura_s, 2),
                "uart": self.lineas_uart[-2],
                "estado": linea.strip(),
                "lcd": self.lcd.filas(),
                "leds": {nombre: (self.pines[v].estado, self.pines[r].estado)
                         for nombre, (v, r) in PINES_LED.items()},
                "pitidos": self.pitidos,
            })

    def ejecutar(self):
        """Corre el firmware hasta ``duracion_s`` y devuelve los ciclos."""
        guardados = {m: sys.modules.get(m) for m in MODULOS_SIMULADOS}
        sys.modules.update(self._modulos())
        sys.modules.pop("lcd_i2c", None)
        sys.path.insert(0, self.carpeta)
        try:
            ruta = os.path.join(self.carpeta, "main.py")
            with open(ruta, encoding="utf-8") as archivo:
                codigo = compile(archivo.read(), ruta, "exec")
            try:
                exec(codigo, {"__name__": "__main__", "print": self._imprimir})
            except FinDeSimulacion:
                pass
        finally:
            sys.path.remove(self.carpeta)
            for nombre, modulo in guardados.items():
                if modulo is None:
                    sys.modules.pop(nombre, None)
                else:
                    sys.modules[nombre] = modulo
        return self.ciclos


def condiciones_fijas(t_c, hr, uv):
    """Escenario con valores constantes desde el encendido."""
    return lambda t_s: {"ds18b20": t_c, "dht22": (t_c, hr), "uv": uv}
