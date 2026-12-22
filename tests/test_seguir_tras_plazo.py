"""
Seguir un proceso después de cerrar el plazo (`Profile.seguir_tras_plazo_dias`).

Caso real: los traslados de Enfermería del Trabajo del SERMAS (6 plazas) sacaron
listas el 26/05 y el 24/06 y adjudicación provisional el 28/10/2026, y no se
avisó de ninguna: al cerrar el plazo se dejaba de mirar la página.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from vigia.storage import Item, Storage

HOY = date(2026, 12, 22)


def _vivos(tmp_path, relevante=True, cerrado_hace=60, **kw):
    s = Storage(tmp_path / "seen.db")
    i = Item(source="comunidad_madrid", url="https://sede.comunidad.madrid/x", titulo="t",
             fecha=HOY, categoria="traslado")
    s.save(i)
    i.is_relevant, i.enriched_version = relevante, 6
    i.deadline_inscripcion = (HOY - timedelta(days=cerrado_hace)).isoformat()
    s.update_enrichment(i)
    return s.iter_live_items_for_detail_watch(excluded_sources=(), today=HOY, **kw)


def test_por_defecto_se_deja_al_cerrar_el_plazo(tmp_path):
    assert _vivos(tmp_path) == []


@pytest.mark.parametrize("relevante,cerrado_hace,n", [
    (True, 60, 1), (True, 200, 0), (False, 60, 0),
])
def test_con_margen_se_siguen_los_relevantes(tmp_path, relevante, cerrado_hace, n):
    vivos = _vivos(tmp_path, relevante, cerrado_hace, days_after_deadline=180)
    assert len(vivos) == n
