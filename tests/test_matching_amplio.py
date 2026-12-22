"""
Qué cambia con `Profile.matching_amplio` y qué no.

Caso real: BOE-A-2026-25212 (Defensa, 1/12/2026), una plaza de Enfermería del
Trabajo en el Hospital Gómez Ulla de Madrid. Casa con dos patrones fuertes, pero
el mismo anuncio trae plazas de matrona y de otras especialidades, y el falso
positivo la descartaba sin dejar rastro.
"""
from __future__ import annotations

import dataclasses
import logging
from datetime import date

import pytest

from vigia import extractor
from vigia.profile import get_active_profile
from vigia.sources.base import RawItem

DEFENSA = "Se convocan plazas de Matrona, Enfermería Pediátrica y Enfermería del Trabajo."


def _raw(titulo, texto=""):
    return RawItem(source="boe", url="https://www.boe.es/x", title=titulo,
                   date=date(2026, 12, 1), text=texto)


@pytest.fixture
def amplio(monkeypatch):
    perfil = dataclasses.replace(get_active_profile(), matching_amplio=True)
    monkeypatch.setattr(extractor, "get_active_profile", lambda: perfil)


@pytest.fixture
def estricto(monkeypatch):
    perfil = dataclasses.replace(get_active_profile(), matching_amplio=False)
    monkeypatch.setattr(extractor, "get_active_profile", lambda: perfil)


def test_encendido_en_enfermeria():
    """Laureano, 22/12/2026."""
    assert get_active_profile().matching_amplio is True


def test_apagado_descarta_pero_se_ve_en_el_log(estricto, caplog):
    with caplog.at_level(logging.INFO):
        assert extractor.extract(_raw("Proceso selectivo", DEFENSA)) is None
    assert "pese a una coincidencia fuerte" in caplog.text


def test_un_falso_positivo_del_cuerpo_no_tumba_una_coincidencia_fuerte(amplio):
    assert extractor.extract(_raw("Proceso selectivo", DEFENSA)) is not None


def test_si_el_titulo_es_de_otra_especialidad_se_sigue_descartando(amplio):
    assert extractor.extract(_raw("Bolsa de Matrona", DEFENSA)) is None
    # Sin coincidencia fuerte, el cuerpo sigue contando.
    assert extractor.extract(_raw(
        "Proceso selectivo", "Matrona. Salud laboral para enfermeras.")) is None


def test_la_debil_se_busca_en_todas_las_apariciones(amplio):
    texto = "Salud laboral. " + "x " * 200 + "Enfermero/a en salud laboral."
    assert extractor.extract(_raw("Proceso selectivo", texto)) is not None


def test_sin_criterio_amplio_la_debil_solo_mira_la_primera(estricto):
    texto = "Salud laboral. " + "x " * 200 + "Enfermero/a en salud laboral."
    assert extractor.extract(_raw("Proceso selectivo", texto)) is None


@pytest.mark.parametrize("titulo", [
    "Enfermeros/as del Trabajo", "Enfermeras/os del trabajo", "Enfermeros del Trabajo",
    "Enfermeros/as de empresa", "Enfermero/a especialista del trabajo",
    "Enfermeras especialistas en Enfermería del Trabajo",
])
def test_plurales(titulo):
    assert extractor.extract(_raw(titulo)) is not None


@pytest.mark.parametrize("titulo", [
    "Enfermeros/as de quirófano. Contrato de trabajo", "Enfermeras/os para residencia",
    "Enfermero/a especialista en Pediatría, jornada de trabajo completa",
])
def test_plurales_que_no_son_del_perfil(titulo):
    assert extractor.extract(_raw(titulo)) is None
