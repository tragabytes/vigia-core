"""
Anti-robots de Cloudflare (D63-D64): el probe, las fuentes y el DetailWatcher
dicen «bloqueada por el anti-robots de Cloudflare» cuando la respuesta trae
`cf-mitigated: challenge`, en vez de «Too Many Requests» o «posible parser
roto». Offline: se simulan las respuestas.

Fallos que impiden:
- Workday (docencia) pasó cinco semanas sin leerse (16/11-20/12/2026): la API
  daba 429 con la comprobación de Cloudflare, el log decía «429 Too Many
  Requests», el daily salía en verde y la issue de salud decía «el selector no
  devolvió elementos (posible parser roto)». Se tomó por un límite de un día.
- el DetailWatcher releía cada día la oferta guardada de Workday y fallaba.
"""
from __future__ import annotations

import dataclasses
from contextlib import contextmanager
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest
import requests

from vigia import profile as profile_mod
from vigia._default_profile import DEFAULT
from vigia.sources import teamtailor, workday
from vigia.sources.base import (
    BloqueoAntirobots,
    RawItem,
    Source,
    comprobar_respuesta,
    motivo_antirobots,
)
from vigia.sources.teamtailor import TeamtailorPortal, TeamtailorSource
from vigia.sources.workday import WorkdayPortal, WorkdaySource
from vigia.storage import Item, Storage
from vigia.watchers.detail_watcher import EXCLUDED_SOURCES, DetailWatcher

MOTIVO_429 = "bloqueada por el anti-robots de Cloudflare (HTTP 429)"

CEU = WorkdayPortal(
    "CEU_COL", "Colegios CEU", "https://ceu.wd3.myworkdayjobs.com", "ceu", "COL",
    palabras=("historia",),
)
ISP = WorkdayPortal(
    "ISP", "ISP", "https://isp.wd3.myworkdayjobs.com", "isp", "ISP",
    palabras=("historia",),
)


def _resp(status: int, url: str = "https://x.example/", cloudflare: bool = False,
          body: bytes = b"", reason: str = "") -> requests.Response:
    """Respuesta real de `requests`, como la que da la red."""
    r = requests.Response()
    r.status_code = status
    r.url = url
    r.reason = reason or {200: "OK", 403: "Forbidden", 404: "Not Found",
                          429: "Too Many Requests"}.get(status, "")
    if cloudflare:
        r.headers["cf-mitigated"] = "challenge"
        r.headers["server"] = "cloudflare"
    r._content = body
    r._content_consumed = True
    return r


@contextmanager
def _perfil(**source_params):
    profile_mod.set_active_profile(dataclasses.replace(DEFAULT, source_params=source_params))
    try:
        yield
    finally:
        profile_mod.set_active_profile(None)


# ---------------------------------------------------------------------------
# Reconocer la respuesta
# ---------------------------------------------------------------------------

def test_reconoce_la_cabecera_de_cloudflare_con_cualquier_codigo():
    assert motivo_antirobots(_resp(429, cloudflare=True)) == MOTIVO_429
    # Colejobs la sirve como 403.
    assert motivo_antirobots(_resp(403, cloudflare=True)) == (
        "bloqueada por el anti-robots de Cloudflare (HTTP 403)")
    assert motivo_antirobots(_resp(429)) is None
    assert motivo_antirobots(_resp(200)) is None
    # Los dobles de los tests existentes (MagicMock sin cabeceras) no cuentan.
    assert motivo_antirobots(MagicMock(status_code=200)) is None


def test_comprobar_respuesta_distingue_el_anti_robots_y_sigue_siendo_httperror():
    url = "https://ceu.wd3.myworkdayjobs.com/wday/cxs/ceu/COL/jobs"
    with pytest.raises(BloqueoAntirobots) as exc:
        comprobar_respuesta(_resp(429, url=url, cloudflare=True))
    assert isinstance(exc.value, requests.HTTPError)  # los except de siempre la cogen
    assert exc.value.motivo == MOTIVO_429
    assert str(exc.value) == f"{MOTIVO_429}: {url}"

    with pytest.raises(requests.HTTPError) as exc:
        comprobar_respuesta(_resp(429, url=url))
    assert not isinstance(exc.value, BloqueoAntirobots)

    comprobar_respuesta(_resp(200))  # no lanza


# ---------------------------------------------------------------------------
# Probe
# ---------------------------------------------------------------------------

class _Fuente(Source):
    name = "fuente"
    probe_url = "https://www.colejobs.es/"

    def fetch(self, since_date: date) -> list[RawItem]:
        return []


def test_probe_dice_anti_robots_y_no_el_codigo():
    """Antes: `detail` = «Forbidden» / «Too Many Requests»."""
    r = _resp(403, url=_Fuente.probe_url, cloudflare=True)
    with patch("vigia.sources.base.requests.head", return_value=r), \
            patch("vigia.sources.base.requests.get", return_value=r):
        res = _Fuente().probe()
    assert res["status"] == "error"
    assert res["code"] == 403
    assert res["detail"] == "bloqueada por el anti-robots de Cloudflare (HTTP 403)"


def test_probe_por_selector_dice_anti_robots_y_no_content_check():
    class _ConSelector(_Fuente):
        def probe_content_count(self):
            return self._probe_count_selector("https://www.colejobs.es/ofertas", "div.oferta")

    bloqueo = _resp(403, url="https://www.colejobs.es/ofertas", cloudflare=True)
    with patch("vigia.sources.base.requests.head", return_value=_resp(200)), \
            patch("vigia.sources.base.requests.get", return_value=bloqueo):
        res = _ConSelector().probe()
    assert res["status"] == "error"
    assert res["detail"].startswith("bloqueada por el anti-robots de Cloudflare (HTTP 403)")
    assert "content-check" not in res["detail"]


def test_probe_de_workday_dice_anti_robots_y_no_parser_roto():
    """Lo que pasó del 16/11 al 20/12/2026: la página del portal respondía al
    HEAD del probe con 200 y la API, con la comprobación de Cloudflare."""
    def post(url, **kw):
        return _resp(429, url=url, cloudflare=True)

    with _perfil(workday={"portales": [CEU, ISP]}), \
            patch("vigia.sources.base.requests.head", return_value=_resp(200)), \
            patch.object(workday.requests, "post", side_effect=post):
        res = WorkdaySource().probe()
    assert res["status"] == "error"
    assert "parser roto" not in res["detail"]
    assert res["detail"] == (
        f"{MOTIVO_429} — listados: {CEU.api_url}, {ISP.api_url}")


def test_probe_de_workday_separa_bloqueado_de_vacio():
    def post(url, **kw):
        if "isp" in url:
            r = _resp(200, url=url)
            r._content = b'{"total": 0, "jobPostings": []}'
            return r
        return _resp(429, url=url, cloudflare=True)

    with _perfil(workday={"portales": [CEU, ISP]}), \
            patch("vigia.sources.base.requests.head", return_value=_resp(200)), \
            patch.object(workday.requests, "post", side_effect=post):
        res = WorkdaySource().probe()
    assert res["detail"] == f"{MOTIVO_429} — listados: {CEU.api_url} — vacíos: {ISP.api_url}"


def test_probe_de_teamtailor_anota_el_bloqueo():
    portal = TeamtailorPortal("SEK", "SEK", "https://empleo.sek.es/jobs.rss")
    bloqueo = _resp(429, url=portal.rss_url, cloudflare=True)
    with _perfil(teamtailor={"portales": [portal]}), \
            patch.object(teamtailor.requests, "get", return_value=bloqueo):
        s = TeamtailorSource()
        assert s.probe_content_count() == 0
    assert s.probe_blocked_listings == {portal.rss_url: MOTIVO_429}


def test_probe_sin_bloqueo_sigue_diciendo_parser_roto():
    def post(url, **kw):
        r = _resp(200, url=url)
        r._content = b'{"total": 0, "jobPostings": []}'
        return r

    with _perfil(workday={"portales": [CEU]}), \
            patch("vigia.sources.base.requests.head", return_value=_resp(200)), \
            patch.object(workday.requests, "post", side_effect=post):
        res = WorkdaySource().probe()
    assert res["detail"] == (
        "HTTP OK pero el selector no devolvió elementos (posible parser roto)"
        f" — listados vacíos: {CEU.api_url}")


# ---------------------------------------------------------------------------
# Lectura
# ---------------------------------------------------------------------------

def test_lectura_de_workday_dice_anti_robots_en_el_log():
    """Antes: «CEU_COL página 0: 429 Client Error: Too Many Requests for url…»."""
    with _perfil(workday={"portales": [CEU]}), \
            patch.object(workday.requests, "post",
                         side_effect=lambda url, **kw: _resp(429, url=url, cloudflare=True)):
        s = WorkdaySource()
        items = s.fetch(since_date=date.today() - timedelta(days=3))
    assert items == []
    assert s.last_errors == [f"CEU_COL página 0: {MOTIVO_429}: {CEU.api_url}"]


# ---------------------------------------------------------------------------
# DetailWatcher
# ---------------------------------------------------------------------------

def _guardar(storage: Storage, source: str, url: str) -> None:
    item = Item(source=source, url=url, titulo="Spanish Teacher",
                fecha=date(2026, 10, 26), categoria="ele")
    storage.save(item)
    storage._conn.execute(
        "UPDATE items SET deadline_inscripcion = ? WHERE id_hash = ?",
        ("2099-01-01", item.id_hash),
    )
    storage._conn.commit()


def test_watcher_no_relee_ofertas_de_workday(tmp_path):
    """La oferta de ISP en Panamá guardada el 26/10 daba 429 cada día."""
    assert "workday" in EXCLUDED_SOURCES
    s = Storage(db_path=tmp_path / "seen.db")
    _guardar(s, "workday", "https://internationalschools.wd3.myworkdayjobs.com/"
                           "ISPCareers/job/Boston-School-International-Panama/"
                           "Spanish-Teacher_JR215216")
    with patch("vigia.watchers.detail_watcher.requests.get") as get:
        DetailWatcher(s).run()
    s.close()
    assert get.call_count == 0


def test_watcher_dice_anti_robots_en_el_error(tmp_path):
    url = "https://colegio.example/oferta/1"
    s = Storage(db_path=tmp_path / "seen.db")
    _guardar(s, "teamtailor", url)
    dw = DetailWatcher(s)
    with patch("vigia.watchers.detail_watcher.requests.get",
               return_value=_resp(403, url=url, cloudflare=True)):
        dw.run()
    s.close()
    assert dw.last_errors == [
        f"teamtailor {url}: bloqueada por el anti-robots de Cloudflare (HTTP 403)"]
