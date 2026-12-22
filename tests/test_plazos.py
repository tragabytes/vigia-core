"""
Los plazos en días los cuenta el código, no la IA.

Fallo que impide: el aviso del 12/12/2026 decía «Cierre: 25/12/2026» (Navidad)
para un plazo que acababa el 28/12, y los dos procesos de la AGE del 21/12
salieron con cierre el 22 y el 23/01/2027 cuando cierran el 21/01: quien se fíe
de una fecha tardía se queda fuera.
"""
from __future__ import annotations

from datetime import date

import pytest

from vigia.enricher import _apply_enrichment
from vigia.plazos import cierre_segun_texto, siguiente_habil, sumar_plazo
from vigia.storage import Item

BASES = ("Las personas interesadas dispondrán de un plazo de presentación de solicitudes "
         "de veinte días hábiles contados a partir del día siguiente al de la fecha de "
         "publicación de esta convocatoria en el «Boletín Oficial del Estado». ")
SUBSANAR = ("Las personas excluidas dispondrán de un plazo de diez días hábiles desde la "
            "publicación en el «Boletín Oficial del Estado» para subsanar su solicitud. ")


@pytest.mark.parametrize("publicado,dias,habiles,cierre", [
    (date(2026, 12, 21), 20, True, date(2027, 1, 21)),   # Navidad, Año Nuevo y Reyes
    (date(2026, 12, 11), 10, True, date(2026, 12, 28)),  # la ficha de la CM decía 28/12
    (date(2026, 10, 14), 10, True, date(2026, 10, 28)),
    (date(2026, 3, 27), 5, True, date(2026, 4, 6)),      # Viernes Santo, 3/4
    (date(2026, 7, 11), 21, False, date(2026, 8, 3)),    # acaba en sábado → lunes
])
def test_sumar_plazo(publicado, dias, habiles, cierre):
    assert sumar_plazo(publicado, dias, habiles) == cierre


def test_siguiente_habil():
    assert siguiente_habil(date(2026, 12, 25)) == date(2026, 12, 28)
    assert siguiente_habil(date(2026, 12, 28)) == date(2026, 12, 28)


def test_lee_el_plazo_de_solicitudes_y_no_el_de_subsanar():
    assert cierre_segun_texto(BASES + SUBSANAR, "boe", date(2026, 12, 21)) == date(2027, 1, 21)
    assert cierre_segun_texto(SUBSANAR, "boe", date(2026, 12, 21)) is None


@pytest.mark.parametrize("texto,fuente", [
    # Dos plazos distintos: no se adivina.
    (BASES + BASES.replace("veinte", "quince"), "boe"),
    # Cuenta desde otro boletín.
    (BASES, "bocm"),
    (BASES.replace("Oficial del Estado", "Oficial de la Provincia"), "boe"),
    (BASES, "comunidad_madrid"),
    ("", "boe"),
])
def test_si_no_esta_claro_no_dice_nada(texto, fuente):
    assert cierre_segun_texto(texto, fuente, date(2026, 12, 21)) is None


def _enriquecido(texto=BASES, fuente="boe", **data):
    i = Item(source=fuente, url="u", titulo="t", fecha=date(2026, 12, 21),
             categoria="x", extra={"raw_text": texto})
    _apply_enrichment(i, {"is_relevant": True, "fase": "convocatoria", **data})
    return i.deadline_inscripcion, i.deadline_estimated


def test_corrige_lo_que_conto_la_ia():
    assert _enriquecido(deadline_inscripcion="2027-01-23",
                        deadline_estimated=True) == ("2027-01-21", True)


def test_una_fecha_escrita_en_las_bases_no_se_toca():
    assert _enriquecido(deadline_inscripcion="2027-01-30",
                        deadline_estimated=False) == ("2027-01-30", False)


def test_si_la_ia_no_dio_plazo_lo_pone_solo_en_convocatorias():
    assert _enriquecido() == ("2027-01-21", True)
    assert _enriquecido(fase="calificacion") == (None, None)


def test_sin_un_plazo_claro_en_las_bases_no_se_retrasa_la_fecha():
    """La IA puso sábado 23/01 donde el cierre era el jueves 21/01: correrla al
    lunes 25 la habría alejado más de la real."""
    assert _enriquecido(texto="Bases.", deadline_inscripcion="2027-01-23",
                        deadline_estimated=True) == ("2027-01-23", True)


def test_el_resumen_no_contradice_la_fecha_corregida():
    i = Item(source="boe", url="u", titulo="t", fecha=date(2026, 12, 21),
             categoria="x", extra={"raw_text": BASES})
    _apply_enrichment(i, {
        "is_relevant": True, "deadline_inscripcion": "2027-01-23", "deadline_estimated": True,
        "next_action": "Inscribirse (hasta aprox. 23/01/2027).",
        "summary": "Cierra el 23 de enero de 2027."})
    assert i.next_action == "Inscribirse (hasta aprox. 21/01/2027)."
    assert i.summary == "Cierra el 21 de enero de 2027."


def test_un_dia_que_no_existe_no_deja_la_convocatoria_sin_resumir():
    """La excepción haría que se volviera a pagar la IA cada día."""
    assert _enriquecido(deadline_inscripcion="2027-02-30", deadline_estimated=True,
                        summary="Cierra pronto") == ("2027-01-21", True)
