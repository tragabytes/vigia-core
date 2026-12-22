"""
Enfermería sin especialidad (Laureano, 22/12/2026: «muchísimo sí»).

El extractor deja pasar las plazas de enfermería que no son de hospital ni de
residencia; si están en Madrid lo decide la IA con el prompt. Casos reales.
"""
from __future__ import annotations

from datetime import date

import pytest

from vigia.extractor import extract
from vigia.profile import get_active_profile
from vigia.sources.base import RawItem


def _sale(titulo, texto=""):
    return extract(RawItem(source="boe", url="https://www.boe.es/x", title=titulo,
                           date=date(2026, 12, 1), text=texto)) is not None


@pytest.mark.parametrize("titulo,texto", [
    # Congreso, BOE-A-2026-12330
    ("Resolución por la que se convoca la provisión de plazas de Enfermero/a con "
     "destino en el Gabinete Médico.", ""),
    # San Fernando de Henares, BOE-A-2026-24666
    ("Convocatoria para proveer una plaza.",
     "Una plaza de Enfermero/a, perteneciente a la escala de Administración Especial"),
    # Alcobendas, BOE-A-2026-25140
    ("Convocatoria para proveer varias plazas.",
     "Una plaza de Diplomado/a Universitario/a en Enfermería (DUE)"),
    ("Diplomado Universitario de Enfermería (DUE)", ""),  # Las Rozas
])
def test_plazas_sin_especialidad(titulo, texto):
    assert _sale(titulo, texto)


@pytest.mark.parametrize("titulo,texto", [
    ("Técnico/a en Cuidados Auxiliares de Enfermería", ""),
    ("Convocatoria para proveer una plaza.", "Una plaza de Auxiliar de Enfermería"),
    ("Enfermero/a para hospital de día", ""),
    ("Modificación del plan de estudios de Graduado o Graduada en Enfermería.", ""),
    ("Anuncio de la Facultad de Medicina y Enfermería sobre extravío de título", ""),
])
def test_lo_que_no(titulo, texto):
    assert not _sale(titulo, texto)


def test_el_prompt_lo_explica():
    prompt = get_active_profile().enricher_system_prompt
    assert "ENFERMERÍA GENERAL" in prompt and "Comunidad de Madrid" in prompt


def test_el_calendario_del_canal_se_vigila():
    assert "canal_isabel_ii_calendario" in get_active_profile().sources_enabled
