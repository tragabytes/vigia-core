"""
Enseña lo que se leería en las bases de cada convocatoria del BOE y del BOCM, también
de las cerradas, con la base de producción de un bot y sin guardar ni publicar nada
(spec 006). Una línea JSON por convocatoria: lo comprobado y lo que dijo la IA. Y otra
con qué tipo de plaza es y cuánto se cobra, si el bot lo dice.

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

from vigia import enricher, leer_bases, procesos, sueldo  # noqa: E402
from vigia.storage import Storage  # noqa: E402

logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
copia = Path(tempfile.mkdtemp()) / "seen.db"
shutil.copy(base, copia)
cliente, modelo = anthropic.Anthropic(timeout=90), get_active_profile().enricher_model
preguntar, dicho, empieza = leer_bases._preguntar, {}, []


def _apuntando(*args):
    dicho.clear()
    dicho.update(preguntar(*args))
    empieza[:] = [args[2][:200]]
    return dicho


leer_bases._preguntar = _apuntando
total = enricher._uso_vacio()
filas = get_active_profile().sueldos
preguntas = [(leer_bases.leer, lambda g: procesos.anuncio_de(g) or procesos.del_colegio(g))]
if filas is not None:
    preguntas.append((leer_bases.cuanto, procesos.la_que_convoca))
for grupo in procesos.cargar(Storage(copia)):
    if solo and not any(grupo[0].id_hash.startswith(s) for s in solo):
        continue
    for lee, de_cual in preguntas:
        item, uso = de_cual(grupo), enricher._uso_vacio()
        if not item:
            continue
        dicho.clear()
        empieza.clear()
        datos = lee(cliente, modelo, item, uso)
        linea = {"linea": sueldo.linea(sueldo.cobra(datos, filas))} if "sueldo" in datos else {}
        print(json.dumps({"bot": bot, "modelo": modelo, "id": grupo[0].id_hash[:10],
                          "que": lee.__name__, **linea,
                          "oficial": item.titulo[:200], "anuncio": item.url, "leido": datos,
                          "dijo": dicho, "empieza": empieza, "entra": uso["entrada"], "sale": uso["salida"]},
                         ensure_ascii=False), flush=True)
        total = {k: total[k] + uso[k] for k in total}
enricher._log_uso("bases", total, modelo)
