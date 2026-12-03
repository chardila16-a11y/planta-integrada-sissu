"""Marcas de tiempo de CPU de los módulos de la planta.

Mide cada operación con los mismos parámetros antes y después de la
optimización y guarda los resultados en ``resultados_marcas_tiempo.csv``.
Uso desde la raíz del repositorio::

    python -m benchmarks.marcas_tiempo_cpu
"""

import csv
import datetime
import os
import platform
import time
import timeit

from planta.banco_baterias import simular_proteccion
from planta.registros import buscar_registro
from planta.sobrecorriente import LECTURAS_BASE_A, MonitorSobrecorriente

SERIES = 5
LECTURA_PRUEBA_A = 12.8
LECTURAS_NUEVAS_A = [12.8, 4.5, 1.1, 2.0, 1.5] * 200
ARCHIVO_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "resultados_marcas_tiempo.csv")


def busqueda_lineal(historial_a, valor_a):
    """Algoritmo original de la Tarea 4: recorre todo el historial."""
    existe = False
    for lectura in historial_a:
        if lectura == valor_a:
            existe = True
    return existe


def medir_por_llamada(funcion, repeticiones):
    """Media de ``SERIES`` series de ``repeticiones`` llamadas, en µs."""
    tiempos_s = timeit.repeat(funcion, number=repeticiones, repeat=SERIES)
    return sum(tiempos_s) / SERIES / repeticiones * 1e6


def medir_cpu(funcion):
    """Tiempo de CPU de una sola ejecución con time.process_time, en ms."""
    inicio_s = time.process_time()
    funcion()
    return (time.process_time() - inicio_s) * 1000


def marca():
    """Marca de tiempo del momento de la medición."""
    return datetime.datetime.now().isoformat(timespec="seconds")


def medir_todo():
    """Ejecuta todas las mediciones y devuelve las filas de resultados."""
    monitor = MonitorSobrecorriente()
    filas = []

    original_us = medir_por_llamada(
        lambda: busqueda_lineal(LECTURAS_BASE_A, LECTURA_PRUEBA_A), 200)
    optimizado_us = medir_por_llamada(
        lambda: monitor.buscar_valor_critico(LECTURA_PRUEBA_A, False), 1000)
    filas.append([marca(), "sobrecorriente", "consulta (timeit)", "µs",
                  original_us, optimizado_us])

    original_ms = medir_cpu(lambda: [
        busqueda_lineal(LECTURAS_BASE_A, valor_a)
        for valor_a in LECTURAS_NUEVAS_A])
    optimizado_ms = medir_cpu(lambda: [
        monitor.buscar_valor_critico(valor_a, False)
        for valor_a in LECTURAS_NUEVAS_A])
    filas.append([marca(), "sobrecorriente", "1000 lecturas (CPU)", "ms",
                  original_ms, optimizado_ms])

    indice_us = medir_por_llamada(lambda: set(LECTURAS_BASE_A), 100)
    filas.append([marca(), "sobrecorriente", "construir el índice", "µs",
                  "", indice_us])

    filas.append([marca(), "registros", "consulta por dirección", "µs", "",
                  medir_por_llamada(lambda: buscar_registro("0x11"), 10000)])
    filas.append([marca(), "registros", "consulta por nombre", "µs", "",
                  medir_por_llamada(lambda: buscar_registro("LOAD_RELAY"),
                                    10000)])
    filas.append([marca(), "banco_baterias", "20 ciclos de protección", "µs",
                  "", medir_por_llamada(
                      lambda: simular_proteccion(24.0, 20, False), 1000)])
    return filas


def main():
    """Imprime la tabla de resultados y la guarda en CSV."""
    print(f"Python {platform.python_version()} en {platform.system()} "
          f"({platform.machine()})")
    print(f"{'Marca de tiempo':20} {'Módulo':15} {'Operación':25} "
          f"{'Original':>12} {'Optimizado':>12}")
    filas = medir_todo()
    for marca_tiempo, modulo, operacion, unidad, antes, despues in filas:
        texto_antes = f"{antes:10.3f} {unidad}" if antes != "" else ""
        print(f"{marca_tiempo:20} {modulo:15} {operacion:25} "
              f"{texto_antes:>12} {despues:9.3f} {unidad}")
    antes_us, despues_us = filas[0][4], filas[0][5]
    print(f"\nReducción por consulta: "
          f"{(1 - despues_us / antes_us) * 100:.2f} % "
          f"({antes_us / despues_us:.0f} veces más rápido)")
    with open(ARCHIVO_CSV, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["marca_tiempo", "modulo", "operacion", "unidad",
                           "original", "optimizado"])
        escritor.writerows(filas)
    print(f"Resultados guardados en {ARCHIVO_CSV}")


if __name__ == "__main__":
    main()
