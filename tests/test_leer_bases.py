"""Qué piden unas bases, cuánto cuesta y dónde se pide (spec 006, fase 2).

Lo que impiden:
- decir algo que las bases no dicen, aunque lo diga la IA (R33);
- dar por requisito lo que solo da puntos (R34): el inglés de Donostia;
- hacer como que se han leído las que no, o preguntar cada día por las mismas.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from vigia import bases, enricher, leer_bases
from vigia.clausulas import apartados
from vigia.storage import Item, Storage

DATOS = Path(__file__).parent / "datos"
HOY = date(2026, 12, 24)
PORTAL = "https://ayto-sanfernando.convoca.online/"
CARNE = "f) Estar en posesión del permiso de conducir de la clase B."
TASA = ("deberán hacer efectivo en función del Grupo al que pretenden acceder es de 31,10 euros")
DONDE = ("Las solicitudes se presentarán preferentemente de forma telemática, a través del "
         f"siguiente enlace: {PORTAL}")
TEST = "consistirá en contestar un cuestionario de ochenta (80) preguntas"
SAN_FERNANDO = {
    "exige": [{"tipo": "carne", "dato": "carné de conducir B", "frases": [CARNE]}],
    "tasa": {"dato": 31.10, "frases": [TASA]},
    "donde": {"dato": "por internet, en ayto-sanfernando.convoca.online", "frases": [DONDE]},
    "examen": [{"dato": "cuestionario de 80 preguntas", "frases": [TEST]}],
    "siguiente": {"dato": "en la página web y en el tablón de anuncios", "frases": [
        "Los sucesivos anuncios se publicarán en la página web y en el tablón de anuncios"]},
}


def _texto(nombre):
    return (DATOS / f"bases_{nombre}.txt").read_text(encoding="utf-8")


def _comprobado(dicho, nombre="san_fernando"):
    return leer_bases.comprobar(dicho, apartados(_texto(nombre)))


# ---------------------------------------------------------------------------
# La IA señala, el programa comprueba
# ---------------------------------------------------------------------------

def test_cada_dato_con_su_frase():
    d = _comprobado(SAN_FERNANDO)
    assert d["exige"] == [{"c": "carne", "t": "carné de conducir B", "f": [CARNE]}]
    assert d["tasa"] == {"e": 31.1, "f": [TASA + "."]}
    assert d["donde"] == {"t": "por internet, en ayto-sanfernando.convoca.online", "f": [DONDE]}
    assert d["examen"][0]["t"] == "cuestionario de 80 preguntas"
    assert d["siguiente"]["t"] == "en la página web y en el tablón de anuncios"


def test_un_dato_cuya_frase_no_esta_no_sale():
    inventado = {
        "exige": [{"tipo": "idioma", "dato": "inglés B2",
                   "frases": ["g) Acreditar un nivel B2 de inglés."]}],
        "tasa": {"dato": 45, "frases": ["El importe de la tasa será de 45 euros."]},
        "donde": {"dato": "en el registro", "frases": ["Se presentarán en el registro general."]},
        "examen": [{"dato": "test de 100 preguntas", "frases": ["Un test de 100 preguntas."]}],
        "siguiente": {"dato": "en el BOE", "frases": []},
    }
    assert _comprobado(inventado) == {}


def test_una_frase_que_habla_de_otra_cosa_no_vale():
    """La IA dijo que lo siguiente de Donostia saldrá en el boletín, por una frase sobre
    ampliar las plazas: sus bases lo dejan a las generales."""
    otra = "se hará público en el Boletín Oficial de Gipuzkoa, y en la página web del Ayuntamiento."
    suya = ("La publicación de la convocatoria, así como las comunicaciones y notificaciones "
            "derivadas de la misma, se realizarán conforme a lo dispuesto para cada caso en las "
            "bases generales")
    dato = "en el Boletín Oficial de Gipuzkoa y en la página web del Ayuntamiento"
    d = _comprobado({"siguiente": {"dato": dato, "frases": [otra, suya]}}, "donostia")
    assert d == {"siguiente": {"f": [suya]}}
    assert _comprobado({"siguiente": {"dato": dato, "frases": [otra]}}, "donostia") == {}
    # De qué habla lo dice la frase entera, no el trozo que ha copiado la IA.
    texto = ("Los recursos se presentarán en el registro. La lista de admitidos, con sus "
             "causas, se publicará en la web municipal. Las solicitudes, en la sede electrónica.")
    for k, trozo, vale in (("siguiente", "se publicará en la web municipal", True),
                           ("donde", "se presentarán en el registro", False),
                           ("donde", ", en la sede electrónica", True)):
        d = leer_bases._dicho({"dato": trozo[trozo.index("en "):], "frases": [trozo]}, texto, 120, k)
        assert bool(d) is vale, trozo


def test_un_merito_no_es_un_requisito():
    """Las de Donostia exigen el C1 de euskera; el inglés da puntos."""
    d = _comprobado({"exige": [
        {"tipo": "idioma", "dato": "euskera C1C1", "frases": [
            "Acreditación del perfil lingüístico C1C1 (nivel del Marco Común Europeo de Referencia "
            "para las Lenguas) de euskera"]},
        {"tipo": "idioma", "dato": "inglés", "frases": [
            "Se valorará la acreditación de conocimiento de los idiomas inglés, francés y alemán."]},
    ]}, "donostia")
    assert [x["t"] for x in d["exige"]] == ["euskera C1"]


def test_si_la_frase_vale_y_el_dato_no_queda_la_frase():
    """Callar que piden un carné sería peor que no decir cuál."""
    for dato in ("carné de conducir C", "carné de conducir B y vehículo propio", "x " * 60, None):
        d = _comprobado({"exige": [{"tipo": "carne", "dato": dato, "frases": [CARNE]}]})
        assert d["exige"] == [{"c": "carne", "f": [CARNE]}]
    assert _comprobado({"donde": {"dato": "en el registro general", "frases": [DONDE]}}) == {
        "donde": {"f": [DONDE]}}


@pytest.mark.parametrize("dato, sale", [
    ("Por internet, en el portal (preferentemente en ayto.es)", "por internet, en el portal"),
    ("por internet, en la web del Ayuntamiento, con certificado", "por internet"),
    ("en el registro (o por internet)", None)])
def test_de_lo_que_no_esta_en_la_frase_se_quita_solo_eso(dato, sale):
    frase = "Las solicitudes se presentarán preferentemente de forma telemática en el portal"
    d = leer_bases._dicho({"dato": dato, "frases": [frase]}, frase, 120)
    assert d.get("t") == sale and d["f"] == [frase]


def test_a_un_requisito_no_se_le_quita_nada_detras_de_una_coma():
    """«inglés B2, o francés B2» no es «inglés B2»."""
    frase = "Acreditar un nivel B2 de inglés, o bien del otro idioma de la convocatoria."
    x = {"dato": "inglés B2, o francés B2", "frases": [frase]}
    assert "t" not in leer_bases._dicho(x, frase, 90, requisito=True)


@pytest.mark.parametrize("tipo, dato, cabe", [
    ("puesto", "funcionario de carrera", True),
    ("puesto", "del Cuerpo de Maestros", True),
    ("puesto", "Cuerpo de Maestros", "del Cuerpo de Maestros"),
    ("puesto", "Pertenecer al Cuerpo de Maestros", "del Cuerpo de Maestros"),
    ("puesto", "en servicio activo", False),
    ("otro", "destino en Ceuta", True),
    ("otro", "tener destino en Ceuta", False),          # «si tienes tener destino…»
    ("titulo", "máster en Maestros", True),
])
def test_lo_que_no_cabe_en_la_primera_linea_no_se_dice(tipo, dato, cabe):
    """Con las palabras de la frase, pero sin que se entienda en el aviso."""
    frase = ("Tener destino en Ceuta, un máster, y ser funcionario de carrera y pertenecer al "
             "Cuerpo de Maestros en servicio activo.")
    partes = apartados("\n".join([
        "1ª Objeto. Varias plazas.", "2ª Requisitos. " + frase, "3ª Solicitudes. En la sede.",
        "4ª Méritos. Los del anexo."]))
    d = leer_bases.comprobar({"exige": [{"tipo": tipo, "dato": dato, "frases": [frase]}]}, partes)
    (x,) = d["exige"]
    assert x["f"] == [frase] and x.get("t") == {True: dato, False: None}.get(cabe, cabe)


CURSO = ("Haber obtenido una titulación universitaria o ser estudiante universitario, como mínimo "
         "de segundo curso, al cierre de la convocatoria.")


@pytest.mark.parametrize("frase, dato, sale", [
    (CURSO, "titulación universitaria o ser estudiante universitario, como mínimo de segundo "
            "curso", None),
    ("Ser estudiante universitario de segundo curso.", "estudiante universitario de segundo curso",
     None),
    ("Ser mayor de edad y ser menor de 45 años a 1 de enero de 2027.",
     "menor de 45 años a 1 de enero de 2027", "menos de 45 años a 1 de enero de 2027")])
def test_detras_de_si_tienes_se_tiene_que_entender(frase, dato, sale):
    """Auxiliares de conversación (13/5/2026): «si tienes titulación universitaria o ser
    estudiante universitario, como mínimo de segundo curso y menor de 45 años…»."""
    assert leer_bases._dicho({"dato": dato, "frases": [frase]}, frase, 90, "exige", True) == {
        **({"t": sale} if sale else {}), "f": [frase]}


def test_una_frase_que_la_ia_ha_partido_se_ensena_una_vez():
    partes = [CURSO[:CURSO.index(" mínimo")], CURSO[CURSO.index("mínimo"):]]
    assert leer_bases._con_frases({"frases": partes}, CURSO, entera=True) == (None, [CURSO])


@pytest.mark.parametrize("dato, cabe", [
    ("en la sede electrónica", True), ("telemáticamente en la sede", True),
    ("De forma telemática, en la sede electrónica", True), ("solicitudes en la sede", False)])
def test_donde_se_pide_tambien_tiene_que_caber(dato, cabe):
    for k, que in (("donde", "solicitudes"), ("siguiente", "listas")):
        frase = f"Las {que} se presentarán de forma telemática en la sede electrónica."
        partes = apartados("\n".join(["1ª Objeto. Una plaza.", "2ª Requisitos. Los de ley.",
                                      "3ª Solicitudes. " + frase, "4ª Méritos. Los del anexo."]))
        d = leer_bases.comprobar({k: {"dato": dato, "frases": [frase]}}, partes)[k]
        assert ("t" in d) is (cabe and (k == "donde" or dato.startswith("en")))


def test_lo_que_solo_le_falta_la_preposicion_se_la_pone_el_programa():
    """Haiku contesta tres de cada cuatro veces «sede electrónica del MEFD, …»."""
    frase = ("Las solicitudes, en la sede electrónica del MEFD, aplicación Profex 2, o en el "
             "Registro General, y las listas, en su página web")
    for dato, k, sale in (
            ("sede electrónica del MEFD, aplicación Profex 2", "donde",
             "en la sede electrónica del MEFD, aplicación Profex 2"),
            ("Registro General", "donde", "en el Registro General"),
            ("página web", "siguiente", "en la página web")):
        assert leer_bases._dicho({"dato": dato, "frases": [frase]}, frase, 120, k)["t"] == sale


@pytest.mark.parametrize("dato, sale", [
    ("por internet, en https://ayto.convoca.online/", "por internet, en ayto.convoca.online"),
    ("en https://ayto.convoca.online/, con certificado", "en ayto.convoca.online, con certificado"),
    ("por internet, en www.comunidad.madrid/concurso-traslados-madrile... o en su sede",
     "por internet")])
def test_una_direccion_sin_https_y_si_esta_cortada_no_se_dice(dato, sale):
    """El BOCM acorta las largas con puntos suspensivos, y así no llevan a ningún sitio."""
    frase = ("Las solicitudes, por internet y con certificado, en https://ayto.convoca.online/, en "
             "www.comunidad.madrid/concurso-traslados-madrile... o en su sede")
    assert leer_bases._dicho({"dato": dato, "frases": [frase]}, frase, 120, "donde")["t"] == sale


def test_donde_se_pide_vale_si_lo_dice_el_apartado_de_las_solicitudes():
    """«Los candidatos deben emplear la Sede…» no nombra las solicitudes: su título, sí."""
    frase = "Los candidatos deben emplear la Sede Electrónica, aplicación Profex 2."
    dicho = {"donde": {"dato": "en la Sede Electrónica, aplicación Profex 2", "frases": [frase]}}
    for tercero, vale in (("Presentación de solicitudes", True), ("Publicidad", False)):
        partes = apartados("\n".join(["1ª Objeto. Varias plazas.", "2ª Requisitos. Los de ley.",
                                      f"3ª {tercero}. {frase}", "4ª Méritos. Los del anexo."]))
        assert ("donde" in leer_bases.comprobar(dicho, partes)) is vale


def test_si_hay_otra_opcion_se_ensena_la_frase_entera():
    """Decir «solo si ya eres del Cuerpo de Profesores» echaría a los catedráticos."""
    una = "Ser del Cuerpo de Profesores"
    entera = una + " o, en su defecto, del Cuerpo de Catedráticos."
    partes = apartados("\n".join(["1ª Objeto. Un concurso.", "2ª Requisitos. " + entera,
                                  "3ª Solicitudes. En la sede.", "4ª Méritos. Los del anexo."]))
    for dato, t in (("del Cuerpo de Profesores", None), (
            "del Cuerpo de Profesores o del Cuerpo de Catedráticos",) * 2):
        d = leer_bases.comprobar({"exige": [{"tipo": "puesto", "dato": dato, "frases": [una]}]}, partes)
        assert d["exige"] == [{"c": "puesto", **({"t": t} if t else {}), "f": [entera]}]


VISITANTES = [
    "1ª Objeto. Se convocan plazas de profesores visitantes en Alemania y en China.",
    "2ª Requisitos de los candidatos. Acreditar un nivel B2 de alemán para las plazas de "
    "Alemania. Acreditar un nivel B2 de inglés para las de China. Tener dos años de experiencia.",
    "3ª Solicitudes. Se presentarán en la sede electrónica.",
    "4ª Proceso de selección. Constará de una entrevista."]


def test_lo_que_piden_solo_en_algunas_plazas_lo_dice():
    """Si no, a quien va a Alemania se le pediría también el inglés de China."""
    def x(dato, frase, solo, tipo="idioma"):
        return {"tipo": tipo, "dato": dato, "solo": solo, "frases": [frase]}
    partes = apartados("\n".join(VISITANTES))
    d = leer_bases.comprobar({"exige": [
        x("alemán B2", "Acreditar un nivel B2 de alemán", "plazas de Alemania"),
        x("inglés B2", "Acreditar un nivel B2 de inglés", "plazas en Canadá y en Australia"),
        x("inglés B2", "Acreditar un nivel B2 de inglés", "plazas en Canadá y en Australia"),
        x("dos años de experiencia", "Tener dos años de experiencia", None, "experiencia"),
    ]}, partes)
    assert [(e["t"], e.get("s")) for e in d["exige"]] == [
        ("alemán B2", "plazas de Alemania"), ("inglés B2", "algunas plazas"),
        ("dos años de experiencia", None)]


DENTRO = "Podrá participar el personal funcionario de carrera de la Comunidad de Madrid."


@pytest.mark.parametrize("cambio, sale", [
    ("", True),
    (" El sistema selectivo será el de oposición en turno libre.", False),
    (" El acceso será por el sistema general de acceso libre.", False),
    (" Es un puesto de libre designación.", True)])
def test_solo_si_ya_eres_nunca_si_hay_turno_libre(cambio, sale):
    """Un «solo si ya eres…» que no es verdad haría perder una plaza."""
    partes = apartados("\n".join([
        "1ª Objeto. Se convoca una plaza." + cambio, "2ª Requisitos. " + DENTRO,
        "3ª Solicitudes. Se presentarán en la sede electrónica.",
        "4ª Admisión de aspirantes. Quien no sea de ese cupo pasará al turno libre."]))
    d = leer_bases.comprobar({"exige": [
        {"tipo": "puesto", "dato": "funcionario de carrera", "frases": [DENTRO]}]}, partes)
    assert ("exige" in d) is sale


CATEDRATICOS = ("Acreditar una antigüedad mínima de ocho años como funcionario de carrera en el "
                "Cuerpo de Profesores de Enseñanza Secundaria o en el Cuerpo de Profesores de Artes "
                "Plásticas y Diseño.")
EXPERTOS = ("Contar con una antigüedad mínima de tres años como funcionario o funcionaria de "
            "carrera en servicio activo.")


@pytest.mark.parametrize("frase, dato, salen", [
    (CATEDRATICOS, "ocho años como funcionario de carrera en el Cuerpo de Profesores de Enseñanza "
                   "Secundaria", [("puesto", "funcionario de carrera")]),
    (EXPERTOS, "tres años como funcionario de carrera", [
        ("puesto", "funcionario o funcionaria de carrera"),
        ("experiencia", "tres años como funcionario de carrera")]),
    # Vale otra cosa, dice justo lo contrario o libra de otro requisito.
    ("Tener un máster o tres años como funcionario de carrera.", "máster", [("experiencia", None)]),
    ("No haber tomado posesión como funcionario de carrera del mismo Cuerpo.", None,
     [("experiencia", None)]),
    ("Quedan exentos quienes lleven tres años como funcionario de carrera.", None,
     [("experiencia", None)])])
def test_anos_como_funcionario_de_carrera_es_solo_para_quien_ya_lo_es(frase, dato, salen):
    """La IA lo cuenta unas veces como puesto y otras como experiencia: el acceso a
    catedráticos (Madrid, 16/6/2026) habría salido en verde."""
    def dice(resto=""):
        partes = apartados("\n".join(["1ª Objeto. Un concurso." + resto, "2ª Requisitos. " + frase,
                                      "3ª Solicitudes. En la sede.", "4ª Méritos. Los del anexo."]))
        d = leer_bases.comprobar({"exige": [
            {"tipo": "experiencia", "dato": dato, "frases": [frase]}]}, partes)
        assert all(x["f"] == [frase] for x in d["exige"])
        return [(x["c"], x.get("t")) for x in d["exige"]]
    assert dice() == salen
    assert [c for c, _ in dice(" El sistema será de turno libre.")] == ["experiencia"]


def test_para_quien_es_puede_decirlo_el_objeto():
    """La Orden 585/2026 solo lo dice ahí; un carné, en cambio, no valdría."""
    objeto = "Se aprueba convocatoria entre personal funcionario de carrera de la Comunidad."
    partes = apartados("\n".join([
        "1ª Objeto. " + objeto, "2ª Requisitos. Los del anexo.",
        "3ª Solicitudes. En la sede electrónica.", "4ª Méritos. Los del anexo."]))
    for tipo, sale in (("puesto", 1), ("otro", 0)):
        d = leer_bases.comprobar({"exige": [
            {"tipo": tipo, "dato": "funcionario de carrera", "frases": [objeto]}]}, partes)
        assert len(d.get("exige", [])) == sale


@pytest.mark.parametrize("dato, sale", [
    (31.1, 31.1), ("31,10", 31.1), ("31,10 euros", 31.1), ("31.10 €", 31.1), (28.95, None),
    (3110, None), ("31,10 o 28,95", None), ("gratis", None), (None, None)])
def test_la_tasa_es_la_que_pone_su_frase(dato, sale):
    d = _comprobado({"tasa": {"dato": dato, "frases": [TASA]}})
    assert d.get("tasa", {}).get("e") == sale


@pytest.mark.parametrize("dicho", [
    {}, {"exige": None, "tasa": [], "donde": "aquí", "examen": {"dato": 1}, "siguiente": 3},
    {"exige": ["carné", {"tipo": "raro", "dato": "carné de conducir B", "frases": [CARNE]},
               {"tipo": "carne", "dato": "carné", "frases": {"una": 1}}]},
])
def test_una_respuesta_rara_no_rompe_nada(dicho):
    assert _comprobado(dicho) == {}


# ---------------------------------------------------------------------------
# Una vez por anuncio, y se guarda
# ---------------------------------------------------------------------------

@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "de-mentira")
    s = Storage(tmp_path / "seen.db")
    yield s
    s.close()


@pytest.fixture
def ia(monkeypatch):
    """La IA y el buscador, de mentira. `dice` y `hay` pueden ser un error."""
    estado = SimpleNamespace(dice=SAN_FERNANDO, pedido=[], buscado=[],
                             hay=bases.Bases("https://a.es/bases", _texto("san_fernando")))

    def create(**kw):
        estado.pedido.append(kw)
        if isinstance(estado.dice, Exception):
            raise estado.dice
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=8000, output_tokens=700), content=[
            SimpleNamespace(type="text", text=f"```json\n{json.dumps(estado.dice)}\n```")])

    def buscar(item):
        estado.buscado.append(item.id_hash)
        if isinstance(estado.hay, Exception):
            raise estado.hay
        return estado.hay
    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: SimpleNamespace(
        messages=SimpleNamespace(create=create)))
    monkeypatch.setattr(bases, "buscar", buscar)
    return estado


def _plaza(n=1, dia=22, mes=12, **kw):
    datos = dict(
        source="bocm", url=f"https://www.bocm.es/{n}", fecha=date(2026, mes, dia),
        titulo="San Fernando de Henares. Proceso selectivo para una plaza de Enfermero/a",
        categoria="oposicion", first_seen_at=datetime(2026, mes, dia, 9), fase="convocatoria",
        organismo="Ayuntamiento de San Fernando de Henares", process_type="oposicion",
        enriched_version=1, is_relevant=True)
    return Item(**{**datos, **kw})


def _guardado(base):
    ((d),) = base.get_bases().values()
    return d


def test_se_leen_una_vez_y_se_guardan(base, ia):
    item = _plaza()
    base.save(item)
    base.update_enrichment(item)
    assert leer_bases.completar(base, HOY) == 1
    d = _guardado(base)
    assert d["de"] == item.id_hash and d["url"] == "https://a.es/bases" and "motivo" not in d
    assert d["cierre"] == "2027-01-11" and d["generales"] == {
        "t": "las del Boletín Oficial de la Comunidad de Madrid, número 131, de 3 de junio de 2025",
        "u": "https://www.bocm.es/boletin/bocm-20250603-131"}
    assert d["datos"]["exige"][0]["t"] == "carné de conducir B"
    enviado = ia.pedido[0]["messages"][0]["content"]
    assert enviado.startswith("<bases>") and CARNE[3:20] in enviado
    assert "PROTECCIÓN DE DATOS" not in enviado.upper()
    assert leer_bases.completar(base, HOY) == 0 and len(ia.pedido) == 1


def test_sin_clave_no_se_hace_nada(base, ia, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    base.save(_plaza())
    assert leer_bases.completar(base, HOY) == 0 and ia.buscado == []


def test_solo_las_de_lo_que_se_puede_pedir(base, ia):
    base.save(_plaza(1, 1, 3))  # de marzo: ya no
    base.save(_plaza(2, source="codem", titulo="Bolsa de empleo de Enfermería del Trabajo"))
    assert leer_bases.completar(base, HOY) == 0 and ia.buscado == []


def test_si_la_web_dice_que_no_no_se_vuelve(base, ia):
    ia.hay = bases.Rechazo("https://a.es contesta 403")
    base.save(_plaza())
    for _ in range(3):
        leer_bases.completar(base, HOY)
    assert len(ia.buscado) == 1 and _guardado(base)["motivo"] == bases.NO_ABRE


@pytest.mark.parametrize("falla", ["red", "ia"])
def test_si_falla_la_red_o_la_ia_se_repite_cinco_dias(base, ia, falla):
    antes = ia.hay
    if falla == "red":
        ia.hay = OSError("no contesta")
    else:
        ia.dice = RuntimeError("sin saldo")
    base.save(_plaza())
    leer_bases.completar(base, HOY)
    assert _guardado(base)["motivo"] == leer_bases.HOY_NO
    for _ in range(8):
        leer_bases.completar(base, HOY)
    assert len(ia.buscado) == 5 and _guardado(base)["motivo"] == leer_bases.NUNCA
    # Si al segundo día va, ya está.
    base.guardar_bases(*next((k, {**d, "veces": 1}) for k, d in base.get_bases().items()))
    ia.hay, ia.dice = antes, SAN_FERNANDO
    assert leer_bases.completar(base, HOY) == 1
    assert "motivo" not in _guardado(base) and "falta" not in _guardado(base)


def test_con_dos_dailies_al_dia_tambien_son_cinco_dias(base, ia):
    """Hay uno por la mañana y otro por la tarde: a cinco intentos, se rendía al tercer día."""
    ia.hay = OSError("no contesta")
    base.save(_plaza())
    van = []
    for n in range(7):
        for _ in range(2):
            leer_bases.completar(base, HOY + timedelta(days=n))
        van.append(len(ia.buscado))
    assert van == [2, 4, 5, 6, 7, 7, 7]


def test_si_la_web_del_anuncio_no_contesta_se_dice_cual_es_y_se_repite(base, ia):
    """La sede de Getafe no contesta desde donde corre el bot, y desde casa sí."""
    ia.hay = bases.Bases("https://sede.es/empleo", motivo=bases.NO_ABRE, falta=True)
    base.save(_plaza())
    for _ in range(8):
        leer_bases.completar(base, HOY)
    d = _guardado(base)
    assert len(ia.buscado) == 5
    assert d["url"] == "https://sede.es/empleo" and d["motivo"] == bases.NO_ABRE


def test_unas_bases_raras_no_cortan_las_demas(base, ia, monkeypatch):
    """Se leen de la más nueva a la más vieja: la que fallara dejaría sin leer, cada día,
    todas las de detrás."""
    bien = leer_bases.cierre_segun_texto

    def cierre(texto, fuente, dia):
        return bien(texto, fuente, dia) if dia.day != 23 else date(2026, 2, 31)
    monkeypatch.setattr(leer_bases, "cierre_segun_texto", cierre)
    base.save(_plaza(1))
    base.save(_plaza(2, 23, organismo="Ayuntamiento de Getafe",
                     titulo="Getafe. Proceso selectivo para una plaza de Enfermero/a"))
    assert leer_bases.completar(base, HOY) == 1
    assert {d["del"][-2:]: d.get("motivo") for d in base.get_bases().values()} == {
        "22": None, "23": leer_bases.HOY_NO}


def test_otro_anuncio_de_lo_mismo_se_lee_y_si_no_lleva_a_ninguna_vale_lo_leido(base, ia):
    base.save(_plaza(1, 1))
    leer_bases.completar(base, HOY)
    base.save(_plaza(1, 22, url="https://www.bocm.es/1#b", first_seen_at=datetime(2026, 12, 23)))
    ia.hay = bases.Bases(None, motivo=bases.NO_DICE)
    leer_bases.completar(base, HOY)
    d = _guardado(base)
    assert len(ia.buscado) == 2 and d["de"] == ia.buscado[1] and "motivo" not in d
    assert d["datos"]["tasa"]["e"] == 31.1 and "cierre" not in d  # el plazo es de cada anuncio
    # Un año después es otra convocatoria.
    nuevo = {"de": "x", "del": "2027-12-01", "motivo": bases.NO_DICE}
    assert leer_bases._con_lo_de_antes(dict(nuevo), d) == nuevo


def test_el_plazo_que_abre_una_correccion_es_el_suyo(ia):
    """Con las bases del día 1, una corrección del 22 que abre otro plazo."""
    ia.hay = ia.hay._replace(corrige=date(2026, 12, 1))
    con = _plaza(extra={"porque": {"pide": "2027-01-11"}})
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: 1 / 0))
    assert "cierre" not in leer_bases.leer(cliente, "m", con, enricher._uso_vacio())
    assert leer_bases.leer(cliente, "m", _plaza(), enricher._uso_vacio())["cierre"] == "2026-12-21"
