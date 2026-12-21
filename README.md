# Demo de Mirage

Demo web local del modelo de visión [Mirage](https://huggingface.co/Cactus-Compute/mirage) de Cactus Compute. Analiza una foto o la cámara y muestra descripción, objetos, máscaras, texto, relaciones y razonamiento. Todo corre en la CPU de tu computadora.

## Cómo correrla

Necesitas Python 3.10 o posterior, de 64 bits.

- **Windows:** doble clic en `run.bat`
- **Linux:** `./run.sh`

Se abre `http://localhost:8000` en el navegador. Para usar otro puerto, define `PORT` antes de arrancar.

**La primera vez necesita internet** para bajar las dependencias, el motor y el modelo. Córrela una vez antes del evento. Después arranca y funciona con el WiFi apagado.

## Antes de presentar

1. Corre la demo en la misma computadora que vas a usar y prueba los tres ejemplos.
2. Apaga el WiFi, reinicia la demo y vuelve a probar.
3. Abre la cámara una vez para dejar dado el permiso del navegador.
4. Conecta la laptop a la corriente y cierra programas pesados: la latencia que se muestra es la real.

## Problemas comunes

| Problema | Solución |
| --- | --- |
| "El modelo no cargó" la primera vez | Falta internet para la descarga. Conéctate y reinicia. |
| El puerto 8000 está ocupado | Windows: `set PORT=8010` y luego `run.bat`. Linux: `PORT=8010 ./run.sh`. |
| La cámara no abre | Entra por `http://localhost`, no por la IP. Da permiso en el navegador y cierra Zoom, Teams u OBS. |
| La cámara no aparece en la máquina virtual | Conéctala a la VM desde el menú de dispositivos de VMware, o corre la demo en Windows. |
| `run.bat` no encuentra Python | Instálalo desde python.org y marca "Add Python to PATH". |
| La instalación quedó a medias | Borra la carpeta `.venv` (Linux) o `.venv-win` (Windows) y vuelve a correr. |

## Qué devuelve Mirage

`describe()` devuelve un `dict` con `scene`, `objects`, `regions`, `text`, `relations`, `events` y `reasoning`.

- `bbox` es `[x1, y1, x2, y2]`, de 0 a 1000 en cada eje.
- `mask` es un polígono plano `[x, y, x, y, …]` en la misma escala. La demo pide `mask_format="polygons"`, que devuelve una lista de polígonos por objeto.
- `relations` y `events` citan objetos por `id`. Varias cajas pueden compartir un mismo `id`.
- `regions` son entidades sin caja.

`POST /analyze` (campo multipart `image`) devuelve esos datos con coordenadas de 0 a 1, más `latency_ms` y la salida original en `raw`.

## Privacidad

`cactus-compute` trae telemetría de uso activada. `app.py` la desactiva y, cuando el modelo ya está descargado, evita que el paquete consulte Hugging Face al arrancar.

## Pruebas

`.venv/bin/python test_app.py` corre el modelo real con los tres ejemplos.

## Créditos

Fotos CC0 de Wikimedia Commons: [letrero](https://commons.wikimedia.org/wiki/File:Aberfeldy_welcome_sign_01.jpg) y [sala](https://commons.wikimedia.org/wiki/File:Furnished_living_room._(Unsplash).jpg), ambas recortadas, y [vacas](https://commons.wikimedia.org/wiki/File:Cow_in_the_meadow_(31031181906).jpg). Tipografía Saira, licencia OFL (`static/saira-LICENSE.txt`).
