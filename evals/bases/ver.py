"""
Enseña lo que se leería en las bases de cada convocatoria del BOE y del BOCM, también
de las cerradas, con la base de producción de un bot y sin guardar ni publicar nada
(spec 006). Una línea JSON por convocatoria: lo comprobado y lo que dijo la IA.

    python evals/bases/ver.py enfermeria seen.db [principio del id…] > bases.jsonl
"""
from __future__ import annotations

import json
import logging
import shutil
import sys
import tempfile
from pathlib import Path

bot, base, *solo = sys.argv[1:]

from vigia.profile import get_active_profile, set_active_profile  # noqa: E402

if bot == "docencia":
    from vigia_docencia.profile import PERFIL_DOCENCIA
    set_active_profile(PERFIL_DOCENCIA)

import anthropic  # noqa: E402

from vigia import enricher, leer_bases, procesos  # noqa: E402
from vigia.storage import Storage  # noqa: E402

logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
copia = Path(tempfile.mkdtemp()) / "seen.db"
shutil.copy(base, copia)
cliente, modelo = anthropic.Anthropic(timeout=90), get_active_profile().enricher_model
preguntar, dicho = leer_bases._preguntar, {}


def _apuntando(*args):
    dicho.clear()
    dicho.update(preguntar(*args))
    return dicho


leer_bases._preguntar = _apuntando
total = enricher._uso_vacio()
for grupo in procesos.cargar(Storage(copia)):
    item = procesos.anuncio_de(grupo)
    if not item or (solo and not any(grupo[0].id_hash.startswith(s) for s in solo)):
        continue
    uso = enricher._uso_vacio()
    dicho.clear()
    datos = leer_bases.leer(cliente, modelo, item, uso)
    print(json.dumps({"bot": bot, "modelo": modelo, "id": grupo[0].id_hash[:10],
                      "oficial": item.titulo[:200], "anuncio": item.url, "leido": datos,
                      "dijo": dicho, "entra": uso["entrada"], "sale": uso["salida"]},
                     ensure_ascii=False), flush=True)
    total = {k: total[k] + uso[k] for k in total}
enricher._log_uso("bases", total, modelo)
