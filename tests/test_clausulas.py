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
from vigia.clausulas import (
    apartados, cita, cuadra, deja_fuera, objeto, para_leer, son_bases,
)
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
    ("de forma telemática", "exclusivamente por medios electrónicos", True),
    ("de forma electrónica", "se presentarán telemáticamente", True),
    ("de forma telemática", "en el registro general", False),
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
    ("menos de 45 años", "ser menor de 45 años a 1 de enero de 2027", True),
])
def test_el_dato_no_dice_nada_que_no_diga_su_frase(dato, frase, vale):
    assert cuadra(dato, [frase]) is vale


EOI = "Escuelas Oficiales de Idiomas"
C1C1 = ("Acreditación del perfil lingüístico C1C1 de euskera, bien a través de las pruebas, bien "
        "mediante la documentación acreditativa o convalidada conforme a la normativa")


@pytest.mark.parametrize("dato, frase, falta", [
    # Los tres que dijo la IA el 24/12/2026: cada uno echaba a quien sí puede.
    (f"Cuerpo de Profesores de {EOI}",
     f"Pertenecer al Cuerpo de Catedráticos de {EOI} o al Cuerpo de Profesores de {EOI}", True),
    ("estudiante universitario de segundo curso", "Haber obtenido una titulación universitaria "
     "o ser estudiante universitario, como mínimo de segundo curso, al cierre.", True),
    ("nivel B1 o superior de competencia digital", "Acreditar un nivel B1 o superior de competencia "
     "digital o, en su defecto, declarar un nivel medio de competencia digital.", True),
    ("inglés B2", "Acreditar un nivel B2 de inglés, o bien de francés", True),
    ("máster", "Tener un máster oficial en prevención o ser especialista", True),
    ("carné de conducir B", "Permiso de conducir de la clase B, C u otra", True),
    ("chino o inglés B2", "Acreditar un nivel B2 de chino o inglés.", False),
    ("destino definitivo o provisional", "Tener destino definitivo o provisional en Ceuta", False),
    # No es otra opción.
    ("euskera C1", C1C1, False),
    ("carné de conducir B", "o) Permiso de conducir de la clase B o superior", False),
    ("especialista en Enfermería del Trabajo",
     "Título de especialista en Enfermería del Trabajo, o equivalente", False),
    ("máster", "Estar en posesión de un máster o en condiciones de obtenerlo", False),
    ("tres años como funcionario", "Tres años como funcionario o funcionaria de carrera", False),
    ("del Cuerpo de Maestros", "Ser del Cuerpo de Maestros, en la especialidad o "
     "especialidades de participación, y/o de su escala", False),
    ("dos años de experiencia a jornada completa", "Dos años de experiencia a jornada completa en "
     "enseñanza reglada o en enseñanzas equivalentes", False),
    ("inglés B2", "Acreditar inglés B2 para las plazas de Alberta o de Ontario", False),
    # Esto libra de otro requisito.
    ("dos años de experiencia docente", "Quedarán exentos de tener ese máster quienes acrediten "
     "dos años de experiencia docente.", True),
])
def test_un_dato_no_se_come_la_otra_opcion(dato, frase, falta):
    assert deja_fuera(dato, [frase]) is falta


@pytest.mark.parametrize("sigue, entera", [
    (" o, en su defecto, francés B2. Se valorará el alemán.", " o, en su defecto, francés B2."),
    ("; o bien francés B2; y carné B.", "; o bien francés B2"),
    (", según el art. 5 de la Ley. Otra cosa.", ", según el art. 5 de la Ley."),
    (". Otra cosa.", "."), (" c) Carné de conducir B.", ""), (" • Carné de conducir B.", ""),
    (". 3ª Solicitudes.", "."), (". 2.2.2. Para Canadá.", "."), (" 3. Solicitudes.", ""),
    (". 3 c) Carné de conducir B.", "."),  # el 3 es el número de la página
    (" y" + " nada" * 90 + ".", ""), ("", "")])
def test_la_frase_de_un_requisito_llega_hasta_su_final(sigue, entera):
    """La IA cortó una justo antes de «o, en su defecto, …»."""
    frase = "b) Acreditar un nivel B2 de inglés"
    assert cita(frase, f"a) Ser español. {frase}{sigue}", entera=True) == frase + entera
    assert cita(frase, f"a) Ser español. {frase}{sigue}") == frase + "." * sigue.startswith(".")


@pytest.mark.parametrize("frase, sale", [
    ("ese informe declarará a las personas «aptas» o «no aptas».",
     "Ese informe declarará a las personas «aptas» o «no aptas»."),
    ('"no aptas"', None), ("Se publicará en el «Boletín Oficial»", "Se publicará en el «Boletín Oficial»"),
    ("Boletín Oficial» y en", "Boletín Oficial» y en")])
def test_una_cita_no_pierde_la_comilla_con_la_que_acaba(frase, sale):
    """La Escala de Gestión (21/12/2026) la dejaba en «… o «no aptas»."""
    texto = ("Ese informe declarará a las personas «aptas» o «no aptas». Se publicará en el "
             "«Boletín Oficial» y en la web.")
    assert cita(frase, texto) == sale


@pytest.mark.parametrize("marcas", [("i.", "ii.", "vi."), ("1º", "2º", "3º"), ("-", "-", "-")])
@pytest.mark.parametrize("frase, vale", [
    ("estar en posesión del Máster de Español como Lengua Extranjera", False),
    ("Para las plazas de inglés se exigirá el nivel C1", True),
    ("Tener dos años de experiencia docente", True),
    ("Estar en posesión del máster de profesorado", True)])
def test_lo_que_libra_de_un_requisito_no_lo_es(marcas, frase, vale):
    """Secciones bilingües (4/5/2026): el máster de español, en China, libra de tener el de
    profesorado. La IA dijo que lo exigían."""
    una, dos, seis = marcas
    texto = f"""2. Requisitos de los candidatos.
e) Estar en posesión del máster de profesorado, con las excepciones
siguientes:
{una} Los diplomados en Educación Primaria (BOE del 28).
{dos} Para las plazas de inglés se exigirá el nivel C1.
{seis} Para las plazas ofertadas en China, los solicitantes que acrediten estar en posesión del
Máster de Español como Lengua Extranjera.
3
f) Tener dos años de experiencia docente."""
    assert cita(frase, texto)
    assert bool(cita(frase, texto, entera=True)) is vale


def test_los_titulos_sin_punto_del_banco_de_espana():
    """«1 DESCRIPCIÓN DEL PUESTO DE TRABAJO»: sin reconocerlos, no se leían (30/12/2026)."""
    partes = _partes("bases_banco.txt")
    assert [a.titulo for a in partes][:3] == [
        "DESCRIPCIÓN DEL PUESTO DE TRABAJO", "REQUISITOS Y FORMA DE ACREDITACIÓN", "TRIBUNAL"]
    assert len(partes) == 11 and son_bases(partes)
    # La fila de una tabla empieza igual, y no hace apartados.
    assert apartados("1 ENFERMERO DEL TRABAJO\n2 MÉDICO DEL TRABAJO\n3 TÉCNICO DE PREVENCIÓN") == []


def test_un_pdf_dice_a_donde_llevan_sus_enlaces_y_cuantas_hojas_son_foto(monkeypatch):
    """Las del Banco de España no dan el sueldo: enlazan a la página que lo da. Y una hoja
    escaneada no se ha leído, aunque las demás sí."""
    class Pagina:
        images = [{}]
        hyperlinks = [
            {"uri": "https://www.bde.es/trabajar", "x0": 1, "top": 2, "x1": 3, "bottom": 4},
            {"uri": "mailto:seleccion@bde.es", "x0": 1, "top": 2, "x1": 3, "bottom": 4}]

        def __init__(self, texto):
            self.texto = texto

        def filter(self, vale):
            return self

        def crop(self, caja, strict):
            assert caja == (1, 2, 3, 4)
            return Pagina("Trabajar en un\nBanco Central")

        def extract_text(self, **kw):
            return self.texto

    class Pdf:
        pages = [Pagina("Las bases de la convocatoria, que pasan de cincuenta letras."), Pagina("")]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    import pdfplumber
    monkeypatch.setattr(pdfplumber, "open", lambda f: Pdf())
    doc = leer_documento(b"%PDF-")
    assert doc.enlaces == (("Trabajar en un Banco Central", "https://www.bde.es/trabajar"),) * 2
    assert doc.fotos == 1 and doc.startswith("Las bases")
    # Uno mal escrito no deja las bases sin leer: `leer_documento` es también de docencia.
    monkeypatch.setattr(Pagina, "hyperlinks", [{"uri": "https://a.es"}])
    assert leer_documento(b"%PDF-") == doc and leer_documento(b"%PDF-").enlaces == ()
    # Ni una hoja de la que no se sabe si es una foto: cuenta como que sí.
    monkeypatch.setattr(Pagina, "images", property(lambda self: 1 / 0))
    assert leer_documento(b"%PDF-") == doc and leer_documento(b"%PDF-").fotos == 1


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
