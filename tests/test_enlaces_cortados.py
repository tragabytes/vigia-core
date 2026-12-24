"""El enlace de un aviso es el entero, no el que la web escribe recortado.

Fallo que impide: TodoELE escribe recortada toda dirección de más de 40 letras, el BOCM a
partir de 72, y la entera solo está en el enlace. La IA lee el texto. De los 51 avisos de
TodoELE abiertos el 24/12/2026 con una así, ninguno tenía el enlace bueno: 7 lo llevaban
recortado, 3 con el final puesto a ojo, y los otros 41 no llevaban ninguno que sirviera.
"""
from __future__ import annotations

from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from vigia import bases, enlaces, enricher, main as main_module, maintenance, notifier, storage
from vigia.sources._html import extract_clean_text
from vigia.storage import ENRICHMENT_VERSION, Item, Storage

HOY = date(2026, 12, 24)
OFERTA = "https://todoele.net/ofertas-trabajo/spanish-teacher-august-2027"
ENTERA = "https://careers.nordanglia.com/job/Bratislava-Spanish-Teacher-August-2027/1467573333"
RECORTADA = "https://careers.nordanglia.com/job/Brati…"
A_OJO = "https://careers.nordanglia.com/job/Bratislava"  # así la guardó la IA el 23/12/2026
# Un trozo de esa página, tal como la escribe TodoELE.
PAGINA = f"""<html><body><article>
  <div class="field field--name-field-trabajo-enlace field--type-link field--label-above">
    <label class="field__label">Enlace</label>
          <div class="field__items">
              <div class="field__item"><a href="{ENTERA}" target="_blank">{RECORTADA}</a></div>
              </div>
      </div>
  <div class="field field--name-field-trabajo-solicitar field--type-text-long field--label-above">
    <label class="field__label">Cómo solicitar</label>
              <div class="field__item"><p><a href="{ENTERA}">Apply online</a>.</p></div>
  </div></article></body></html>"""
VIGILADA = extract_clean_text(PAGINA, separator="\n", collapse_lines=True)
# Y otro del BOCM, el de acceso a catedráticos: la IA le quitó los puntos y daba un 404.
BOCM, OTRO = "https://www.bocm.es/bocm-20261120-3", "https://www.bocm.es/bocm-20261127-9"
SEDE = "https://sede.comunidad.madrid/oferta-empleo/acceso-catedraticos-sec-eoi-"
PAGINA_BOCM = (f'<html><body><p>a partir del día 23 de noviembre de 2026 en '
               f'<a href="{SEDE}eap-2026">{SEDE}...</a> .</p></body></html>')


@pytest.fixture
def web(monkeypatch):
    """La web de mentira. `paginas`: lo que contesta cada dirección; `pedidas`: cuáles."""
    paginas, pedidas = {OFERTA: PAGINA, BOCM: PAGINA_BOCM}, []

    def get(url, **_):
        pedidas.append(url)
        contesta = paginas.get(url)
        if isinstance(contesta, Exception):
            raise contesta
        r = MagicMock(status_code=200 if contesta else 404, url=url,
                      headers={"content-type": "text/html; charset=utf-8"})
        r.iter_content = lambda chunk_size: [(contesta or "").encode("utf-8")]
        return r

    def abrir(url):
        r = get(url)
        if r.status_code == 404:
            raise bases.Rechazo("ya no está")
        return b"".join(r.iter_content(1))

    monkeypatch.setattr(bases, "abrir", abrir)
    monkeypatch.setattr(enricher.requests, "get", get)
    monkeypatch.setattr(enricher, "ALLOWED_FETCH_HOSTS", {"todoele.net"})
    monkeypatch.setattr(maintenance.time, "sleep", lambda s: None)
    return SimpleNamespace(paginas=paginas, pedidas=pedidas)


def _item(titulo="Spanish Teacher August 2027", visto=datetime(2026, 12, 23, 8, 5), url=OFERTA,
          **lo_demas):
    return Item(source="bocm" if "bocm.es" in url else "todoele", url=url, titulo=titulo,
                fecha=visto.date(), categoria="otro", first_seen_at=visto, **lo_demas)


# ---------------------------------------------------------------------------
# Lo que lee la IA
# ---------------------------------------------------------------------------

def test_la_ia_lee_la_direccion_entera(web):
    for leido in (enricher._fetch_body_full(OFERTA), enricher._run_fetch_url(OFERTA)):
        assert leido == f"Enlace\n{ENTERA}\nCómo solicitar\nApply online\n."


def test_las_paginas_vigiladas_se_comparan_como_siempre():
    """Con otro texto, cada página ya vigilada parecería cambiada: un aviso falso."""
    assert RECORTADA in VIGILADA and ENTERA not in VIGILADA


def test_tambien_la_lee_entera_cuando_una_pagina_cambia(web):
    """El texto de un cambio llega del vigilante, recortado, y como es largo no se
    volvía a abrir la página. Así salió «…/job/Bratislava»."""
    largo = VIGILADA + "\n" + "Requisitos. " * 60
    item = _item(extra={"raw_text": largo})
    enricher._precargar(item)
    assert item.extra["raw_text"] == largo.replace(RECORTADA, ENTERA)


def test_si_la_pagina_no_contesta_lee_lo_que_habia(web):
    largo = VIGILADA + "\n" + "Requisitos. " * 60
    web.paginas[OFERTA] = enricher.requests.ConnectionError("no contesta")
    item = _item(extra={"raw_text": largo})
    enricher._precargar(item)
    assert item.extra["raw_text"] == largo


# ---------------------------------------------------------------------------
# Lo que se guarda
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("dicha", [RECORTADA, RECORTADA.replace("…", "..."), A_OJO])
def test_una_recortada_se_guarda_entera_o_no_se_guarda(dicha):
    for leido, guardada in ((VIGILADA, None), (f"{VIGILADA}\n{ENTERA}", ENTERA)):
        item = _item(extra={"raw_text": leido})
        enricher._apply_enrichment(
            item, {"is_relevant": True, "url_inscripcion": dicha, "url_bases": dicha})
        assert (item.url_inscripcion, item.url_bases) == (guardada, guardada)


def test_la_que_la_ia_abrio_despues_tambien_cuenta():
    item = _item(extra={"raw_text": VIGILADA, "paginas": [(OFERTA, f"Enlace\n{ENTERA}")]})
    enricher._apply_enrichment(item, {"is_relevant": True, "url_inscripcion": A_OJO})
    assert item.url_inscripcion == ENTERA


@pytest.mark.parametrize("url", [
    ENTERA, OFERTA, "https://apply.interfolio.com/197449",
    "https://sede.madrid.es/tramite?a=1...2"])
@pytest.mark.parametrize("leido", ["", VIGILADA, f"{VIGILADA}\n{ENTERA}."])
def test_las_demas_se_guardan_como_las_da_la_ia(url, leido):
    if url == ENTERA and leido == VIGILADA:
        pytest.skip("sin haberla visto entera, es una puesta a ojo")
    assert enlaces.entera(url, leido) == url


def test_unos_puntos_suspensivos_no_son_una_direccion():
    assert enlaces.entera("https://…", f"Enlace\n{ENTERA}") is None
    assert enlaces.entera(None, ENTERA) is None


# ---------------------------------------------------------------------------
# Los avisos que ya estaban guardados
# ---------------------------------------------------------------------------

def _guardar(st, titulo, inscripcion=None, bases=None, cierre=None, relevante=True,
             leido="2026-12-23T08:10:00+00:00", visto=datetime(2026, 12, 23, 8, 5), url=OFERTA):
    item = _item(titulo, visto, url)
    st.save(item)
    item.is_relevant, item.enriched_at, item.enriched_version = (
        relevante, leido, ENRICHMENT_VERSION)
    item.process_type, item.fase = "ele", "convocatoria"
    item.url_inscripcion, item.url_bases, item.deadline_inscripcion = inscripcion, bases, cierre
    st.update_enrichment(item)
    if url == OFERTA:  # el BOCM no se vigila
        st.upsert_detail_snapshot(OFERTA, "huella", VIGILADA, "2026-12-24T08:05:00")


def _enlaces(st):
    return {i.titulo: (i.url_inscripcion, i.url_bases) for i in st.iter_full_items()}


def test_los_guardados_se_quedan_con_el_entero(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "recortada", RECORTADA)
    _guardar(st, "a ojo", A_OJO)
    _guardar(st, "ninguna")
    _guardar(st, "la del propio anuncio", OFERTA)
    _guardar(st, "en los dos sitios", RECORTADA, RECORTADA)
    _guardar(st, "otra", "https://apply.interfolio.com/197449", "https://school.edu/plan.pdf")

    assert maintenance.completar_enlaces(st, HOY) == 5
    assert _enlaces(st) == {
        "recortada": (ENTERA, None), "a ojo": (ENTERA, None), "ninguna": (ENTERA, None),
        "la del propio anuncio": (ENTERA, None),
        "en los dos sitios": (ENTERA, None),  # el mismo enlace dos veces sobra
        "otra": ("https://apply.interfolio.com/197449", "https://school.edu/plan.pdf")}
    assert web.pedidas == [OFERTA]  # la misma página, una sola vez
    assert maintenance.completar_enlaces(st, HOY) == 0


def test_los_del_bocm_tambien(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "acceso a catedráticos", SEDE, SEDE, url=BOCM)
    _guardar(st, "sin enlace", url=BOCM)  # no se le pone uno por las buenas
    _guardar(st, "el del propio anuncio", bases=OTRO, url=OTRO)  # ni se abre
    assert maintenance.completar_enlaces(st, HOY) == 1
    assert web.pedidas == [BOCM]
    assert _enlaces(st) == {
        "acceso a catedráticos": (f"{SEDE}eap-2026", f"{SEDE}eap-2026"),
        "sin enlace": (None, None), "el del propio anuncio": (None, OTRO)}


def test_una_recien_llegada_que_aun_no_se_vigila(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "recortada", RECORTADA)
    st._conn.execute("DELETE FROM detail_snapshots")
    maintenance.completar_enlaces(st, HOY)
    assert _enlaces(st) == {"recortada": (ENTERA, None)}


def test_solo_cambian_los_enlaces(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "recortada", RECORTADA, cierre="2027-01-15")

    def filas():
        return [{k: v for k, v in vars(i).items() if k != "url_inscripcion"}
                for i in st.iter_full_items()]

    antes = filas()
    maintenance.completar_enlaces(st, HOY)
    assert filas() == antes


def test_de_lo_que_no_esta_abierto_solo_se_quita_el_roto(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    noviembre = datetime(2026, 11, 2, 8, 5)
    _guardar(st, "cerrada", RECORTADA, cierre="2026-12-01", visto=noviembre)
    _guardar(st, "cerrada y sin enlace", cierre="2026-12-01", visto=noviembre)
    _guardar(st, "descartada", RECORTADA, relevante=False)
    assert maintenance.completar_enlaces(st, HOY) == 2
    assert set(_enlaces(st).values()) == {(None, None)}
    assert web.pedidas == []


def test_si_la_web_no_contesta_queda_para_la_proxima(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "recortada", RECORTADA)
    web.paginas[OFERTA] = enricher.requests.ConnectionError("no contesta")
    assert maintenance.completar_enlaces(st, HOY) == 0
    assert _enlaces(st) == {"recortada": (RECORTADA, None)}
    web.paginas[OFERTA] = PAGINA
    assert maintenance.completar_enlaces(st, HOY) == 1


def test_si_una_web_no_contesta_no_se_insiste_con_sus_otras_paginas(web, tmp_path):
    """Al BOCM no se llega algunos días desde GitHub: cada intento son 90 segundos."""
    st = Storage(db_path=tmp_path / "seen.db")
    for n, url in enumerate((BOCM, OTRO)):
        _guardar(st, f"catedráticos {n}", SEDE, url=url)
        web.paginas[url] = enricher.requests.ConnectTimeout("no contesta")
    _guardar(st, "recortada", RECORTADA)
    assert maintenance.completar_enlaces(st, HOY) == 1  # TodoELE sí contesta
    assert web.pedidas == [BOCM, OFERTA]
    assert _enlaces(st)["catedráticos 1"] == (SEDE, None)


def test_si_el_anuncio_ya_no_esta_no_se_ensena_un_enlace_roto(web, tmp_path):
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "recortada", RECORTADA)
    web.paginas.clear()
    assert maintenance.completar_enlaces(st, HOY) == 1
    assert _enlaces(st) == {"recortada": (None, None)}


def test_lo_que_la_ia_ya_leyo_entero_no_se_toca(web, tmp_path):
    """Si con la dirección entera delante no dio ninguna, sus motivos tendría."""
    st = Storage(db_path=tmp_path / "seen.db")
    _guardar(st, "ninguna", leido="2026-12-28T08:10:00+00:00")
    assert maintenance.completar_enlaces(st, HOY) == 0
    assert web.pedidas == []


def test_se_arreglan_al_rehacer_el_panel_y_sin_avisar(web, monkeypatch, tmp_path):
    base, post = tmp_path / "seen.db", MagicMock()
    monkeypatch.setattr(storage, "DB_PATH", base)
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    monkeypatch.setattr(notifier.requests, "post", post)
    monkeypatch.setattr("sys.argv", ["main.py", "--panel"])
    st = Storage()
    _guardar(st, "Spanish Teacher August 2027", RECORTADA)
    st.close()
    main_module.main()
    assert _enlaces(Storage()) == {"Spanish Teacher August 2027": (ENTERA, None)}
    assert not post.called
