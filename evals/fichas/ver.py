"""
Enseña las fichas del panel que escribiría la IA, con la base de producción de
un bot, sin guardar ni publicar nada (spec 005). Una línea JSON por ficha.

    python evals/fichas/ver.py enfermeria claude-sonnet-4-6 seen.db > fichas.jsonl
"""
from __future__ import annotations

import dataclasses
import json
import logging
import shutil
import sys
import tempfile
from pathlib import Path

bot, modelo, base = sys.argv[1:4]

from vigia.profile import get_active_profile, set_active_profile  # noqa: E402

if bot == "docencia":
    from vigia_docencia.profile import PERFIL_DOCENCIA as perfil
else:
    perfil = get_active_profile()
set_active_profile(dataclasses.replace(perfil, panel={**perfil.panel, "modelo": modelo}))

from vigia import fichas, procesos  # noqa: E402
from vigia.storage import Storage  # noqa: E402

logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
copia = Path(tempfile.mkdtemp()) / "seen.db"
shutil.copy(base, copia)
storage = Storage(copia)
fichas.completar(storage, limite=400)
grupos = {g[0].id_hash: g for g in procesos.cargar(storage)}
for clave, f in storage.get_fichas().items():
    print(json.dumps({"bot": bot, "modelo": modelo, "id": clave, "huella": f["huella"],
                      "oficial": grupos[clave][-1].titulo[:160], "ficha": f["datos"]},
                     ensure_ascii=False))
