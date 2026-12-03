# Planta integrada · Lenguajes Interpretados (202037696)

Repositorio del grupo del curso Lenguajes Interpretados (UNAD, ECBTI). Reúne en
una sola arquitectura de software los scripts y diccionarios de datos
desarrollados durante el periodo para una planta energética con generación
solar y para un nodo ambiental de alerta por isla de calor.

## Módulos

| Archivo | Origen | Qué hace |
|---|---|---|
| `planta/banco_baterias.py` | Tarea 2, escenario 5 | Protección por software del banco de baterías de 24 V (sensor INA219), con límite de ciclos |
| `planta/registros.py` | Tarea 3, escenario 5 | Mapa de registros del controlador de carga solar Phocos CIS-MPPT y consulta segura con `.get()` |
| `planta/sobrecorriente.py` | Tarea 4, escenario 1 | Alertas de sobrecorriente de la subestación principal A con búsqueda O(1) en un conjunto |
| `planta/configuracion.py` | Integración | Umbrales compartidos, cada uno con su unidad en el nombre |
| `planta/__main__.py` | Integración | Demostración de los tres módulos: `python -m planta` |
| `nodo_isla_calor/` | Tarea 3, parte 2 | Firmware en MicroPython del nodo ESP32 de alerta por isla de calor (Villavicencio) |
| `tests/` | Integración | 22 pruebas con pytest, incluido un simulador del nodo con sensores programados |
| `benchmarks/` | Integración | Marcas de tiempo de CPU antes y después de la optimización |
| `integrantes/` | Grupo | Espacio para los módulos de los demás integrantes |

```
planta/                  paquete de Python de la planta energética
  configuracion.py         umbrales compartidos (_V, _A)
  registros.py             diccionario de registros MPPT
  banco_baterias.py        protección del banco de 24 V
  sobrecorriente.py        alertas de la subestación
  __main__.py              demostración
nodo_isla_calor/         firmware MicroPython (ESP32 + Wokwi)
  main.py
  lcd_i2c.py
tests/                   pruebas automáticas (pytest)
benchmarks/              marcas de tiempo de CPU (script y cuaderno de Colab)
integrantes/             módulos de los demás integrantes
```

## Convenciones del sistema (PEP 8)

- Funciones y variables en `minusculas_con_guiones_bajos`; constantes en
  `MAYUSCULAS`; clases en `PalabrasCapitalizadas`.
- Cada magnitud física lleva su unidad como sufijo: `voltaje_v`,
  `corriente_a`, `UMBRAL_SOBRECORRIENTE_A`, `T_MAX_C`, `PERIODO_MS`.
- Ningún módulo ejecuta código al importarlo, salvo el `main.py` del firmware,
  que MicroPython ejecuta al encender la tarjeta.
- Los umbrales de la planta están solo en `planta/configuracion.py`.
- Docstring en cada módulo, clase y función; líneas de máximo 79 caracteres.
- Las claves de los diccionarios de registros (`hardware_source`,
  `max_safe_value`, `system_flag`) se conservan como las define la guía de la
  Tarea 3.

## Cómo usarlo

```
pip install -r requirements-dev.txt
flake8 --count planta tests benchmarks nodo_isla_calor   # 0 faltas
python -m pytest -q                                     # 22 pruebas
python -m planta                                        # demostración
python -m benchmarks.marcas_tiempo_cpu                  # tiempos de CPU
```

En Google Colab: abra `benchmarks/marcas_tiempo_cpu.ipynb` desde GitHub
(*Archivo → Abrir cuaderno → GitHub*), cambie la URL de la primera celda y
ejecute todas las celdas.

## Firmware del nodo de isla de calor

`nodo_isla_calor/main.py` corre en un ESP32 con MicroPython. Para simularlo en
Wokwi, cree un proyecto "ESP32 · MicroPython", copie `main.py` y `lcd_i2c.py` y
monte el circuito: DS18B20 en GPIO27, DHT22 en GPIO15, potenciómetro (en lugar
del GUVA-S12SD) en GPIO34, LCD I2C 20×4 en GPIO21/22, LED en GPIO32/33, 25/26
y 18/19 y buzzer en GPIO4.

`tests/simulador_nodo.py` ejecuta el mismo `main.py` en el computador con
sensores simulados y reconstruye lo que muestra el LCD; las pruebas
comprueban el arranque (7 lecturas), los casos de Wokwi, el escalón de
temperatura, el pico aislado y las fallas de sensores.

## Marcas de tiempo de CPU

Resultados de la Tarea 4 en Google Colab, con los mismos parámetros antes y
después:

| Operación | Original | Optimizado |
|---|---|---|
| Consulta de una corriente (`timeit`, 5 series de 1000) | 1,60 ms | 0,66 µs |
| 1000 lecturas nuevas (`time.process_time`) | 1149,7 ms | 0,781 ms |
| Construir el índice (una sola vez) | — | 1,86 ms |

`python -m benchmarks.marcas_tiempo_cpu` repite la medición sobre el código
integrado y guarda los resultados en `benchmarks/resultados_marcas_tiempo.csv`.

## Historial de integración

1. **Fase I:** se integran los módulos tal como se entregaron en cada tarea.
2. **Fase II:** se normaliza todo el sistema bajo PEP 8 (de 52 faltas a 0) y
   se resuelven los conflictos de integración: código que se ejecutaba al
   importar, estado global, umbrales repetidos y nombres sin unidad.
3. Se agregan las pruebas, las marcas de tiempo de CPU y la guía para los
   demás integrantes.

## Integrantes

| Integrante | Módulos |
|---|---|
| Carlos Hernán Ardila Castañeda | Tareas 2, 3 y 4 (todo lo anterior) |
| | |
