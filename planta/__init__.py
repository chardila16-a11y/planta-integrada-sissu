"""Sistema de monitoreo y protección de la planta.

Curso Lenguajes Interpretados (UNAD).

Integra en un solo paquete los módulos desarrollados durante el periodo:

* ``registros``: diccionario de registros del controlador solar Phocos
  CIS-MPPT (Tarea 3, escenario 5).
* ``banco_baterias``: protección por software del banco de baterías de 24 V
  (Tarea 2, escenario 5).
* ``sobrecorriente``: alertas por sobrecorriente en la subestación
  principal A, en su versión optimizada (Tarea 4, escenario 1).

El firmware en MicroPython del nodo de alerta por isla de calor
(Tarea 3, parte 2) está en la carpeta ``nodo_isla_calor``.
"""

__version__ = "1.0.0"
