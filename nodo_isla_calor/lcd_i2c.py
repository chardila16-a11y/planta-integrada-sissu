# lcd_i2c.py
# Controlador mínimo para pantallas LCD HD44780 (16x2 o 20x4) con módulo I2C PCF8574.
# Mapeo del PCF8574: P0=RS, P1=RW, P2=E, P3=luz de fondo, P4..P7=D4..D7
import time


class LcdI2C:
    RS = 0x01
    EN = 0x04
    LUZ = 0x08
    INICIO_FILA = (0x00, 0x40, 0x14, 0x54)  # dirección DDRAM del inicio de cada fila

    def __init__(self, i2c, direccion=0x27, columnas=20, filas=4):
        self.i2c = i2c
        self.direccion = direccion
        self.columnas = columnas
        self.filas = filas
        self.buf = bytearray(1)
        time.sleep_ms(50)                 # espera tras el encendido
        for _ in range(3):                # secuencia de reinicio en modo 8 bits
            self._nibble(0x30)
            time.sleep_ms(5)
        self._nibble(0x20)                # pasar a modo 4 bits
        time.sleep_ms(1)
        self._comando(0x28)               # 4 bits, 2 líneas lógicas, fuente 5x8
        self._comando(0x08)               # pantalla apagada
        self.limpiar()
        self._comando(0x06)               # el cursor avanza a la derecha
        self._comando(0x0C)               # pantalla encendida, sin cursor

    def _escribir(self, dato):
        self.buf[0] = dato | self.LUZ
        self.i2c.writeto(self.direccion, self.buf)

    def _nibble(self, nibble_alto, rs=0):
        dato = (nibble_alto & 0xF0) | rs
        self._escribir(dato | self.EN)    # pulso de habilitación (E = 1)
        self._escribir(dato)              # E = 0: el LCD captura el dato

    def _byte(self, valor, rs=0):
        self._nibble(valor & 0xF0, rs)
        self._nibble((valor << 4) & 0xF0, rs)

    def _comando(self, cmd):
        self._byte(cmd)

    def limpiar(self):
        self._comando(0x01)
        time.sleep_ms(2)

    def escribir_linea(self, fila, texto):
        """Escribe una fila completa; rellena con espacios para borrar lo anterior."""
        texto = (texto + " " * self.columnas)[:self.columnas]
        self._comando(0x80 | self.INICIO_FILA[fila])
        for caracter in texto:
            codigo = ord(caracter)
            if codigo > 127:              # el LCD solo trae ASCII básico
                codigo = 0xDF if caracter == "°" else ord("?")
            self._byte(codigo, self.RS)
