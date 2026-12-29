"""
Lo que da la propia web o el BOE no se le pregunta a la IA (spec 011).

Fallos que impide:
- el 4/11/2026, de 17 concursos de traslados con casi el mismo texto, la IA dio por buenos
  12 de otras comunidades: el texto del BOE no dice cuál convoca;
- cuatro ofertas de TodoELE sin fecha de cierre, o con un día de más, teniendo la web un
  campo «Fecha límite».
"""
from __future__ import annotations

import dataclasses
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest

from vigia import enricher
from vigia.extractor import extract
from vigia.plazos import fecha_de_ficha
from vigia.profile import Descarte, get_active_profile
from vigia.sources.base import RawItem
from vigia.sources.boe import BOESource
from vigia.storage import Item, Storage

HOY = date.today()
CIERRE = HOY + timedelta(days=20)
PATRON = r"Fecha límite:?\s*(\d{1,2})/(\d{1,2})/(\d{4})"


@pytest.fixture(autouse=True)
def perfil(monkeypatch):
    p = dataclasses.replace(
        get_active_profile(),
        descartes=(Descarte("De otra comunidad.", r"\bconcursos? de traslados\b",
                            r"^comuni(?:dad|tat)\b(?!.*\bmadrid\b)", "concurso_traslados"),),
        fecha_en_ficha={"todoele": PATRON})
    monkeypatch.setattr(enricher, "get_active_profile", lambda: p)


def _item(source="todoele", titulo="Spanish Teacher", url="https://todoele.net/1", **extra):
    return Item(source=source, url=url, titulo=titulo, fecha=HOY, categoria="ele", extra=extra)


# --- descartes --------------------------------------------------------------

@pytest.mark.parametrize("departamento, pregunta", [
    ("Comunidad Autónoma de Galicia", False),
    ("COMUNITAT VALENCIANA", False),
    ("COMUNIDAD DE MADRID", True),
    ("MINISTERIO DE EDUCACIÓN, FORMACIÓN PROFESIONAL Y DEPORTES", True),
    ("", True),
])
def test_solo_se_pregunta_por_los_traslados_que_pueden_valer(monkeypatch, departamento, pregunta):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    item = _item("boe", "Resolución por la que se publica la convocatoria de concursos de "
                 "traslados de ámbito estatal", departamento=departamento, raw_text="x" * 600)
    with patch("anthropic.Anthropic"), patch.object(
            enricher, "_enrich_one", return_value={"is_relevant": True}) as ia:
        enricher.enrich([item])
    assert ia.called is pregunta
    assert item.is_relevant is pregunta and item.enriched_version is not None
    if not pregunta:
        assert item.relevance_reason == "De otra comunidad."
        assert item.process_type == "concurso_traslados"


def test_otra_cosa_de_esa_comunidad_se_pregunta():
    item = _item("boe", "Convocatoria de lectorados", departamento="Comunidad Autónoma de Galicia")
    assert enricher._descartado_por_regla(item) is False


def test_el_boe_dice_quien_lo_publica():
    """Viene en el sumario, y no en el texto del anuncio."""
    fuente = BOESource()
    with patch.object(BOESource, "_fetch_html_with_pdf_links",
                      return_value=("Plaza de Enfermería del Trabajo", [])):
        raw = fuente._build_raw_item("Convocatoria de Enfermería del Trabajo", "https://www.boe.es/x",
                                     HOY, "2B", "COMUNIDAD AUTÓNOMA DE GALICIA")
    assert extract(raw).extra["departamento"] == "COMUNIDAD AUTÓNOMA DE GALICIA"


# --- la fecha de la web -----------------------------------------------------

@pytest.mark.parametrize("texto, fecha", [
    ("Oferta ELE. Fecha límite: 14/01/2027.", date(2027, 1, 14)),
    ("Fecha límite\n4/1/2027\nObservaciones", date(2027, 1, 4)),
    ("Fecha límite: 30/02/2027", None),
    ("Closing Date: Until Filled", None),
    ("", None),
])
def test_se_lee_el_campo_de_la_web(texto, fecha):
    assert fecha_de_ficha(texto, PATRON) == fecha
    assert fecha_de_ficha(texto, None) is None


@pytest.mark.parametrize("de_la_ia", [None, (CIERRE + timedelta(days=1)).isoformat()])
def test_manda_la_fecha_de_la_web(de_la_ia):
    """Dallas College: la web decía el 14 y la IA puso el 15, que ya no valía."""
    item = _item(raw_text=f"Oferta. Fecha límite: {CIERRE:%d/%m/%Y}.")
    enricher._apply_enrichment(item, {
        "is_relevant": True, "deadline_inscripcion": de_la_ia, "deadline_estimated": True,
        "summary": f"Cierra el {de_la_ia}."})
    assert item.deadline_inscripcion == CIERRE.isoformat() and item.deadline_estimated is False
    if de_la_ia:
        assert item.summary == f"Cierra el {CIERRE.isoformat()}."


def test_sin_ese_campo_o_en_otra_fuente_queda_lo_de_la_ia():
    for item in (_item(raw_text="Sin campo"),
                 _item("tes", raw_text=f"Fecha límite: {CIERRE:%d/%m/%Y}")):
        enricher._apply_enrichment(item, {"deadline_inscripcion": "2027-03-01"})
        assert item.deadline_inscripcion == "2027-03-01"


# --- lo ya guardado ---------------------------------------------------------

def test_se_corrige_lo_guardado_solo_en_su_ultima_version(tmp_path):
    s = Storage(tmp_path / "seen.db")
    vieja, nueva = _item(titulo="Oferta"), _item(titulo="Oferta [snapshot 0a1b2c3d4e]")
    cerrada = _item(url="https://todoele.net/2")
    for item in (vieja, nueva, cerrada):
        s.save(item)
        enricher._apply_enrichment(item, {"is_relevant": True, "deadline_inscripcion": "2027-03-01"})
        s.update_enrichment(item)
    s.upsert_detail_snapshot(nueva.url, "h", f"Fecha límite\n{CIERRE:%d/%m/%Y}", "2026-12-29")
    s.upsert_detail_snapshot(cerrada.url, "h", "Fecha límite\n01/12/2020", "2026-12-29")
    s.mark_reminder_sent(nueva.id_hash, 7, "2026-12-29")

    assert enricher.plazos_de_ficha(s) == 1
    assert enricher.plazos_de_ficha(s) == 0
    plazos = {i.id_hash: i.deadline_inscripcion for i in s.iter_full_items()}
    assert plazos == {vieja.id_hash: "2027-03-01", nueva.id_hash: CIERRE.isoformat(),
                      cerrada.id_hash: "2027-03-01"}
    assert s.get_sent_reminder_thresholds(nueva.id_hash) == set()
