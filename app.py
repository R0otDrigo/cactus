"""Demo local de Mirage: FastAPI + un index.html. Uso: python app.py"""
import io
import os
import threading
import time
import webbrowser

# Antes de importar cactus: su telemetría viene activada y la demo promete no usar internet.
os.environ["CACTUS_TELEMETRY"] = "0"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

import cactus
import uvicorn
from cactus.agent import fetch
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE = 512  # Mirage lee a 512 px
MAX_BYTES = 20 * 1024 * 1024

app = FastAPI()
state = {"status": "loading", "error": None}
model = None
lock = threading.Lock()


def use_local_files():
    """Si motor y pesos ya están en disco, evita las consultas a Hugging Face que cactus hace al arrancar."""
    engine = os.path.join(fetch.engine_cache_dir(), fetch.lib_name())
    weights = os.path.join(fetch.cache_dir(fetch.MIRAGE), fetch.base_weights(fetch.MIRAGE))
    if os.path.isfile(engine):
        os.environ.setdefault("CACTUS_LIB_PATH", engine)
    if os.path.isfile(weights):
        os.environ.setdefault("CACTUS_MIRAGE_WEIGHTS", weights)


def load():
    global model
    try:
        use_local_files()
        loaded = cactus.Mirage()
        loaded.describe(Image.new("RGB", (SIDE, SIDE)))  # la primera pasada es más lenta
        model = loaded
        state["status"] = "ready"
    except Exception as exc:
        state.update(status="error", error=f"{type(exc).__name__}: {exc}")


def normalize(raw):
    """Pasa la salida de Mirage (coordenadas 0-1000 por eje) a fracciones 0-1 y resuelve los ids a nombres."""
    def box(values):
        return [min(max(v / 1000, 0), 1) for v in values]

    def points(flat):
        return [[x / 1000, y / 1000] for x, y in zip(flat[::2], flat[1::2])]

    objects = [{
        "id": o.get("id"),
        "name": o.get("name", "?"),
        "score": o.get("score"),
        "bbox": box(o["bbox"]),
        "mask": [points(p) for p in o.get("mask") or []],
        "position": o.get("position"),
        "description": o.get("description") or {},
    } for o in raw.get("objects") or [] if o.get("bbox")]
    text = [{"string": t.get("string", ""), "score": t.get("score"), "bbox": box(t["bbox"])}
            for t in raw.get("text") or [] if t.get("bbox")]
    # "regions" son entidades sin caja, pero las relaciones también las citan.
    regions = raw.get("regions") or []
    names = {e.get("id"): e.get("name") for e in [*regions, *(raw.get("objects") or [])]}

    def ref(entity):
        return {"id": entity, "name": names.get(entity) or f"#{entity}"}

    return {
        "scene": raw.get("scene") or {},
        "objects": objects,
        "regions": regions,
        "text": text,
        "relations": [{"subject": ref(r.get("subject")), "predicate": r.get("predicate", ""),
                       "object": ref(r.get("object"))} for r in raw.get("relations") or []],
        "events": [{"actor": ref(e.get("actor")), "action": e.get("action", ""),
                    "target": ref(e["target"]) if e.get("target") is not None else None}
                   for e in raw.get("events") or []],
        "reasoning": raw.get("reasoning") or "",
    }


@app.get("/health")
def health():
    return state


@app.post("/analyze")
def analyze(image: UploadFile = File(...)):
    if state["status"] != "ready":
        raise HTTPException(503, state["error"] or "El modelo todavía se está cargando.")
    data = image.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "La imagen pesa más de 20 MB.")
    try:
        picture = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except Exception:
        raise HTTPException(400, "No se pudo leer la imagen. Usa JPG, PNG o WebP.")
    picture.thumbnail((SIDE, SIDE))
    with lock:  # así la espera de otra petición no cuenta como inferencia
        start = time.perf_counter()
        try:
            raw = model.describe(picture, mask_format="polygons")
        except Exception as exc:
            raise HTTPException(500, f"Mirage falló con esta imagen: {exc}")
        elapsed = (time.perf_counter() - start) * 1000
    return {"latency_ms": round(elapsed, 1), "image": {"width": picture.width, "height": picture.height},
            **normalize(raw), "raw": raw}


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "index.html"), headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")))
app.mount("/samples", StaticFiles(directory=os.path.join(HERE, "samples")))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")  # HOST=0.0.0.0 la abre a la red local
    threading.Thread(target=load, daemon=True).start()
    url = f"http://localhost:{port}"
    print(f"\n  Mirage en {url}  (Ctrl+C para salir)\n", flush=True)
    threading.Timer(1.5, webbrowser.open, [url]).start()
    uvicorn.run(app, host=host, port=port, log_level="warning")
