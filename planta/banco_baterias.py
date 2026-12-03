# Tarea 2 - Escenario 5: Gestión de voltaje en banco de baterías (INA219)
voltios = 24.0
chequeo_baterias = True
MAX_CICLOS = 20
ciclos = 0

while chequeo_baterias and ciclos < MAX_CICLOS:
    ciclos += 1
    if voltios > 30:
        print("PELIGRO: Sobretensión extrema. Fusible abierto.")
        chequeo_baterias = False
    elif voltios < 21:
        print("Protección: Desconexión de carga por descarga")
        voltios += 1.0
    elif voltios >= 21 and voltios <= 27.5:
        print("Protección: Sistema operativo en flotación")
        voltios += 0.2
    else:
        print("Protección: Disipador térmico activado")
        voltios -= 1.5
