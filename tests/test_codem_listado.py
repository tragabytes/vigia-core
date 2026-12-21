"""
Tests de `CODEMListadoSource`: CODEM leído desde el listado de su web (D73).

Desde el 16/12/2026 el RSS de actualidad no llegaba (más de 90 s y un 504 del
cortafuegos de CODEM). El listado `/actualidad` pagina con un botón ASP.NET
(«Siguiente») y trae 10 noticias por página; el texto entero está en la ficha
de cada noticia.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock

import requests

from vigia._default_profile import DEFAULT
from vigia.sources.codem import (
    CODEM_SECCIONES,
    CODEMListadoSource,
    _BOTON_SIGUIENTE,
)

URL_ACTUALIDAD = dict(CODEM_SECCIONES)["actualidad"]
URL_EMPLEO = dict(CODEM_SECCIONES)["empleo"]


def _li(cod: str, fecha: str, titulo: str, resumen: str = "Resumen breve") -> str:
    href = f"Canales/Ficha.aspx?IdMenu=8babeabd&amp;Cod={cod}&amp;Idioma=es-ES"
    return f"""
    <li>
      <a class="AImagenListado" href="/{href}"><img src="x.jpg"/></a>
      <span class="Fecha">{fecha}</span>
      <br class="SaltoLinea"/>
      <a href="{href}" id="ctl00_ch_repResultados_ctl00_hreInformacion">{titulo}</a>
      <p id="ctl00_ch_repResultados_ctl00_pResumen">{resumen}</p>
    </li>"""


def _listado(filas: list[str], siguiente: bool = True, viewstate: str = "VS1") -> str:
    boton = (
        f'<input type="submit" name="{_BOTON_SIGUIENTE}" value="Siguiente" class="Siguiente"/>'
        if siguiente else ""
    )
    return f"""<html><body><form method="post" action="/actualidad">
      <input type="hidden" name="__VIEWSTATE" value="{viewstate}"/>
      <input type="hidden" name="__EVENTVALIDATION" value="EV"/>
      <input type="hidden" name="__EVENTTARGET" value=""/>
      <ul id="ctl00_ch_ulResultados" class="pagina0">{''.join(filas)}</ul>
      <div id="ctl00_ch_wcuPaginacion_panBotonera">{boton}</div>
    </form></body></html>"""


def _ficha(texto: str) -> str:
    return f"""<html><body>
      <div id="ctl00_ch_panFicha" class="Ficha"><p>{texto}</p></div>
      <div class="cookies">Política de cookies</div>
    </body></html>"""


def _resp(text: str, status: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status
    resp.text = text
    resp.headers = {}
    resp.url = ""
    if status >= 400:
        resp.raise_for_status.side_effect = requests.HTTPError(f"{status} Error")
    return resp


class FakeSesion:
    """Sustituye a `requests.Session`. `rutas` va de URL a respuesta (o
    excepción); `paginas` es la lista de respuestas que va dando cada POST de
    «Siguiente», por URL de listado."""

    def __init__(self, rutas: dict, paginas: dict = None):
        self.rutas = rutas
        self.paginas = {k: list(v) for k, v in (paginas or {}).items()}
        self.headers: dict = {}
        self.gets: list[str] = []
        self.posts: list[tuple[str, dict]] = []

    def get(self, url, **kwargs):
        self.gets.append(url)
        valor = self.rutas.get(url)
        if valor is None:
            # Las fichas se piden por su URL absoluta: se buscan por el Cod.
            valor = next((v for k, v in self.rutas.items() if k in url), None)
        if isinstance(valor, Exception):
            raise valor
        if valor is None:
            return _resp("<html></html>", 404)
        return valor

    def post(self, url, data=None, **kwargs):
        self.posts.append((url, dict(data or {})))
        valor = self.paginas[url].pop(0)
        if isinstance(valor, Exception):
            raise valor
        return valor


def _instalar(monkeypatch, sesion: FakeSesion) -> FakeSesion:
    monkeypatch.setattr("vigia.sources.codem.requests.Session", lambda: sesion)
    return sesion


def _vacio_empleo() -> dict:
    """Empleo público tal como está hoy: solo noticias viejas, sin «Siguiente»."""
    return {URL_EMPLEO: _resp(_listado([_li("E1", "11/11/2025", "Bolsa de enfermería")], siguiente=False))}


class TestPerfil:
    def test_el_perfil_de_enfermeria_usa_el_listado(self):
        assert DEFAULT.extra_sources["codem"] is CODEMListadoSource
        assert CODEMListadoSource.name == "codem"

    def test_probe_mira_el_listado_de_actualidad(self, monkeypatch):
        src = CODEMListadoSource()
        assert src.probe_url == URL_ACTUALIDAD
        html = _listado([_li("A1", "21/12/2026", "a"), _li("A2", "20/12/2026", "b")])
        monkeypatch.setattr(
            "vigia.sources.base.requests.get", lambda *a, **k: _resp(html)
        )
        assert src.probe_content_count() == 2


class TestLectura:
    def test_noticia_con_enlace_propio_fecha_y_texto_de_la_ficha(self, monkeypatch):
        rutas = {
            URL_ACTUALIDAD: _resp(_listado([
                _li("A1", "21/12/2026", "El Canal de Isabel II convoca una plaza",
                    resumen="Resumen corto"),
                _li("A0", "01/12/2026", "Noticia vieja de enfermería"),
            ])),
            "Cod=A1": _resp(_ficha("Plaza de enfermera especialista en Enfermería del Trabajo")),
            **_vacio_empleo(),
        }
        sesion = _instalar(monkeypatch, FakeSesion(rutas))

        src = CODEMListadoSource()
        items = src.fetch(date(2026, 12, 18))

        assert len(items) == 1
        item = items[0]
        assert item.source == "codem"
        assert item.title == "El Canal de Isabel II convoca una plaza"
        assert item.url == (
            "https://www.codem.es/Canales/Ficha.aspx?IdMenu=8babeabd&Cod=A1&Idioma=es-ES"
        )
        assert item.date == date(2026, 12, 21)
        assert "Enfermería del Trabajo" in item.text
        assert item.extra == {"feed": "actualidad"}
        assert src.last_errors == []
        # La noticia vieja no se abre y no hace falta la página 2.
        assert not any("Cod=A0" in u for u in sesion.gets)
        assert sesion.posts == []

    def test_palabra_clave_solo_en_la_ficha_tambien_cuenta(self, monkeypatch):
        rutas = {
            URL_ACTUALIDAD: _resp(_listado([
                _li("A1", "21/12/2026", "Jornada del colegio", resumen="Programa"),
                _li("A2", "20/12/2026", "Premio a una colegiada", resumen="Entrega"),
                _li("A0", "01/12/2026", "Vieja"),
            ])),
            "Cod=A1": _resp(_ficha("Mesa sobre salud laboral en los hospitales")),
            "Cod=A2": _resp(_ficha("Un acto social sin más")),
            **_vacio_empleo(),
        }
        _instalar(monkeypatch, FakeSesion(rutas))

        items = CODEMListadoSource().fetch(date(2026, 12, 18))

        assert [i.title for i in items] == ["Jornada del colegio"]

    def test_pasa_de_pagina_mientras_la_mas_vieja_siga_en_el_periodo(self, monkeypatch):
        pagina1 = _listado([
            _li("A1", "21/12/2026", "Enfermería uno"),
            _li("A2", "15/12/2026", "Enfermería dos"),
        ], viewstate="VS-P1")
        pagina2 = _listado([
            _li("A3", "12/12/2026", "Enfermería tres"),
            _li("A4", "02/12/2026", "Enfermería cuatro"),
        ], viewstate="VS-P2")
        rutas = {
            URL_ACTUALIDAD: _resp(pagina1),
            "Cod=A": _resp(_ficha("texto")),
            **_vacio_empleo(),
        }
        sesion = _instalar(
            monkeypatch, FakeSesion(rutas, paginas={URL_ACTUALIDAD: [_resp(pagina2)]})
        )

        items = CODEMListadoSource().fetch(date(2026, 12, 10))

        assert [i.title for i in items] == ["Enfermería uno", "Enfermería dos", "Enfermería tres"]
        # Un solo POST: la página 2 ya llega a antes del periodo.
        assert len(sesion.posts) == 1
        url, datos = sesion.posts[0]
        assert url == URL_ACTUALIDAD
        assert datos["__EVENTTARGET"] == _BOTON_SIGUIENTE
        assert datos["__VIEWSTATE"] == "VS-P1"
        assert datos["__EVENTVALIDATION"] == "EV"

    def test_ultima_pagina_sin_boton_siguiente(self, monkeypatch):
        rutas = {
            URL_ACTUALIDAD: _resp(_listado(
                [_li("A1", "21/12/2026", "Enfermería uno")], siguiente=False
            )),
            "Cod=A1": _resp(_ficha("texto")),
            **_vacio_empleo(),
        }
        sesion = _instalar(monkeypatch, FakeSesion(rutas))

        items = CODEMListadoSource().fetch(date(2026, 1, 1))

        assert len(items) == 1
        assert sesion.posts == []

    def test_tope_de_paginas(self, monkeypatch):
        monkeypatch.setattr("vigia.sources.codem.MAX_PAGINAS", 3)
        nueva = lambda: _resp(_listado([_li("A1", "21/12/2026", "Enfermería")]))
        rutas = {URL_ACTUALIDAD: nueva(), "Cod=A1": _resp(_ficha("t")), **_vacio_empleo()}
        sesion = _instalar(
            monkeypatch,
            FakeSesion(rutas, paginas={URL_ACTUALIDAD: [nueva() for _ in range(10)]}),
        )

        CODEMListadoSource().fetch(date(2026, 1, 1))

        assert len(sesion.posts) == 2  # páginas 2 y 3


class TestErrores:
    def test_ficha_caida_usa_el_resumen_y_lo_apunta(self, monkeypatch):
        rutas = {
            URL_ACTUALIDAD: _resp(_listado([
                _li("A1", "21/12/2026", "Convocatoria", resumen="Plaza de enfermería del trabajo"),
                _li("A0", "01/12/2026", "Vieja"),
            ])),
            "Cod=A1": requests.Timeout("Read timed out"),
            **_vacio_empleo(),
        }
        _instalar(monkeypatch, FakeSesion(rutas))

        src = CODEMListadoSource()
        items = src.fetch(date(2026, 12, 18))

        assert len(items) == 1
        assert items[0].text == "Plaza de enfermería del trabajo"
        assert any("actualidad noticia" in e and "timed out" in e for e in src.last_errors)

    def test_una_seccion_caida_no_corta_la_otra(self, monkeypatch):
        rutas = {
            URL_ACTUALIDAD: requests.ConnectionError("conexión caída"),
            URL_EMPLEO: _resp(_listado(
                [_li("E1", "21/12/2026", "Bolsa de enfermería"), _li("E0", "01/01/2025", "x")],
                siguiente=False,
            )),
            "Cod=E1": _resp(_ficha("Bolsa de empleo de enfermería del trabajo")),
        }
        _instalar(monkeypatch, FakeSesion(rutas))

        src = CODEMListadoSource()
        items = src.fetch(date(2026, 12, 18))

        assert [i.extra["feed"] for i in items] == ["empleo"]
        assert any(e.startswith("actualidad:") for e in src.last_errors)

    def test_listado_sin_noticias_es_un_error(self, monkeypatch):
        rutas = {URL_ACTUALIDAD: _resp(_listado([])), **_vacio_empleo()}
        _instalar(monkeypatch, FakeSesion(rutas))

        src = CODEMListadoSource()
        assert src.fetch(date(2026, 12, 18)) == []
        assert any("llegó sin noticias" in e for e in src.last_errors)

    def test_fecha_ilegible_se_apunta_y_no_entra(self, monkeypatch):
        rutas = {
            URL_ACTUALIDAD: _resp(_listado([
                _li("A1", "ayer", "Enfermería sin fecha"),
                _li("A0", "01/12/2026", "Vieja"),
            ])),
            **_vacio_empleo(),
        }
        _instalar(monkeypatch, FakeSesion(rutas))

        src = CODEMListadoSource()
        assert src.fetch(date(2026, 12, 18)) == []
        assert any("fecha ilegible" in e for e in src.last_errors)
