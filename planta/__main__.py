"""Demostración del sistema integrado: ``python -m planta``."""

from planta.banco_baterias import simular_proteccion
from planta.registros import MAPA_MPPT, buscar_registro, describir_registro
from planta.sobrecorriente import MonitorSobrecorriente


def main():
    """Ejecuta un recorrido corto por los tres módulos de la planta."""
    print("=== 1. Registros del controlador solar Phocos CIS-MPPT ===")
    for consulta in ("0x11", "LOAD_RELAY", "0x99"):
        direccion, datos = buscar_registro(consulta, MAPA_MPPT)
        if datos is None:
            print(f"Consulta '{consulta}': registro no encontrado.")
        else:
            print(describir_registro(direccion, datos))

    print("\n=== 2. Protección del banco de baterías de 24 V ===")
    simular_proteccion(20.5, max_ciclos=2)
    simular_proteccion(27.0, max_ciclos=6)
    simular_proteccion(30.5, max_ciclos=6)

    print("\n=== 3. Alertas de sobrecorriente en la subestación ===")
    monitor = MonitorSobrecorriente()
    for corriente_a in (30.2, 12.8, -3.0):
        existe = monitor.buscar_valor_critico(corriente_a)
        print(f"  {corriente_a} A registrada en el historial: {existe}")


if __name__ == "__main__":
    main()
