"""Prueba rápida: python test_app.py (usa el modelo real con las imágenes de /samples)."""
import io
import os

from fastapi import HTTPException, UploadFile

import app

empty = app.normalize({})
assert empty["objects"] == [] and empty["text"] == [] and empty["reasoning"] == ""

out = app.normalize({
    "objects": [{"id": 1, "name": "cow", "bbox": [0, 250, 500, 1004], "mask": [[0, 0, 500, 0, 500, 1000]]},
                {"id": 2, "name": "sin caja"}],
    "regions": [{"id": 3, "name": "grass"}],
    "relations": [{"subject": 1, "predicate": "on", "object": 3}, {"subject": 9, "predicate": "on", "object": 1}],
    "events": [{"actor": 1, "action": "walking"}],
})
assert len(out["objects"]) == 1
assert out["objects"][0]["bbox"] == [0, .25, .5, 1]
assert out["objects"][0]["mask"] == [[[0, 0], [.5, 0], [.5, 1]]]
assert out["relations"][0]["object"]["name"] == "grass"
assert out["relations"][1]["subject"]["name"] == "#9"
assert out["events"][0]["target"] is None


def status(data):
    try:
        return app.analyze(UploadFile(io.BytesIO(data)))
    except HTTPException as exc:
        return exc.status_code


assert status(b"") == 503
app.load()
assert app.state["status"] == "ready", app.state
assert status(b"esto no es una imagen") == 400
for name in ("texto", "objetos", "escena"):
    with open(os.path.join(app.HERE, "samples", name + ".jpg"), "rb") as f:
        r = status(f.read())
    assert r["objects"], name
    print(f'{name}: {r["latency_ms"]} ms, {len(r["objects"])} objetos, {len(r["relations"])} relaciones, '
          f'texto={[t["string"] for t in r["text"]]}')
assert any("ABERFELDY" in t["string"] for t in status(open(app.HERE + "/samples/texto.jpg", "rb").read())["text"])
print("OK")
