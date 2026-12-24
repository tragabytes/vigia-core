"""Las bases por apartados, y qué está de verdad escrito en ellas (spec 006, fase 2).

Lo que impiden:
- decir algo que las bases no dicen, porque la IA se lo ha inventado o lo ha dicho a su
  manera (R33);
- dar por requisito lo que solo da puntos: en Donostia el C1 de euskera se exige y el de
  inglés no (R34);
- tomar por bases un anuncio que las resume (Getafe).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from vigia import clausulas
from vigia.clausulas import apartados, cita, cuadra, objeto, para_leer, son_bases
from vigia.sources._pdf import leer_documento

DATOS = Path(__file__).parent / "datos"


def _partes(nombre):
    return apartados((DATOS / nombre).read_text(encoding="utf-8"))


def _requisitos(partes):
    return " ".join("\n".join(a.texto for a in partes if a.tipo == "requisitos").split())


@pytest.mark.parametrize("nombre, cuantos, pide, no_pide", [
    ("bases_san_fernando.txt", 13, "permiso de conducir de la clase B", "ochenta (80) preguntas"),
    ("bases_donostia.txt", 9, "perfil lingüístico C1C1", "inglés"),
    ("bases_egoa.txt", 15, "Enfermería", "75 preguntas"),
])
def test_cada_cosa_en_su_apartado(nombre, cuantos, pide, no_pide):
    partes = _partes(nombre)
    assert son_bases(partes) and len(partes) == cuantos
    assert pide in _requisitos(partes) and no_pide not in _requisitos(partes)


def test_ni_el_tribunal_ni_el_temario_ni_la_proteccion_de_datos():
    for nombre in ("bases_san_fernando.txt", "bases_donostia.txt", "bases_egoa.txt"):
        titulos = " · ".join(a.titulo for a in _partes(nombre) if a.tipo == "no").lower()
        assert "tribunal" in titulos or "selección" in titulos, nombre
        assert "requisit" not in titulos and "solicitud" not in titulos, nombre


@pytest.mark.parametrize("nombre", [
    "bocm_getafe.txt", "bocm_san_fernando.txt", "boe_getafe.txt", "boe_visitantes.txt"])
def test_un_anuncio_que_las_resume_no_son_las_bases(nombre):
    assert not son_bases(_partes(nombre))


def test_un_indice_o_una_lista_de_dentro_no_son_apartados():
    texto = ("1. Objeto\n2. Requisitos\n3. Solicitudes\n"  # el índice
             "1. Objeto\nUna plaza.\n2. Requisitos\nHacen falta:\n1. Tener el título.\n"
             "2. Tener 16 años.\n3. Solicitudes\nPor internet.\n4. Tribunal\nCinco personas.")
    partes = apartados(texto)
    assert [(a.titulo, a.tipo) for a in partes] == [
        ("Objeto", "sirve"), ("Requisitos", "requisitos"), ("Solicitudes", "sirve"),
        ("Tribunal", "no")]
    assert partes[1].texto.endswith("2. Tener 16 años.")
    assert objeto(partes) == "1. Objeto\nUna plaza."
    assert apartados("Se convoca una plaza.\n1. Una cosa.\n2. Otra.") == []


def test_si_no_cabe_todo_va_antes_lo_que_decide(monkeypatch):
    partes = apartados("1. Objeto\n" + "a" * 60 + "\n2. Requisitos\n" + "b" * 60
                       + "\n3. Solicitudes\n" + "c" * 60 + "\n4. Publicidad\n" + "d" * 60)
    monkeypatch.setattr(clausulas, "TOPE_LETRAS", 170)
    leido = para_leer(partes)
    assert leido.index("b" * 60) < leido.index("c" * 60) < leido.index("4. Publicidad")
    assert "a" * 60 not in leido and "d" * 60 not in leido


@pytest.mark.parametrize("titulo, texto, hay", [
    ("Sistema selectivo", "Será el de concurso-oposición en turno libre.", True),
    ("Requisitos", "Para el sistema general de acceso libre, tener 16 años.", True),
    ("Sistema selectivo", "Se cubrirá por el sistema de libre designación.", False),
    ("Solicitudes", "Reglamento relativo a la libre circulación de datos.", False),
    # El cupo de discapacidad: los catedráticos de Madrid del 18/6/2026.
    ("Listas de admitidos", "Quien no cumpla pasará al turno libre.", False),
    ("Tribunal", "Será el mismo del turno libre.", False),
])
def test_turno_libre_es_que_puede_cualquiera(titulo, texto, hay):
    partes = apartados(f"1. Objeto\nUna plaza.\n2. {titulo}\n{texto}\n3. Publicidad\nEn la web.")
    assert [a.titulo for a in partes] == ["Objeto", titulo, "Publicidad"]
    assert clausulas.hay_turno_libre(partes) is hay


FRASE = "f) Estar en posesión del permiso de conducir de la clase B."


def test_una_frase_vale_si_esta_tal_cual():
    texto = "Requisitos:\nf)  Estar en posesión del permiso\nde conducir de la clase B.\ng) «Otra»."
    assert cita(FRASE, texto) == FRASE
    assert cita("estar en posesión del permiso de conducir de la clase b", texto) == FRASE[3:]
    assert cita("Estar en posesión del permiso de conducir de la clase C.", texto) is None
    assert cita("Estar en posesión del permiso […] clase B.", texto) is None
    for nada in (None, 3, "", "clase B", [FRASE], "x" * 800):
        assert cita(nada, texto) is None


@pytest.mark.parametrize("dato, frase, vale", [
    ("carné de conducir B", FRASE, True),
    ("carné de conducir C", FRASE, False),
    ("carné de conducir B desde hace dos años", FRASE, False),
    ("euskera C1", "Acreditación del perfil lingüístico C1C1 de euskera", True),
    ("euskera C2", "Acreditación del perfil lingüístico C1C1 de euskera", False),
    ("inglés C1", "Acreditación del perfil lingüístico C1C1 de euskera", False),
    ("20 días hábiles", "en el plazo de veinte (20) días hábiles", True),
    ("test de 80 preguntas en 90 minutos",
     "cuestionario de ochenta preguntas tipo test, en noventa minutos", True),
    ("test de 80 preguntas en 60 minutos",
     "cuestionario de ochenta preguntas tipo test, en noventa minutos", False),
    ("2 años de experiencia", "acreditar 2.5 años de experiencia", False),
    ("por internet, en sede.ayto.es", "de forma telemática en https://sede.ayto.es/", True),
    ("en el registro del ayuntamiento", "de forma telemática en https://sede.ayto.es/", False),
    ("por internet, en otra.es", "de forma telemática en https://sede.ayto.es/", False),
    ("por internet, en https://sede.ayto.es/mala", "de forma telemática en https://sede.ayto.es/",
     False),
    ("dos años de experiencia", "acreditar tres años de experiencia", False),
    ("cinco años de experiencia", "acreditar 5 años de experiencia", True),
    ("un año de experiencia", "acreditar dos años de experiencia", False),
    ("1 año de experiencia", "acreditar un año de experiencia", True),
    ("test con 4 opciones", "cuestionario con cuatro respuestas alternativas, tipo test", True),
    ("en el BOE", "se publicará en el «Boletín Oficial del Estado»", True),
    ("en el BOE", "se publicará en la página web", False),
    ("inglés B2", "se pide saber ingles", False),
    ("examen según el temario", "el examen será del temario", True),
])
def test_el_dato_no_dice_nada_que_no_diga_su_frase(dato, frase, vale):
    assert cuadra(dato, [frase]) is vale


def test_un_pdf_sin_sellos_ni_cabeceras_repetidas(monkeypatch):
    """El de San Fernando lleva un sello girado en el margen y el nombre del ayuntamiento
    en cada página: caían en mitad de las frases. El de los profesores visitantes trae
    las letras como números."""
    class Pagina:
        def __init__(self, texto):
            self.texto = texto

        def filter(self, vale):
            assert vale({"object_type": "char", "upright": True})
            assert not vale({"object_type": "char", "upright": False})
            return self

        def extract_text(self, **kw):
            return self.texto

    class Pdf:
        pages = [Pagina(f"Ayuntamiento\n{t}") for t in (
            "Se pide el permiso de condu-\ncir de la clase B.", "En https://a.es/bases-\nenfermeria",
            "(cid:84)(cid:225)", "Fin")]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    import pdfplumber
    monkeypatch.setattr(pdfplumber, "open", lambda f: Pdf())
    assert leer_documento(b"%PDF-") == (
        "Se pide el permiso de conducir de la clase B.\nEn https://a.es/bases-enfermeria\nTá\nFin")
