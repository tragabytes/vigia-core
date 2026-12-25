"""
Formato de aviso claro (`Profile.mensaje_claro`), con datos del 12/12/2026: el
mismo hecho llegó tres veces, con nombres internos, un título de 500 caracteres
y un «cerrado hace 550 días» junto al plazo de verdad.
"""
from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from vigia import mensaje_claro, notifier
from vigia.profile import get_active_profile
from vigia.storage import Item

HOY = date(2026, 12, 12)
TITULO_BOCM = (
    "– Resolución de 30 de noviembre de 2026, de la Dirección General de Función "
    "Pública, mediante la que se publica relación complementaria de personas "
    "aspirantes aprobadas del proceso selectivo, a plazas de la categoría profesional "
    "de Diplomado en Enfermería Especialista, Especialidad Enfermería del Trabajo")


def _item(source, titulo, url, **kw):
    i = Item(source=source, url=url, titulo=titulo, fecha=HOY, categoria="oposicion")
    for k, v in kw.items():
        setattr(i, k, v)
    return i


FICHA = _item(
    "cm_ficha_enfermeria",
    "Comunidad de Madrid — Ficha Diplomado en Enfermería del Trabajo [snapshot 3b82bdbb79]",
    "https://www.comunidad.madrid/empleo/diplomado-enfermeria-trabajo",
    change_substantive=True, change_summary="Plazo del 14 al 28 de diciembre.",
    deadline_inscripcion="2025-06-10", plazas=9)
BOCM = _item("bocm", TITULO_BOCM, "https://www.bocm.es/bocm-20261211-11", plazas=1,
             process_type="oposicion", deadline_inscripcion="2026-12-28",
             deadline_estimated=True)
GETAFE = _item("boe", "Resolución de 5 de noviembre de 2026, del Ayuntamiento de Getafe "
               "(Madrid), referente a la convocatoria para proveer una plaza.",
               "https://www.boe.es/x?id=1&b=2", deadline_inscripcion="2026-12-15")


@pytest.fixture
def mensaje(monkeypatch):
    perfil = dataclasses.replace(get_active_profile(), mensaje_claro=True)
    monkeypatch.setattr(notifier, "get_active_profile", lambda: perfil)
    monkeypatch.setattr(mensaje_claro, "get_active_profile", lambda: perfil)
    return lambda *items: notifier._build_message(list(items), [], HOY)


def test_apagado_sale_el_formato_de_siempre(monkeypatch):
    perfil = dataclasses.replace(get_active_profile(), mensaje_claro=False)
    monkeypatch.setattr(notifier, "get_active_profile", lambda: perfil)
    assert "NUEVO en BOE" in notifier._build_message([GETAFE], [], HOY)


def test_el_mismo_proceso_sale_una_vez_con_todos_sus_enlaces(mensaje):
    m = mensaje(FICHA, BOCM)
    assert m.count("Diplomado en Enfermería del Trabajo (Comunidad de Madrid)") == 1
    assert FICHA.url in m and BOCM.url in m
    assert "Plazo del 14 al 28 de diciembre." in m
    assert "28/12/2026" in m and "1 plaza\n" in m


def test_sin_jerga_ni_plazos_pasados(mensaje):
    m = mensaje(FICHA)
    for sobra in ("snapshot", "CM_FICHA", "cerrado hace", "📌"):
        assert sobra not in m


def test_primero_lo_que_antes_cierra(mensaje):
    m = mensaje(FICHA, BOCM, GETAFE)
    assert m.index("Convocatoria para proveer una plaza") < m.index("Diplomado en")


@pytest.mark.parametrize("titulo,corto", [
    (GETAFE.titulo, "Convocatoria para proveer una plaza."),
    ("Teacher of Spanish", "Teacher of Spanish"),
    ("Bolsa única [snapshot ab12]", "Bolsa única"),
])
def test_titulo_corto(titulo, corto):
    assert mensaje_claro.titulo_corto(titulo) == corto


def test_titulo_oficial_largo_se_recorta_por_palabras():
    corto = mensaje_claro.titulo_corto(TITULO_BOCM)
    assert corto.startswith("Se publica relación complementaria")
    assert len(corto) <= mensaje_claro.MAX_TITULO + 1


def test_en_texto_plano_se_ven_los_enlaces(mensaje):
    plano = notifier._plain(mensaje(GETAFE))
    assert "BOE: https://www.boe.es/x?id=1&b=2" in plano and "<" not in plano


def test_muchos_enlaces_se_resumen(mensaje):
    grupo = [_item("boe", TITULO_BOCM, f"https://www.boe.es/{n}") for n in range(13)]
    m = mensaje(*grupo)
    assert m.count("<a href") == mensaje_claro.MAX_ENLACES and "y 8 más" in m


def test_el_primer_cambio_de_una_pagina_conocida_no_parece_nuevo(mensaje):
    """Docencia, 22/12/2026: dos cambios de una oferta de noviembre llegaron
    como «NUEVO … [snapshot 798aa39c13]»."""
    m = mensaje(_item("boe", "Plaza [snapshot 798aa39c13]", "https://www.boe.es/1",
                      extra={"detected_by": "detail_watcher"}))
    assert "🟡" in m and "ha cambiado" in m and "🟢" not in m


@pytest.mark.parametrize("tipo, texto", [("ele", "Inscripción"), ("oposicion", "Bases")])
def test_en_una_oferta_el_enlace_repetido_es_el_de_inscripcion(mensaje, tipo, texto):
    """Lo mismo que en el panel (`test_procesos.py`)."""
    web = "https://x.es/empleo"
    m = mensaje(_item("boe", "Profesor/a de español", "https://www.boe.es/1", process_type=tipo,
                      url_inscripcion=web, url_bases=web))
    assert f'<a href="{web}">{texto}</a>' in m and m.count(web) == 1
