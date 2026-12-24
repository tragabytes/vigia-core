"""«¿Por qué me llega?»: las tres frases y su prueba (spec 006, fase 3).

Con los anuncios de verdad de las maquetas. Lo que impide casi todo esto falla en silencio:
una cita que no está en el anuncio, o que es de otra plaza, se lee igual de bien que una
buena.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup

from vigia import bases, enricher, leer_bases, motivos, porque, procesos
from vigia.extractor import extract
from vigia.profile import Motivo, get_active_profile, set_active_profile
from vigia.sources import las_rozas
from vigia.sources.base import RawItem
from vigia.storage import Item, Storage

DATOS = Path(__file__).parent / "datos"


def _texto(nombre):
    return (DATOS / nombre).read_text(encoding="utf-8")


def _item(titulo="Una plaza de Enfermero/a", url="https://x.es/1", dia="2026-12-22", source="boe",
          **kw):
    return Item(source=source, url=url, titulo=titulo, fecha=date.fromisoformat(dia),
                categoria=kw.pop("categoria", "oposicion"),
                first_seen_at=datetime.fromisoformat(kw.pop("visto", dia) + "T09:00:00"), **kw)


@pytest.fixture
def base(tmp_path):
    s = Storage(tmp_path / "seen.db")
    yield s
    s.close()


@pytest.fixture
def con_perfil():
    """Cambia algo del perfil y lo deja como estaba."""
    import dataclasses
    antes = get_active_profile()
    yield lambda **kw: set_active_profile(dataclasses.replace(antes, **kw))
    set_active_profile(antes)


def _marcado(cita):
    return cita["t"][slice(*cita["m"])]


# --- las cuatro respuestas de las maquetas -----------------------------------

TABLA = las_rozas._tablas(BeautifulSoup(_texto("las_rozas.html"), "lxml"))["PI-03/2024"]
VISTO_ROZAS = las_rozas._detalles(BeautifulSoup(_texto("las_rozas.html"), "lxml"))["PI-03/2024"]
EXIGE_CARNE = {"c": "carne", "t": "permiso de conducir clase B",
               "f": ["f) Estar en posesión del permiso de conducir de la clase B."]}
TASA = {"e": 31.1, "f": ["el importe que los/as aspirantes deberán hacer efectivo en función del "
                         "Grupo al que pretenden acceder es de 31,10 euros."]}
DONDE = {"t": "por internet, en ayto-sanfernando.convoca.online/procesos", "f": ["…"]}


def _reales():
    crudo = json.loads(_texto("avisos_enfermeria.json"))["items"]
    return [Item(**{**c, "fecha": date.fromisoformat(c["fecha"]),
                    "first_seen_at": datetime.fromisoformat(c["first_seen_at"])}) for c in crudo]


def _proceso(id10, prepara):
    grupo = next(g for g in procesos.juntar(_reales()) if any(i.id_hash[:10] == id10 for i in g))
    for i in grupo:
        i.extra = {}
        if i.id_hash[:10] == id10:
            prepara(i)
    return procesos.montar([i for i in grupo if i.first_seen_at.date() <= date(2026, 12, 23)]), grupo


def _leido(texto, **extra):
    def prepara(i):
        i.extra = {"porque": porque.marcas(i, texto), "citas": motivos.citas(i, texto), **extra}
        if i.extra["porque"].get("pide"):
            i.deadline_inscripcion = i.extra["porque"]["pide"]
            i.deadline_estimated = True
    return prepara


def _rozas(i):
    i.extra = {"porque": VISTO_ROZAS, "citas": las_rozas._citas(TABLA, VISTO_ROZAS)}
    i.deadline_inscripcion = VISTO_ROZAS["pide"]


CASOS = {
    "20110007d2": (
        _leido(_texto("boe_egoa.txt"), bases={"de": "", "datos": {"tasa": {
            "e": 23.33, "f": ["El importe de la tasa por derechos de examen será de 23,33 euros."]}}}),
        ["Porque esta escala, «Sanidad y Consumo», tiene plazas de Enfermería.",
         {"f": "2026-12-21", "t": ["ha salido en el BOE.", "salió en el BOE."]},
         "Ahora apúntate y paga la tasa: 23,33\u00a0€."],
        ["BOE, 21 de diciembre", "Dentro del anuncio", "El plazo", "Las bases"],
        ["Escala de Gestión de Organismos Autónomos, especialidad Sanidad y Consumo",
         "Grado en Enfermería", "veinte días hábiles", "23,33 euros"]),
    "bfb0d7c739": (
        _leido(_texto("bocm_san_fernando.txt"),
               bases={"de": "", "datos": {"exige": [EXIGE_CARNE], "tasa": TASA, "donde": DONDE}}),
        ["Porque dice «plaza de Enfermero/a» y es de la Comunidad de Madrid.",
         {"f": "2026-12-22", "t": ["ha salido en el BOCM.", "salió en el BOCM."]},
         "Ahora pídela por internet, en ayto-sanfernando.convoca.online, y paga la tasa: "
         "31,10\u00a0€."],
        ["BOCM, 22 de diciembre", "El plazo", "Las bases", None],
        ["plaza de Enfermero/a", "veinte (20) días naturales",
         "permiso de conducir de la clase B", "31,10 euros"]),
    "caff9bb224": (
        _rozas,
        ["Porque dice «Diplomado Universitario de Enfermería»: desde el 22 de diciembre miro "
         "también sin especialidad.",
         {"f": "2026-12-23", "t": ["la he visto por primera vez.", "la vi por primera vez."]},
         "Ahora nada: era solo para quien ya trabaja allí."],
        ["Las Rozas", "El plazo", "Para quién es"],
        ["Diplomado Universitario de Enfermería", "25 de marzo de 2025", "Promoción Interna"]),
    "962c9019c8": (
        lambda i: setattr(i, "raw_text", _texto("sede_comunidad.txt")),
        ["Porque sigo esta oposición desde abril: es de «Enfermería del Trabajo».",
         None, "Ahora, solo si estás entre los aprobados: tienes hasta el 28 de diciembre."],
        ["Sede de la Comunidad de Madrid", "El plazo", "Para quién es"],
        ["Enfermería del Trabajo", "28 de diciembre de 2026", "aspirantes aprobados"]),
}


@pytest.mark.parametrize("id10", CASOS)
def test_las_cuatro_respuestas_de_las_maquetas(id10):
    prepara, (por_que, dia, ahora), sitios, marcado = CASOS[id10]
    p, _ = _proceso(id10, prepara)
    q, t = p["porque"], porque.tramo(p["dice"], date(2026, 12, 23))
    assert (q["p"], t["n"]) == (por_que, ahora)
    assert dia is None or q["h"] == dia
    assert [c.get("s") for c in q["c"]] == sitios
    assert [_marcado(c) for c in q["c"]] == marcado


# --- lo que va entre comillas está en el original (E-003, R-005) --------------

LITERALES = [  # texto, fuente, día y cómo se titula
    ("boe_egoa.txt", "boe", "2026-12-21", "Escala de Gestión de Organismos Autónomos"),
    ("bases_egoa.txt", "boe", "2026-12-21", "Una resolución"),
    ("bocm_san_fernando.txt", "bocm", "2026-12-22", "San Fernando de Henares. Ofertas de empleo"),
    ("bases_san_fernando.txt", "bocm", "2026-12-22", "Unas bases"),
    ("bocm_getafe.txt", "bocm", "2026-10-22", "Getafe. Ofertas de empleo"),
    ("boe_getafe.txt", "boe", "2026-11-11", "Ayuntamiento de Getafe"),
    ("bases_donostia.txt", "boe", "2026-11-16", "Donostia"),
    ("sede_comunidad.txt", "comunidad_madrid", "2026-12-15", "Una bolsa"),
]


def _llano(texto):
    return " ".join(texto.split())


@pytest.mark.parametrize("fase", ["convocatoria", "admitidos_provisional", "propuesta_nombramiento"])
@pytest.mark.parametrize("fichero,fuente,dia,titulo", LITERALES, ids=[x[0] for x in LITERALES])
def test_todo_lo_que_se_cita_esta_tal_cual(fichero, fuente, dia, titulo, fase):
    texto = _texto(fichero)
    item = _item(titulo, source=fuente, dia=dia, fase=fase, deadline_inscripcion="2026-12-28")
    citas = motivos.citas(item, texto, ("2027-01-11",))
    assert citas, "algo hay que enseñar en cada uno de estos"
    for c in citas:
        assert c["t"].removeprefix("… ").rstrip("…") in _llano(f"{titulo}\n{texto}")
        ini, fin = c["m"]
        assert 0 <= ini < fin <= len(c["t"]) and len(c["t"]) <= motivos.LETRAS + 4 + fin - ini
        # Sin palabras partidas: ni lo marcado ni lo recortado.
        assert not re.search(r"\w$", c["t"][:ini]) and not re.match(r"\w", c["t"][fin:])


def test_se_marca_la_palabra_entera_aunque_el_patron_solo_vea_una_parte():
    """`normalize` cambia «/» por un espacio y borra signos como «º»: las posiciones del
    texto que ven los patrones no son las del anuncio."""
    t = "Nº 3.º — Bases: una plaza de Enfermero/a, y 2.ª lista de ENFERMERA(O) de Empresa"
    texto, ini, fin = motivos.palabras(t)
    assert (texto, t[ini:fin]) == (t, "ENFERMERA(O) de Empresa")  # manda el orden del perfil
    assert _marcado(motivos.trozo(t, *motivos._busca(r"plaza de enfermer", t))) == "plaza de Enfermero/a"


# --- la prueba es de esta plaza y no de otra (R4) -----------------------------

def test_de_una_pagina_con_muchas_convocatorias_no_se_cita():
    """La página de Las Rozas tiene 56: el primer «Promoción interna» era de otra."""
    comun = dict(titulo="Una plaza", fase="convocatoria", source="universidades_madrid",
                 raw_text="Otra: Enfermería del Trabajo, solo promoción interna.\n" * 9)
    suya = _item(url="https://x.es/enfermeria", **comun)
    de_todas = _item(url="https://x.es/listado#e0a8563ffc16", **comun)
    for i in (suya, de_todas):
        i.extra = {}
    assert [_marcado(c) for c in motivos._suyas(suya, ())] == ["Enfermería del Trabajo"]
    assert motivos._suyas(de_todas, ()) == []


def test_las_rozas_solo_cita_su_tabla(monkeypatch):
    class Pagina:
        text = _texto("las_rozas.html")
        content = text.encode("utf-8")

        def raise_for_status(self):
            pass
    monkeypatch.setattr(las_rozas.requests, "get", lambda *a, **k: Pagina())
    due = next(r for r in las_rozas.LasRozasSource().fetch(date(2026, 12, 20))
               if r.url.endswith("PI-03/2024"))
    citas = extract(due).extra["citas"]
    assert [_marcado(c) for c in citas] == ["25 de marzo de 2025", "Promoción Interna"]
    assert all(_llano(c["t"].strip("… ")) in _llano("Turno " + " ".join(TABLA.values()) + " Turno "
                                                    + TABLA["turno"]) for c in citas)


def test_al_leer_un_aviso_se_cita_su_pagina_y_no_lo_que_escribe_la_fuente():
    """TodoELE añade al texto «español para extranjeros» para que pase el filtro: eso no lo
    pone la oferta."""
    item = _item("Una plaza", source="epreselec", url="https://x.es/oferta", extra={
        "raw_text": "Enfermería de Empresa (lo dice la fuente)",
        "paginas": [("https://x.es/oferta", "Buscamos Enfermero/a del Trabajo en Madrid."),
                    ("https://x.es/otra", "Aquí piden Enfermería de Salud Laboral.")]})
    enricher._apuntar(item)
    assert [_marcado(c) for c in item.extra["citas"]] == ["Enfermero/a del Trabajo"]


# --- el plazo -----------------------------------------------------------------

def test_no_se_enciende_como_plazo_la_fecha_de_otra_cosa():
    """El 26/11/2026 cerraba el concurso de traslados y se publicó una corrección: la
    primera vez que salía esa fecha era «publicada el 26 de noviembre»."""
    texto = ("Resolución de 24 de noviembre, publicada el 26 de noviembre de 2026.\n"
             "Plazo de presentación de solicitudes del 5 al 26 de noviembre de 2026")
    item = _item(source="novedades", deadline_inscripcion="2026-11-26")
    (c,) = [c for c in motivos.citas(item, texto) if c["k"] == 1]
    assert c["t"].startswith("Plazo de presentación") and _marcado(c) == "26 de noviembre de 2026"
    solo_publicada = motivos.citas(item, texto.split("\n")[0])
    assert [c for c in solo_publicada if c["k"] == 1] == []


def test_una_fecha_sola_en_su_casilla_lleva_encima_de_que_es():
    item = _item(source="todoele", deadline_inscripcion="2026-12-30")
    (c,) = [c for c in motivos.citas(item, "País\nPolonia\nTiempo completo\nFecha límite\n30/12/2026")
            if c["k"] == 1]
    assert c["t"].endswith("Fecha límite 30/12/2026") and _marcado(c) == "30/12/2026"


def test_un_plazo_que_ya_no_es_el_del_veredicto_no_se_ensena():
    """Las bases o la ficha oficial pueden corregir la fecha del anuncio."""
    i = _item(fase="convocatoria", enriched_version=6, deadline_inscripcion="2026-12-28")
    i.extra = {"citas": [{"k": 0, "t": "plaza", "m": [0, 5]},
                         {"k": 1, "f": "2026-12-24", "t": "quince días", "m": [0, 11]}]}
    assert [c["k"] for c in procesos.montar([i])["porque"]["c"]] == [0]
    i.extra["citas"][1]["f"] = "2026-12-28"
    assert [c["k"] for c in procesos.montar([i])["porque"]["c"]] == [0, 1]


# --- «Porque…» ----------------------------------------------------------------

def _por_que(*items, **kw):
    for i in items:
        i.extra = {}
    return procesos.montar(list(items), kw.get("ficha"))["porque"]


def test_sin_las_palabras_se_dice_y_no_se_inventan():
    q = _por_que(_item("Orden 585/2026, de la Consejera de Sanidad"))
    assert q["p"].startswith("Porque en el anuncio salía algo de lo que busco, pero no guardé")
    assert q["c"] == [{"s": "BOE, 22 de diciembre", "k": 0,
                       "t": "Orden 585/2026, de la Consejera de Sanidad"}]


def test_un_titulo_que_escribe_el_bot_no_se_cita():
    q = _por_que(_item("Comunidad de Madrid — Ficha Diplomado en Enfermería del Trabajo",
                       source="cm_ficha_enfermeria"))
    assert "«" not in q["p"] and q["c"] == []


def test_la_marca_de_version_no_sale_en_la_cita():
    q = _por_que(_item("Bolsa de Enfermería del Trabajo [snapshot a6e46f08cf]", source="codem"))
    assert q["c"][0]["t"] == "Bolsa de Enfermería del Trabajo"


def test_un_portal_de_un_solo_tema_se_explica_por_el_portal(con_perfil):
    """TodoELE publica «Teacher - Modern Foreign Languages»: la palabra no está (R14)."""
    con_perfil(motivos=(Motivo("está en TodoELE, que solo publica trabajo de español",
                               fuente="todoele", prueba=r"\bspanish\b"),))
    sin, con, propia = (_por_que(_item(t, source="todoele")) for t in (
        "Teacher - Modern Foreign Languages", "Instructor of Spanish", "Enfermero/a de Empresa"))
    assert sin["p"] == con["p"] == "Porque está en TodoELE, que solo publica trabajo de español."
    assert "m" not in sin["c"][0] and _marcado(con["c"][0]) == "Spanish"
    assert propia["p"] == "Porque dice «Enfermero/a de Empresa»."


def test_la_regla_nueva_solo_explica_lo_que_ya_estaba():
    """«Desde el 22 de diciembre miro también sin especialidad», en algo publicado ese día o
    que sí nombra la especialidad, no explica nada."""
    frase = "desde el 22 de diciembre miro también sin especialidad"
    assert frase in _por_que(_item(dia="2026-06-01", visto="2026-12-23"))["p"]
    assert frase not in _por_que(_item(dia="2026-12-22"))["p"]
    assert frase not in _por_que(_item("Una plaza de Enfermero/a de Empresa", dia="2026-06-01"))["p"]


def test_los_motivos_son_los_del_perfil_de_ahora(con_perfil):
    """Leídos al importar, docencia daría los de enfermería (R21, regla 7)."""
    con_perfil(motivos=(), strong_patterns=(r"geografia\s+e\s+historia",), weak_context_patterns=())
    q = _por_que(_item("Plaza de Enfermero/a y otra de Geografía e Historia"))
    assert q["p"] == "Porque dice «Geografía e Historia»."


def test_seguir_no_es_que_salga_en_dos_sitios_el_mismo_dia():
    comun = dict(titulo="Bolsa de Enfermería del Trabajo", source="codem", process_type="bolsa")
    hoy = [_item(url=f"https://x.es/{n}", dia="2026-12-22", **comun) for n in (1, 2)]
    assert _por_que(*hoy)["p"] == "Porque dice «Enfermería del Trabajo»."
    otro = _item(url="https://x.es/3", dia="2025-10-02", **comun)
    assert _por_que(otro, *hoy)["p"] == (
        "Porque sigo esta bolsa desde octubre de 2025: es de «Enfermería del Trabajo».")


# --- «Hoy…» y «Ahora…» --------------------------------------------------------

@pytest.mark.parametrize("fuente,titulo,antes,dicho", [
    # Dieciocho fuentes ponen la fecha de hoy si no la encuentran (R13).
    ("boe", "Una plaza", False, "ha salido en el BOE."),
    ("codem", "Una plaza", False, "la he visto por primera vez."),
    ("codem", "Una plaza [snapshot a6e46f08cf]", True, "ha cambiado su web."),
    ("codem", "Una plaza", True, "he visto algo nuevo."),
])
def test_solo_ha_salido_lo_de_un_boletin(fuente, titulo, antes, dicho):
    dia = date(2026, 12, 22)
    assert motivos._que_dia(_item(titulo, source=fuente), dia, antes)["t"][0] == dicho


@pytest.mark.parametrize("tramo,datos,sin_leer,solo,dicho", [
    ({"k": "si", "d": ["", "cuando quieras."]}, {}, "", "", "apúntate cuando quieras."),
    ({"k": "si", "d": ["", "hasta el 11 de enero."]}, {}, "están en una web que no puedo abrir", "",
     "lee las bases antes de apuntarte: están en una web que no puedo abrir."),
    ({"k": "si", "d": ["", "hasta el 11 de enero."]}, {"examen": [1]}, "", "", "apúntate."),
    ({"k": "nolose", "d": ["", "no he podido leer el anuncio."]}, {}, "", "",
     "ábrelo y mira si hay plazo."),
    ({"k": "nolose", "f": "2026-12-28", "d": ["", "pone hasta el 28 de diciembre, pero…"]}, {}, "",
     "", "ábrelo y mira si es para ti."),
    ({"k": "todavia", "d": ["", "falta que salga la convocatoria."]}, {}, "", "",
     "nada: falta que salga la convocatoria."),
    # «No dice hasta cuándo» no es una fecha.
    ({"k": "interna", "d": ["Solo si ya trabajas allí:", "no dice hasta cuándo."]}, {}, "", "",
     "solo si ya trabajas allí."),
    ({"k": "interna", "f": "2027-01-26", "d": ["Solo si ya eres funcionario de carrera,",
                                               "hasta mañana, 26 de enero (calculado)."]}, {}, "",
     "", "solo si ya eres funcionario de carrera: tienes hasta mañana."),
    ({"k": "no", "a": "Si te apuntaste:", "d": ["", "ya ha salido la lista."]}, {}, "", "",
     "nada, si no te apuntaste."),
    ({"k": "no", "a": "Si te apuntaste:", "d": ["", "acabó."]}, {}, "", "quien ya trabaja allí",
     "nada: era solo para quien ya trabaja allí."),
    ({"k": "no", "d": ["", "acabó."]}, {}, "", "", "nada: ya no se puede pedir."),
    ({"k": "info", "d": ["", "no hay nada que pedir."]}, {}, "", "", "nada: solo es información."),
])
def test_que_hay_que_hacer_ahora(tramo, datos, sin_leer, solo, dicho):
    frase = motivos.ahora(tramo, True, datos, sin_leer, solo)
    assert re.sub(r"^Ahora,? ", "", frase) == dicho


def test_una_oferta_no_tiene_bases_que_leer():
    t = {"k": "si", "d": ["", "hasta el 11 de enero."]}
    assert motivos.ahora(t, False, {}, "no se dice") == "Ahora apúntate, si te encaja."


# --- si algo falla, el panel sigue (R-008) ------------------------------------

def test_sin_explicacion_la_convocatoria_sigue_en_el_panel(monkeypatch):
    def rompe(*a, **k):
        raise ValueError("un dato raro")
    monkeypatch.setattr(motivos, "explica", rompe)
    p = _por_que_entero(_item())
    assert p["titulo"] and "porque" not in p


def _por_que_entero(item):
    item.extra = {}
    return procesos.montar([item])


# --- leer una vez cada anuncio ------------------------------------------------

def _guardados(base, *items):
    for i in items:
        base.save(i)
    return {i.id_hash: c for i in items for c in [base.get_citas().get(i.id_hash)]}


def test_cada_anuncio_vivo_se_lee_una_vez(base, monkeypatch):
    """También los de antes de guardar las citas; lo cerrado y las demás fuentes, no."""
    vivo, viejo, otra = (_item(url="https://x.es/vivo"),
                         _item("Una bolsa de Enfermero/a", url="https://x.es/viejo", dia="2020-01-07"),
                         _item(url="https://x.es/codem", source="codem"))
    _guardados(base, vivo, viejo, otra)
    abiertos = []
    monkeypatch.setattr(bases, "abrir", lambda url: abiertos.append(url) or
                        "<p>Una plaza de Enfermero/a del Trabajo.</p>".encode())
    assert leer_bases.anuncios(base, date(2026, 12, 24)) == 1
    assert leer_bases.anuncios(base, date(2026, 12, 24)) == 0
    assert abiertos == ["https://x.es/vivo"]
    assert [_marcado(c) for c in base.get_citas()[vivo.id_hash]] == ["Enfermero/a del Trabajo"]


def test_si_un_boletin_no_contesta_se_deja_para_otro_dia(base, monkeypatch):
    """El BOCM no contesta muchos días a GitHub: insistir con veinte eran veinte minutos."""
    items = [_item(f"Una plaza de Enfermero/a, {n}", url=f"https://x.es/{f}{n}", source=f)
             for f in ("bocm", "boe") for n in (1, 2)]
    _guardados(base, *items)
    pedidos = []

    def abre(url):
        pedidos.append(url)
        if "bocm" in url:
            raise requests.ConnectionError("no contesta")
        return b"<p>Nada</p>"
    monkeypatch.setattr(bases, "abrir", abre)
    assert leer_bases.anuncios(base, date(2026, 12, 24)) == 2
    assert sum("bocm" in u for u in pedidos) == 1
    assert set(base.get_citas()) == {i.id_hash for i in items if i.source == "boe"}


def test_un_anuncio_que_ya_no_esta_no_se_vuelve_a_pedir(base, monkeypatch):
    item = _item()
    _guardados(base, item)

    def rechaza(url):
        raise bases.Rechazo("404")
    monkeypatch.setattr(bases, "abrir", rechaza)
    leer_bases.anuncios(base, date(2026, 12, 24))
    assert [_marcado(c) for c in base.get_citas()[item.id_hash]] == ["plaza de Enfermero/a"]


def test_contar_el_plazo_no_borra_las_citas(base):
    """Las subvenciones se vuelven a contar cada día."""
    item = _item()
    base.save(item)
    base.guardar_citas(item.id_hash, [{"k": 0, "t": "plaza", "m": [0, 5]}])
    base.guardar_porque(item.id_hash, {"leido": True})
    (grupo,) = procesos.cargar(base)
    assert grupo[0].extra["citas"] == [{"k": 0, "t": "plaza", "m": [0, 5]}]


def test_nada_de_quien_recibe_los_avisos(base):
    """La base y el panel son públicos (R24): solo trozos de textos públicos."""
    p = _por_que_entero(_item())
    assert set(p["porque"]) == {"p", "h", "c"}
    assert all(set(c) <= {"s", "k", "t", "m"} for c in p["porque"]["c"])
    columnas = [r[1] for r in base._conn.execute("PRAGMA table_info(citas)")]
    assert columnas == ["id_hash", "datos"]
