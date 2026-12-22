"""
Copia el panel (spec 005) a la carpeta que se publica:

    python -m vigia.publicar_panel /tmp/panel-nucleo

Lo llama el `daily.yml` de cada bot justo antes de publicar. La versión del
núcleo va en las direcciones del `.css` y el `.js`: sin eso, tras una subida el
teléfono podría juntar una página nueva con un código viejo.
"""
from __future__ import annotations

import shutil
import sys
from importlib import metadata
from pathlib import Path

ORIGEN = Path(__file__).parent / "panel"


def publicar(destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    try:
        version = metadata.version("vigia-core")
    except metadata.PackageNotFoundError:
        version = "local"
    for f in ORIGEN.iterdir():
        if f.is_file():
            shutil.copy(f, destino / f.name)
    pagina = (ORIGEN / "index.html").read_text(encoding="utf-8")
    for f in ("panel.css", "panel.js"):
        pagina = pagina.replace(f'"{f}"', f'"{f}?v={version}"')
    (destino / "index.html").write_text(pagina, encoding="utf-8")


if __name__ == "__main__":
    publicar(Path(sys.argv[1]))
    print(f"Panel copiado a {sys.argv[1]}")
