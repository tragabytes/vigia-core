"""
Alerta de salud de fuentes vía GitHub issue.

Lee el `sources_status.json` que produce `--probe` y mantiene UNA issue de salud
por repositorio: la abre/actualiza cuando una fuente lleva `DIAS_AVERIA` días
seguidos fallando (URL caída, selector roto o anti-robots) y la cierra cuando ya no
queda ninguna así.

Cuentan el PROBE y la LECTURA (`dias_fallando`, el peor de los dos). Los fallos
sueltos son timeouts pasajeros: se ven en el panel, pero no abren issue. Antes sí, y
la de enfermería (#58) estuvo abierta desde el 19/12/2026 por una fuente distinta
cada día. El fallo del probe tampoco cuenta el día en que la fuente trajo algo
(`leida_hoy`). La issue se asigna al dueño del repo, para que le llegue el correo de
GitHub: Workday y TES pasaron 34 y 30 días con la issue abierta sin que nadie la viera.

Idempotente y silencioso: sin `GITHUB_REPOSITORY`/`GITHUB_TOKEN` (runs locales)
hace no-op, igual que el enricher sin `ANTHROPIC_API_KEY`. Nunca aborta.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Optional

import requests

from vigia.profile import get_active_profile

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"
# Marcador oculto en el body para localizar la issue de salud sin depender de
# labels (que habría que crear/gestionar). El set de fuentes se embebe aparte
# para detectar cambios sin comentar en cada probe.
_MARKER = "<!-- vigia-health -->"
_SET_RE = re.compile(r"<!-- set:(.*?) -->")
_TIMEOUT = 20
# Días distintos seguidos fallando para darla por avería. Medido en 45 dailies de
# cada bot (oct-dic 2026): 6 avisos, 4 de ellos averías largas de verdad.
DIAS_AVERIA = 3


def run_health_issue(status_path: Path) -> int:
    """Punto de entrada del modo `--health-issue`. Devuelve exit code (0)."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not repo or not token:
        logger.info(
            "health-issue: sin GITHUB_REPOSITORY/GH_TOKEN — no-op (run local)"
        )
        return 0

    failing = _read_failing_sources(Path(status_path))
    if failing is None:
        logger.info("health-issue: sources_status.json ausente/ilegible — no-op")
        return 0

    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })

    existing = _find_open_issue(session, repo)

    if failing:
        if existing is None:
            _create_issue(session, repo, failing)
            logger.info(
                "health-issue: creada issue con %d fuentes en error", len(failing)
            )
        else:
            _update_issue(session, repo, existing, failing)
            logger.info(
                "health-issue: actualizada issue #%s (%d fuentes)",
                existing["number"], len(failing),
            )
    elif existing is not None:
        _close_issue(session, repo, existing)
        logger.info("health-issue: cerrada issue #%s (sin averías)", existing["number"])
    else:
        logger.info("health-issue: sin errores y sin issue abierta — nada que hacer")
    return 0


def _read_failing_sources(status_path: Path) -> Optional[list[dict]]:
    """Fuentes con `status == "error"` del sources_status.json.

    Devuelve `None` si el fichero no existe o no es legible (no podemos afirmar
    "todo OK", así que el caller hace no-op y NO cierra la issue por error).
    """
    try:
        data = json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("health-issue: no se pudo leer %s: %s", status_path, exc)
        return None
    if not isinstance(data, list):
        return None
    failing = [
        {
            "name": e.get("name", "?"),
            "code": e.get("code"),
            # Si faltan boletines, cuáles; el probe solo dice si contesta la portada.
            "detail": e.get("ultimo_error" if e.get("faltan") else "detail") or "",
            "url": e.get("url", "") or "",
            "faltan": e.get("faltan") or [],
            "dias": e.get("dias_fallando") or 0,
            "desde": e.get("fallando_desde") or "",
        }
        for e in data
        if isinstance(e, dict) and _averiada(e)
    ]
    for e in failing:
        if not e["detail"]:
            e["detail"] = next(
                (d.get("ultimo_error") or "" for d in data if d.get("name") == e["name"]),
                "",
            )
    failing.sort(key=lambda e: e["name"])
    return failing


def _averiada(e: dict) -> bool:
    if e.get("dias_fallando"):
        return e["dias_fallando"] >= DIAS_AVERIA
    # En error y sin racha: no se pudo apuntar en la base cuántos días lleva.
    # Mejor avisar de más que callar.
    return e.get("status") == "error" and not e.get("leida_hoy")


def _source_set(failing: list[dict]) -> str:
    # El «!» marca la avería larga: al aparecer, el conjunto cambia y se avisa.
    return ",".join(
        e["name"] + ("!" if e["dias"] >= DIAS_AVERIA else "") for e in failing
    )


def _averias(failing: list[dict]) -> list[dict]:
    return [e for e in failing if e["dias"] >= DIAS_AVERIA]


def _asignado(failing: list[dict]) -> dict:
    """Asignar la issue al dueño del repo es lo que hace que GitHub le escriba."""
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER")
    return {"assignees": [owner]} if owner and _averias(failing) else {}


def _titulo(failing: list[dict]) -> str:
    """El título es el asunto del correo de GitHub: dice qué fuente es sin abrirlo."""
    nombres = get_active_profile().nombres_fuente
    quien = [nombres.get(e["name"], e["name"].replace("_", " ").title()) for e in failing]
    if len(quien) == 1:
        (e,), (n,) = failing, quien
        if e["faltan"]:
            k = len(e["faltan"])
            return f"🔴 {n}: {k} {'boletín' if k == 1 else 'boletines'} sin leer"
        return f"🔴 {n} lleva {e['dias']} días sin leerse" if e["dias"] else f"🔴 {n} no se puede leer"
    if len(quien) > 3:  # GitHub no admite más de 256 letras
        quien = quien[:3] + [f"{len(quien) - 3} más"]
    y = "e" if quien[-1].startswith("I") else "y"
    return f"🔴 {', '.join(quien[:-1])} {y} {quien[-1]} llevan días fallando"


def _render_body(failing: list[dict]) -> str:
    lines = [
        _MARKER,
        f"<!-- set:{_source_set(failing)} -->",
        "",
        f"Hay fuentes que llevan **{DIAS_AVERIA} días o más seguidos** fallando (URL caída,",
        "selector roto o bloqueo del anti-robots). Mientras dure, lo que publiquen no",
        "llega. Un bloqueo del anti-robots no se fuerza.",
        "",
        "| Fuente | Días seguidos | Code | Detalle | URL |",
        "|---|---|---|---|---|",
    ]
    for e in failing:
        detail = e["detail"].replace("|", "\\|").replace("\n", " ")[:120]
        dias = f"**{e['dias']}** (desde {e['desde']})" if e["dias"] else "1"
        lines.append(f"| `{e['name']}` | {dias} | {e['code']} | {detail} | {e['url']} |")
    lines += [
        "",
        "_Esta issue se actualiza sola en cada probe y se cierra cuando no queda ninguna averiada._",
    ]
    return "\n".join(lines)


def _find_open_issue(session: requests.Session, repo: str) -> Optional[dict]:
    resp = session.get(
        f"{GITHUB_API}/repos/{repo}/issues",
        params={"state": "open", "per_page": 100},
        timeout=_TIMEOUT,
    )
    resp.raise_for_status()
    for issue in resp.json():
        if "pull_request" in issue:
            continue  # /issues también lista PRs
        if _MARKER in (issue.get("body") or ""):
            return issue
    return None


def _create_issue(session: requests.Session, repo: str, failing: list[dict]) -> None:
    session.post(
        f"{GITHUB_API}/repos/{repo}/issues",
        json={"title": _titulo(failing), "body": _render_body(failing),
              **_asignado(failing)},
        timeout=_TIMEOUT,
    ).raise_for_status()


def _update_issue(
    session: requests.Session, repo: str, issue: dict, failing: list[dict]
) -> None:
    number = issue["number"]
    prev_match = _SET_RE.search(issue.get("body") or "")
    prev_set = prev_match.group(1) if prev_match else ""
    changed = _source_set(failing) != prev_set
    # Refresca siempre el body (códigos/detalles pueden variar) y el título.
    session.patch(
        f"{GITHUB_API}/repos/{repo}/issues/{number}",
        json={"title": _titulo(failing), "body": _render_body(failing),
              **(_asignado(failing) if changed else {})},
        timeout=_TIMEOUT,
    ).raise_for_status()
    # Comenta SOLO si cambió el conjunto de fuentes (evita spam diario).
    if changed:
        names = ", ".join(e["name"] for e in failing)
        texto = f"⚠️ Conjunto de fuentes en error actualizado: {names}"
        averias = _averias(failing)
        if averias:
            texto += "\n\n🔴 Sin leerse varios días seguidos: " + ", ".join(
                f"**{e['name']}** ({e['dias']} días, desde {e['desde']})"
                for e in averias
            ) + ". Toca mirarla: arreglarla o desactivarla."
        session.post(
            f"{GITHUB_API}/repos/{repo}/issues/{number}/comments",
            json={"body": texto},
            timeout=_TIMEOUT,
        ).raise_for_status()


def _close_issue(session: requests.Session, repo: str, issue: dict) -> None:
    number = issue["number"]
    session.post(
        f"{GITHUB_API}/repos/{repo}/issues/{number}/comments",
        json={"body": f"✅ Ninguna fuente lleva {DIAS_AVERIA} días seguidos fallando. Cerrando."},
        timeout=_TIMEOUT,
    ).raise_for_status()
    session.patch(
        f"{GITHUB_API}/repos/{repo}/issues/{number}",
        json={"state": "closed"},
        timeout=_TIMEOUT,
    ).raise_for_status()
