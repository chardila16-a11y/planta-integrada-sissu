# Módulos de los demás integrantes

Cada integrante agrega aquí, en una carpeta con su nombre
(por ejemplo `integrantes/nombre_apellido/`), los scripts y diccionarios que
desarrolló durante el periodo. Antes de integrarlos al paquete `planta`:

1. Renombre variables y funciones en `minusculas_con_guiones_bajos` y las
   constantes en `MAYUSCULAS`, con la unidad como sufijo
   (`voltaje_v`, `corriente_a`, `UMBRAL_TEMPERATURA_C`).
2. Mueva los umbrales numéricos a `planta/configuracion.py`.
3. Agregue una prueba en `tests/` y verifique que todo pasa:

   ```
   flake8 --count planta tests benchmarks nodo_isla_calor
   python -m pytest -q
   ```

4. Haga un commit por módulo, con un mensaje que diga qué se integró.
