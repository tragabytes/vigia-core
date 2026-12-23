"""La primera línea de cada aviso (spec 006), con avisos y anuncios de verdad.

`datos/avisos_enfermeria.json` son los 19 avisos que llegaron a enfermería entre
el 1/9 y el 23/12/2026, con toda la historia de sus procesos. Lo que impide cada
test es un fallo que ya ocurrió: un verde que no se podía pedir (Las Rozas) y una
plaza abierta que salió como «ningún plazo abierto» (San Fernando de Henares).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from vigia import enricher, mensaje_claro, notifier, porque, procesos
from vigia.extractor import extract
from vigia.sources import las_rozas
from vigia.sources.base import RawItem
from vigia.storage import Item, Storage

DATOS = Path(__file__).parent / "datos"
HOY = date(2026, 12, 23)


def _texto(nombre):
    return (DATOS / nombre).read_text(encoding="utf-8")


def _item(titulo="Una plaza", url="https://x.es/1", dia="2026-12-01", source="boe", **kw):
    return Item(source=source, url=url, titulo=titulo, fecha=date.fromisoformat(dia),
                categoria=kw.pop("categoria", "oposicion"),
                first_seen_at=datetime.fromisoformat(dia + "T09:00:00"), **kw)


@pytest.fixture(scope="module")
def reales():
    crudo = json.loads(_texto("avisos_enfermeria.json"))
    items = [Item(**{**c, "fecha": date.fromisoformat(c["fecha"]),
                     "first_seen_at": datetime.fromisoformat(c["first_seen_at"])})
             for c in crudo["items"]]
    # El nombre corto sí; lo que opinó la IA se escribió después y no vale aquí.
    nombres = {k: {c: f.get(c) for c in ("titulo", "corto", "quien")}
               for k, f in crudo["fichas"].items()}
    return items, nombres


@pytest.fixture
def panel(monkeypatch, tmp_path):
    """Como en la vuelta diaria: el mensaje lee los procesos que ha escrito el panel."""
    monkeypatch.setattr(mensaje_claro, "PROCESOS", {})
    monkeypatch.setattr(mensaje_claro, "EN_PANEL", set())

    def pon(items, fichas=None):
        ps = [procesos.montar(g, (fichas or {}).get(g[0].id_hash)) for g in procesos.juntar(items)]
        (tmp_path / "procesos.json").write_text(json.dumps(ps), encoding="utf-8")
        (tmp_path / "cerrados.json").write_text("[]", encoding="utf-8")
        mensaje_claro.leer_panel(tmp_path)
        return ps
    return pon


@pytest.fixture
def base(tmp_path):
    s = Storage(tmp_path / "seen.db")
    yield s
    s.close()


def _primeras(items, hoy):
    """La primera línea de cada aviso del mensaje, sin etiquetas."""
    return [re.sub(r"<[^>]+>", "", b[0]) for b in mensaje_claro.bloques(items, hoy)]


# --- los 19 avisos --------------------------------------------------------

NO = "⚪️ Ya no puedes apuntarte: "
AVISOS = [  # día en que llegó, sus avisos y lo que tendría que haber dicho
    ("2026-09-01", "16bab3e041", NO + "la selección ya ha terminado."),
    ("2026-09-04", "8db6e005f4", NO + "la selección ya ha terminado."),
    ("2026-09-07", "28b4d8d93f", NO + "la selección ya ha terminado."),
    ("2026-09-17", "f366d21df3 a40cdac0fa", NO + "la selección ya ha terminado."),
    ("2026-09-22", "4333dbe143", NO + "la selección ya ha terminado."),
    ("2026-10-14", "bad2827fca 899090c859 f63ccbf46d",
     "⚪️ Solo para aprobados, hasta el 28 de octubre."),
    ("2026-10-15", "074ac9838a fc61d9e3db", "⚪️ Solo para aprobados, hasta el 28 de octubre."),
    ("2026-10-29", "eef14f2420", NO + "la selección ya ha terminado."),
    ("2026-11-11", "3dc2f9a3f9", "🟢 Puedes apuntarte hasta el 1 de diciembre (calculado)."),
    ("2026-11-13", "0210a1fafe f9ac846900", NO + "la selección ya ha terminado."),
    ("2026-11-16", "be683da64e", "🟢 Puedes apuntarte hasta el 15 de diciembre (calculado)."),
    ("2026-11-16", "c3fe61463f", NO + "la selección ya ha terminado."),
    ("2026-12-12", "c9d1134ca7 beca55557a 09863be3a7",
     "⚪️ Solo para aprobados, hasta el 28 de diciembre."),
    ("2026-12-15", "962c9019c8", "⚪️ Solo para aprobados, hasta el 28 de diciembre."),
    ("2026-12-21", "20110007d2", "🟢 Puedes apuntarte hasta el 21 de enero (calculado)."),
    ("2026-12-22", "421ce91cf1", NO + "la selección ya ha terminado."),
    ("2026-12-22", "507cf1d5fb", NO + "acabó el 28 de abril de 2026."),
    ("2026-12-22", "bfb0d7c739", "🟢 Puedes apuntarte hasta el 11 de enero (calculado)."),
    ("2026-12-23", "caff9bb224", NO + "acabó el 25 de marzo de 2025."),
]


def _detalles():
    return las_rozas._detalles(BeautifulSoup(_texto("las_rozas.html"), "lxml"))


def _comprobado(item):
    """Lo que el programa ve por su cuenta en los dos avisos que fallaron."""
    visto = {
        "bfb0d7c739": lambda: porque.marcas(item, _texto("bocm_san_fernando.txt")),
        "caff9bb224": lambda: _detalles()["PI-03/2024"],
    }.get(item.id_hash[:10], dict)()
    return _con(item, visto)


def _con(item, visto):
    """Como queda un aviso al leerlo de la base: lo comprobado y su plazo."""
    item.extra = {"porque": visto}
    if visto.get("pide"):
        item.deadline_inscripcion = visto["pide"]
        item.deadline_estimated = bool(visto.get("calculada"))
    return item


@pytest.mark.parametrize("dia,ids,linea", AVISOS, ids=[f"{d} {i[:10]}" for d, i, _ in AVISOS])
def test_los_19_avisos_rehechos(reales, panel, dia, ids, linea):
    """Con lo que se sabía ese día: 4 en verde, los 4 que se podían pedir."""
    items, nombres = reales
    del_dia = [_comprobado(i) for i in items if i.id_hash[:10] in ids.split()]
    assert len(del_dia) == len(ids.split())
    cuando = max(i.first_seen_at for i in del_dia)
    panel([i for i in items if i.first_seen_at <= cuando], nombres)
    texto = "\n".join(l for b in mensaje_claro.bloques(del_dia, date.fromisoformat(dia)) for l in b)
    assert re.sub(r"<[^>]+>", "", texto).startswith(linea)
    # No manda hacer nada sin decir para quién es (en verde es para cualquiera).
    accion = re.search(r"🎯 (.*)", texto)
    assert not accion or linea.startswith("🟢") or accion.group(1).startswith("Si ")


def test_lo_que_hay_que_hacer_no_contradice_a_la_primera_linea(reales, panel):
    """El 12/12 un aviso decía «hasta aprox. 25/12» (contado por la IA) y otro del
    mismo día, «entre el 14 y el 28 de diciembre». El 29/10 mandaba elegir plaza
    «entre el 15 y el 28 de octubre»."""
    items, nombres = reales
    del_dia = [_comprobado(i) for i in items
               if i.id_hash[:10] in ("c9d1134ca7", "beca55557a", "09863be3a7")]
    panel([i for i in items if i.first_seen_at <= max(d.first_seen_at for d in del_dia)], nombres)
    texto = "\n".join(l for b in mensaje_claro.bloques(del_dia, date(2026, 12, 12)) for l in b)
    assert "28 de diciembre de 2026" in texto and "25/12" not in texto

    assert not porque.cuadra("Elegir plaza entre el 15 y el 28 de octubre de 2026.", set(), "2026-10-29")
    assert porque.cuadra("Elegir plaza entre el 15 y el 28 de octubre de 2026.", set(), "2026-10-28")
    assert porque.cuadra("Solicitar antes del 30/01/2027 (inicio 01/08/2027).", {"2027-01-30"}, "2026-12-23")
    assert porque.cuadra("Presentar la solicitud en la sede.", {"2027-01-30"}, "2026-12-23")


# --- lo que se lee en cada anuncio ------------------------------------------

GETAFE = "Ofertas de empleo. Bases de la convocatoria de una plaza de enfermero del trabajo"
VISITANTES = ("Extracto de la Resolución por la que se convocan plazas para profesorado "
              "visitante español en Estados Unidos, Canadá, Alemania y China")
ERROR_TES = ("A required part of this site couldn’t load. This may be due to a browser extension, "
             "network issues, or browser settings. Please check your connection, disable any ad "
             "blockers, or try using a different browser.")


@pytest.mark.parametrize("fichero,titulo,fuente,dia,espera", [
    # Contados por el programa, sin que conteste la IA.
    ("bocm_san_fernando.txt", "San Fernando de Henares. Ofertas de empleo. Proceso selectivo",
     "bocm", "2026-12-22", {"leido": True, "pide": "2027-01-11", "calculada": True}),
    ("boe_egoa.txt", "Proceso selectivo para ingreso en la Escala de Gestión de Organismos Autónomos",
     "boe", "2026-12-21", {"leido": True, "pide": "2027-01-21", "calculada": True}),
    ("boe_visitantes.txt", VISITANTES, "boe", "2026-12-02",
     {"leido": True, "pide": "2026-12-24", "calculada": True}),
    ("boe_getafe.txt", "Ayuntamiento de Getafe, convocatoria para proveer una plaza",
     "boe", "2026-11-11", {"leido": True, "pide": "2026-12-01", "calculada": True}),
    # Las bases salieron en octubre y el plazo no se abrió hasta noviembre.
    ("bocm_getafe.txt", GETAFE, "bocm", "2026-10-22", {"leido": True, "espera": "nada"}),
])
def test_lo_que_dice_cada_anuncio(fichero, titulo, fuente, dia, espera):
    assert porque.marcas(_item(titulo, source=fuente, dia=dia), _texto(fichero)) == espera


def test_que_la_web_conteste_no_es_haber_leido_el_anuncio():
    """TES contestaba con esta página de error y la IA resumía el título."""
    titulo = "Secondary spanish teacher united arab emirates"
    assert porque.marcas(_item(titulo, source="tes"), ERROR_TES) == {}
    # Larga, pero sin nombrar el puesto: una comprobación anti-robots.
    assert not porque.se_ha_leido(titulo, ERROR_TES * 6)
    assert porque.se_ha_leido(titulo, "We need a Spanish teacher for secondary in the Emirates. " * 12)
    contestada = _item(titulo, source="tes", enriched_version=6, fase="convocatoria",
                       summary="Profesor/a de español en secundaria, Emiratos Árabes Unidos.",
                       extra={"paginas": [("https://x.es/1", ERROR_TES)]})
    enricher._apuntar(contestada)
    assert contestada.extra["porque"] == {"leido": False} and not porque.leido(contestada)


@pytest.mark.parametrize("resumen,leido", [
    # De las 54 ofertas de TES sin fecha, la IA no leyó ninguna; 18 salían en verde
    # porque lo confesaba con otras palabras.
    ("Spanish teacher, Myanmar. Texto de la web no cargó: sin detalles de centro.", False),
    ("Oferta en TES. Solo título y enlace disponibles.", False),
    ("Oferta TES en Kent. Solo se conoce el título; la página no carga.", False),
    ("Vacante en Londres. Sin detalles de salario por fallo de carga de la página.", False),
    ("Colegio de India. TES no permite leer el cuerpo de la oferta.", False),
    ("Oferta en Polonia. El extracto no muestra detalles: centro ni plazo.", False),
    ("Colegio de Hungría. Sin datos de plazo ni salario en el extracto recibido.", False),
    ("Incorporación agosto 2027. Página no legible; sin plazas ni fechas.", False),
    ("Oferta en Madrid. Sin datos de plazas, tasas ni plazo disponibles.", False),
    ("Extracto de la Resolución que convoca 12 plazas. No consta la tasa.", True),
    ("Instructor, Spanish. Tiempo completo, 9 meses. No indica salario.", True),
])
def test_lo_que_se_resumio_antes_de_apuntarlo_el_programa(resumen, leido):
    assert porque.leido(_item(summary=resumen, enriched_version=6, fase="convocatoria")) == leido


def test_un_plazo_de_otro_tramite_no_es_para_apuntarse():
    """La página de la Comunidad habla del plazo de elegir plaza."""
    aprobados = _item("Enfermero/a Especialista", source="cm_ficha_enfermeria",
                      fase="propuesta_nombramiento", deadline_inscripcion="2026-12-28")
    assert "pide" not in porque.marcas(aprobados, _texto("sede_comunidad.txt"))


def test_las_rozas_lee_el_plazo_y_el_turno_de_cada_proceso():
    """La fila del listado dice «Publicación listado provisional»; el plazo y que es
    solo para personal de la casa están en la tabla de detalle."""
    d = {k: {x: y for x, y in v.items() if x != "leido"} for k, v in _detalles().items()}
    assert d == {
        "PI-03/2024": {"interna": True, "pide": "2025-03-25"},
        "LI-01/2024": {"pide": "2027-01-20"},
        "LI-02/2021": {"pide": "2023-07-14"},
        "LI-12/2026": {"espera": "boe"},
        "LI-02/2026": {},             # es el plazo de subsanar una lista
        "LI-04/2025-exp24789": {},    # sin año
    }


def test_las_rozas_pasa_lo_leido_al_aviso_sin_tocar_su_fecha(monkeypatch):
    """Con la fecha del detalle quedaría fuera de los días que se miran y no saldría."""
    class Pagina:
        text = _texto("las_rozas.html")
        content = text.encode("utf-8")
        status_code = 200
        encoding = apparent_encoding = "utf-8"

        def raise_for_status(self):
            pass
    monkeypatch.setattr(las_rozas.requests, "get", lambda *a, **k: Pagina())
    (due,) = [r for r in las_rozas.LasRozasSource().fetch(date(2026, 12, 20))
              if r.url.endswith("PI-03/2024")]
    assert due.date >= date(2026, 12, 20)
    assert extract(due).extra["porque"] == {"leido": True, "interna": True, "pide": "2025-03-25"}


def test_las_rozas_no_se_vigila_como_si_fuera_una_pagina_por_plaza():
    """Su dirección es el listado entero: saltaría con el cambio de cualquier otra."""
    from vigia.watchers.detail_watcher import EXCLUDED_SOURCES
    assert "las_rozas" in EXCLUDED_SOURCES


# --- sin la IA ---------------------------------------------------------------

def _san_fernando(**kw):
    return _item("– San Fernando de Henares. Ofertas de empleo. Proceso selectivo",
                 "https://www.bocm.es/bocm-20261222-84", "2026-12-22", "bocm", **kw)


def test_contar_un_plazo_no_espera_a_la_ia(base, monkeypatch):
    """El 22/12/2026 la IA no tenía saldo y nadie contó los veinte días."""
    pedidas = []
    monkeypatch.setattr(enricher, "_fetch_body_full",
                        lambda url: pedidas.append(url) or _texto("bocm_san_fernando.txt"))
    base.save(_san_fernando())
    assert enricher.contar_plazos(base, HOY) == 1
    ((p,), _) = procesos.procesos(base, HOY)
    assert " ".join(p["dice"][0]["d"]) == "Puedes apuntarte hasta el 11 de enero (calculado)."
    assert [r.deadline_inscripcion for r in base.iter_items_with_open_deadline(HOY)] == ["2027-01-11"]


def test_un_anuncio_sin_plazo_no_se_descarga_cada_dia(base, monkeypatch):
    pedidas = []
    monkeypatch.setattr(enricher, "_fetch_body_full",
                        lambda url: pedidas.append(url) or _texto("bocm_getafe.txt"))
    base.save(_item(GETAFE, source="bocm", dia="2026-12-20"))
    enricher.contar_plazos(base, HOY)
    enricher.contar_plazos(base, HOY)
    assert len(pedidas) == 1
    ((p,), _) = procesos.procesos(base, HOY)
    assert procesos.estado(p, HOY) == "venir"


def test_si_no_se_puede_abrir_no_lo_sabe_y_lo_intenta_otro_dia(base, monkeypatch):
    base.save(_san_fernando())
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: "")
    assert enricher.contar_plazos(base, HOY) == 0
    ((p,), _) = procesos.procesos(base, HOY)
    assert procesos.estado(p, HOY) == "nolose"
    assert " ".join(p["dice"][0]["d"]) == "No lo sé seguro: no he podido leer el anuncio."
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: _texto("bocm_san_fernando.txt"))
    assert enricher.contar_plazos(base, HOY) == 1


def test_la_ia_no_borra_un_plazo_ya_comprobado(base, monkeypatch):
    """Vuelve la IA al día siguiente, no puede abrir la página y contesta sin fecha."""
    item = _san_fernando()
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True, "pide": "2027-01-11", "calculada": True})
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: "")

    def contesta(items):
        for i in items:
            i.enriched_version, i.fase, i.is_relevant = 6, "convocatoria", True
        return items
    monkeypatch.setattr(enricher, "enrich", contesta)
    enricher.enrich_pending(base)
    assert next(iter(base.iter_full_items())).deadline_inscripcion == "2027-01-11"


def test_lo_que_abre_la_ia_cuenta_como_leido_pero_no_da_el_plazo():
    """Abre también otras páginas, y su plazo puede ser de otra convocatoria."""
    item = _san_fernando()
    otra = "https://www.bocm.es/otra"
    item.extra = {"paginas": [(otra, _texto("bocm_san_fernando.txt"))]}
    enricher._apuntar(item)
    assert item.extra["porque"] == {"leido": True}
    item.extra = {"paginas": [(item.url, _texto("bocm_san_fernando.txt"))]}
    enricher._apuntar(item)
    assert item.extra["porque"]["pide"] == "2027-01-11"


def test_lo_ya_leido_no_deja_de_estarlo(base, monkeypatch):
    """Otro día la página no se abre y la IA contesta igual."""
    item = _san_fernando()
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True})

    def contesta(items):
        for i in items:
            i.enriched_version, i.fase, i.is_relevant = 6, "convocatoria", True
            enricher._apuntar(i)
        return items
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: "")
    monkeypatch.setattr(enricher, "enrich", contesta)
    enricher.enrich_pending(base)
    assert base.get_porques()[item.id_hash] == {"leido": True}


# --- la regla -----------------------------------------------------------------

def _hechos(**kw):
    return porque.Hechos(**{"movido": "2026-12-01", "vive": "2027-12-01", **kw})


def _dice(h, dia="2026-12-23"):
    t = porque.tramo(porque.calendario(h), date.fromisoformat(dia))
    return t["k"], " ".join(t["d"])


@pytest.mark.parametrize("hechos,clase,frase", [
    # La IA sola no basta para un «no».
    (dict(fase="convocatoria", la_ia_dice_no=True), "nolose", "No lo sé seguro: el anuncio no lo deja claro."),
    (dict(fase="convocatoria", pide="2027-01-10", la_ia_dice_no=True), "nolose",
     "No lo sé seguro: pone hasta el 10 de enero, pero puede que no sea para apuntarse."),
    # ...y si el plazo lo ha visto el programa en el anuncio, tampoco para dudar.
    (dict(fase="convocatoria", pide="2027-01-10", la_ia_dice_no=True, comprobada=True), "si",
     "Puedes apuntarte hasta el 10 de enero."),
    # Un «no» de antes no vale si lo último no lo ha leído nadie.
    (dict(fase="calificacion", sin_leer=True), "nolose",
     "No lo sé seguro: hay un anuncio nuevo y no he podido leerlo."),
    (dict(fase="examen"), "no", "Ya no puedes apuntarte: van por el examen."),
    (dict(fase="examen", tramite="2026-12-28"), "dentro", "Solo para quien se examina, hasta el 28 de diciembre."),
    (dict(tramite="2026-12-28"), "nolose",
     "No lo sé seguro: pone hasta el 28 de diciembre, pero no deja claro para quién."),
    (dict(fase="convocatoria", interna=True, pide="2027-01-22", calculada=True), "interna",
     "Solo si ya trabajas allí: promoción interna, hasta el 22 de enero (calculado)."),
    (dict(fase="convocatoria", interna=True, pide="2025-03-25"), "no",
     "Ya no puedes apuntarte: acabó el 25 de marzo de 2025."),
    (dict(fase="convocatoria", espera="boe"), "todavia",
     "Todavía no puedes apuntarte: el plazo se abre cuando salga en el BOE."),
    (dict(fase="convocatoria"), "si", "Puedes apuntarte: no dice hasta cuándo."),
    (dict(fase="convocatoria", movido="2026-10-01"), "no",
     "Seguramente ya no puedes apuntarte: es del 1 de octubre de 2026."),
    (dict(siempre=True), "si", "Puedes apuntarte cuando quieras."),
    (dict(fase="otro"), "info", "Solo es información: no hay nada que pedir."),
    # Que la IA no diga en qué fase va no es decir que no hay nada que pedir.
    (dict(), "nolose", "No lo sé seguro: el anuncio no lo deja claro."),
    (dict(fase="convocatoria", publico=False, cerrada=True, pide="2027-01-10"), "no",
     "Ya no puedes apuntarte: la oferta está cerrada."),
    (dict(fase="convocatoria", leido=False), "nolose", "No lo sé seguro: no he podido leer el anuncio."),
    # Tan vieja que da igual no haberla leído: el panel de enfermería iba a abrir todo
    # 2027 con una oferta de epreselec de noviembre que nadie puede leer.
    (dict(fase="convocatoria", leido=False, movido="2026-10-01"), "no",
     "Seguramente ya no puedes apuntarte: es del 1 de octubre de 2026."),
    (dict(fase="convocatoria", leido=False, publico=False, movido="2026-10-01", vive="2026-10-01"),
     "no", "Seguramente ya no puedes apuntarte: es del 1 de octubre de 2026."),
    # Un portal solo enseña las que siguen abiertas: TES, una del 6 de octubre vista el 22/12.
    (dict(fase="convocatoria", leido=False, publico=False, movido="2026-10-06", vive="2026-10-06",
          visto="2026-12-22"), "nolose", "No lo sé seguro: no he podido leer el anuncio."),
    # Un documento viejo que se encuentra hoy sigue siendo viejo.
    (dict(fase="convocatoria", movido="2020-09-03", visto="2026-12-22"), "no",
     "Seguramente ya no puedes apuntarte: es del 3 de septiembre de 2020."),
])
def test_que_se_dice(hechos, clase, frase):
    assert _dice(_hechos(**hechos)) == (clase, frase)


def test_los_ultimos_dias_se_cuentan_y_el_anio_solo_si_confunde():
    h = _hechos(fase="convocatoria", pide="2027-01-10")
    assert [_dice(h, d)[1] for d in ("2027-01-08", "2027-01-09", "2027-01-10", "2027-01-11")] == [
        "Puedes apuntarte hasta el 10 de enero.",
        "Puedes apuntarte hasta mañana, 10 de enero.",
        "Puedes apuntarte hasta hoy, 10 de enero.",
        "Ya no puedes apuntarte: acabó el 10 de enero de 2027."]
    lejos = _hechos(fase="convocatoria", pide="2027-12-10")
    assert _dice(lejos)[1] == "Puedes apuntarte hasta el 10 de diciembre de 2027."


def test_una_fecha_contada_no_se_cierra_al_dia_siguiente():
    """Profesores visitantes: contados salen el 24/12, y el Ministerio cierra el 28
    porque el 7 fue festivo en Madrid. Solo se cuentan los festivos nacionales."""
    contada = dict(fase="convocatoria", movido="2026-12-02", pide="2026-12-24", calculada=True)
    duda = ("nolose", "No lo sé seguro: acabó el 24 de diciembre (calculado), "
                      "pero un festivo puede haberlo alargado.")
    ya_no = ("no", "Ya no puedes apuntarte: acabó hacia el 24 de diciembre de 2026.")
    assert [_dice(_hechos(**contada), d) for d in (
        "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-31", "2027-01-01")] == [
        ("si", "Puedes apuntarte hasta hoy, 24 de diciembre (calculado)."), duda, duda, duda, ya_no]
    # Si ya van por otra fase, o no era para ella, no hay duda que valga.
    for mas in (dict(fase="admitidos_provisional"), dict(interna=True)):
        assert _dice(_hechos(**{**contada, **mas}), "2026-12-25") == ya_no
    # Una fecha escrita es la que es.
    assert _dice(_hechos(**{**contada, "calculada": False}), "2026-12-25") == (
        "no", "Ya no puedes apuntarte: acabó el 24 de diciembre de 2026.")


@pytest.mark.parametrize("h", [
    _hechos(fase="convocatoria", pide="2027-01-10"),
    _hechos(fase="convocatoria", pide="2026-12-24", calculada=True),
    _hechos(publico=False, fase="convocatoria", pide="2026-12-24", calculada=True, vive="2026-12-24"),
    _hechos(fase="convocatoria", vive="2027-02-01"),
    _hechos(fase="examen", pide="2026-12-10", tramite="2026-12-28", vive="2027-01-15"),
    _hechos(fase="convocatoria", espera="nada", vive="2027-03-31"),
    _hechos(publico=False, fase="convocatoria", leido=False, vive="2026-12-01"),
    _hechos(publico=False, fase="convocatoria", leido=False, movido="2026-10-06",
            vive="2026-10-06", visto="2026-12-22"),
    _hechos(fase="calificacion", sin_leer=True, vive="2027-01-15"),
])
def test_el_calendario_dice_cada_dia_lo_que_toca(h):
    """El teléfono solo elige el tramo: ningún día puede quedar mal cortado."""
    dice = porque.calendario(h)
    for n in range(400):
        dia = date(2026, 12, 1) + timedelta(days=n)
        t = {k: v for k, v in porque.tramo(dice, dia).items() if k != "h"}
        assert t == porque._dice(h, dia.isoformat()), dia
        # Lo cerrado tiene respuesta: nunca «no lo sé».
        assert (t["e"], t["k"]) != ("cerrada", "nolose")


def test_interna_no_es_mixta():
    """«Promoción interna y libre» es para cualquiera."""
    assert porque.es_interna(_item(summary="Promoción interna al Cuerpo de Catedráticos (0511)."))
    assert porque.es_interna(_item(summary="Solo promoción interna. 2 plazas."))
    assert not porque.es_interna(_item(summary="Promoción interna y turno libre, 3 plazas."))
    assert not porque.es_interna(_item(summary="Turno libre y promoción interna, 3 plazas."))


# --- de los avisos al veredicto ----------------------------------------------

def test_vuelven_a_convocar_sin_fecha():
    """La fecha del año pasado no dice nada de la nueva."""
    vieja = _item(dia="2025-12-01", fase="convocatoria", deadline_inscripcion="2025-12-20",
                  enriched_version=6, titulo="Bolsa de enfermería del trabajo")
    nueva = _item(dia="2026-12-20", fase="convocatoria", enriched_version=6,
                  titulo="Bolsa de enfermería del trabajo", url="https://x.es/1#2")
    p = procesos.montar([vieja, nueva])
    assert " ".join(porque.tramo(p["dice"], HOY)["d"]) == "Puedes apuntarte: no dice hasta cuándo."


def test_una_oferta_cerrada_por_su_web_no_se_ofrece(base):
    """La IA la daba por abierta hasta el 26/12; su página, por cerrada."""
    oferta = _item("Docente de Geografía e Historia [snapshot 9bb39af806]", source="colegios_es",
                   process_type="privada", fase="convocatoria", enriched_version=6,
                   deadline_inscripcion="2026-12-26", dia="2026-12-10", is_relevant=True,
                   raw_text="Docente de Geografía e Historia. Esta oferta de empleo está cerrada.")
    base.save(oferta)
    base.update_enrichment(oferta)
    (grupo,) = procesos.cargar(base)
    p = procesos.montar(grupo, {"caducado": True})
    assert " ".join(p["dice"][0]["d"]) == "Ya no puedes apuntarte: la oferta está cerrada."


def test_una_oferta_vieja_que_sigue_en_su_portal_no_se_da_por_cerrada():
    oferta = _item("Teacher of MFL (Spanish and French)", source="tes", process_type="ele",
                   dia="2026-10-06", fase="convocatoria", enriched_version=6,
                   extra={"porque": {"leido": False}})
    oferta.first_seen_at = datetime(2026, 12, 22, 9)
    p = procesos.montar([oferta])
    assert [procesos.estado(p, d) for d in (HOY, date(2027, 2, 5), date(2027, 2, 6))] == [
        "nolose", "nolose", "cerrada"]


def test_lo_ultimo_sin_leer_no_deja_en_pie_el_no_de_antes():
    """Salen las notas, y después algo que la IA no ha podido resumir."""
    notas = _item(dia="2026-11-01", fase="calificacion", enriched_version=6)
    nuevo = _item(dia="2026-12-20", url="https://x.es/1#2")
    assert procesos.estado(procesos.montar([notas]), HOY) == "marcha"
    p = procesos.montar([notas, nuevo])
    assert " ".join(p["dice"][0]["d"]) == "No lo sé seguro: hay un anuncio nuevo y no he podido leerlo."


# --- el mensaje ----------------------------------------------------------------

def _la_de_las_rozas():
    return _con(_item("Diplomado Universitario de Enfermería (DUE)", "https://r.es/c#PI-03/2024",
                      "2026-12-23", "las_rozas", fase="admitidos_provisional", enriched_version=6,
                      next_action="Comprobar la lista y presentar alegaciones."),
                _detalles()["PI-03/2024"])


def test_lo_ya_cerrado_va_en_una_linea_al_final(panel):
    cerrada, abierta = _la_de_las_rozas(), _item(
        "Una plaza abierta", "https://x.es/2", "2026-12-23", fase="convocatoria",
        enriched_version=6, deadline_inscripcion="2027-01-10")
    panel([cerrada, abierta])
    bloques = mensaje_claro.bloques([cerrada, abierta], HOY)
    assert bloques[0][0] == "🟢 <b>Puedes apuntarte</b> hasta el 10 de enero."
    assert len(bloques) == 2 and len(bloques[1]) == 1
    assert bloques[1][0].startswith("⚪️ <b>Ya no puedes apuntarte:</b> acabó el 25 de marzo de 2025. <a href=")
    assert "alegaciones" not in bloques[1][0]


def test_primero_lo_que_se_puede_pedir_aunque_cierre_despues(panel):
    dentro = _item("Notas de la oposición", "https://x.es/3", "2026-12-23", fase="calificacion",
                   enriched_version=6, deadline_inscripcion="2026-12-24")
    sin_leer = _item("Una plaza sin leer", "https://x.es/4", "2026-12-23")
    abierta = _item("Una plaza abierta", "https://x.es/2", "2026-12-23", fase="convocatoria",
                    enriched_version=6, deadline_inscripcion="2027-01-10")
    panel([dentro, sin_leer, abierta])
    assert [l[:12] for l in _primeras([dentro, sin_leer, abierta], HOY)] == [
        "🟢 Puedes apu", "🟡 No lo sé s", "⚪️ Solo para"]


def test_dos_enlaces_no_se_llaman_igual(panel):
    """San Patricio, 22/12/2026: «Portal del colegio · Portal del colegio»."""
    dos = [_item(url=f"https://x.es/1#{n}", fase="convocatoria", enriched_version=6)
           for n in (1, 2)]
    panel(dos)
    (aviso,) = mensaje_claro.bloques(dos, HOY)
    assert re.sub("<[^>]+>", "", aviso[-1]) == "🔗 BOE · BOE (2) · Ver en el panel"


def test_el_enlace_del_panel_no_llega_solo():
    """Docencia, 19/12/2026: un segundo mensaje que solo decía «Panel completo»."""
    avisos = "\n\n".join(f"aviso {n} " + "x" * 500 for n in range(8))
    trozos = notifier._split(avisos + "\n\n\n🛰️ Panel completo: https://x.es/")
    assert len(trozos) == 2 and trozos[1].startswith("aviso 7") and "Panel" in trozos[1]


def test_si_es_lo_unico_del_dia_llega_sin_sonido(panel, monkeypatch):
    cerrada = _la_de_las_rozas()
    abierta = _item("Una plaza abierta", "https://x.es/2", "2026-12-23", fase="convocatoria",
                    enriched_version=6, deadline_inscripcion="2027-01-10")
    panel([cerrada, abierta])
    enviado = []

    class Bien:
        ok, status_code = True, 200
    monkeypatch.setattr(notifier, "TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(notifier, "TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(notifier.requests, "post", lambda url, json, **k: enviado.append(json) or Bien())
    notifier.send([cerrada], [], HOY)
    notifier.send([cerrada, abierta], [], HOY)
    assert [m.get("disable_notification", False) for m in enviado] == [True, False]


def test_el_chat_y_el_panel_dicen_lo_mismo_hoy_y_60_dias(reales, panel):
    """El 15/12/2026 Telegram mandaba elegir plaza y el panel decía otra cosa."""
    items, nombres = reales
    ps = panel([_comprobado(i) for i in items], nombres)
    por_id = {i: p for p in ps for i in p["ids"]}
    ultimos = [max((i for i in items if i.id_hash[:10] in p["ids"]), key=lambda i: i.first_seen_at)
               for p in ps]
    for n in range(61):
        hoy = HOY + timedelta(days=n)
        for item in ultimos:
            p = por_id[item.id_hash[:10]]
            en_panel = next(t for t in p["dice"] if t.get("h", "9999") >= hoy.isoformat())
            (linea,) = _primeras([item], hoy)
            assert " ".join(en_panel["d"]) in linea, (hoy, p["titulo"])


def test_panel_js_solo_elige_el_tramo_del_dia(reales, panel, tmp_path):
    """Quién puede pedirla se decidía dos veces, en Python y en el teléfono, y había
    que acordarse de cambiar las dos."""
    js = (Path(procesos.__file__).parent / "panel" / "panel.js").read_text(encoding="utf-8")
    assert re.findall(r"(\S+) [<>]=? HOY\b", js) == ["t.h"]  # no compara nada más con hoy
    node = shutil.which("node")
    if not node:
        pytest.skip("sin node no se puede ejecutar el panel")
    items, nombres = reales
    ps = panel([_comprobado(i) for i in items], nombres)
    dias = [HOY + timedelta(days=n) for n in range(61)]
    (elige,) = re.findall(r"^const tramo = .*", js, re.M)
    guion = tmp_path / "elige.js"
    guion.write_text(f"""let HOY; {elige}
const ps = {json.dumps([{"dice": p["dice"]} for p in ps])};
console.log(JSON.stringify({json.dumps([d.isoformat() for d in dias])}.map(
  (d) => (HOY = d, ps.map((p) => p.dice.indexOf(tramo(p)))))));""", encoding="utf-8")
    salida = subprocess.run([node, str(guion)], capture_output=True, check=True).stdout
    assert json.loads(salida) == [
        [p["dice"].index(porque.tramo(p["dice"], d)) for p in ps] for d in dias]


@pytest.mark.parametrize("roto", ["calendario", "tramo"])
def test_si_el_veredicto_falla_el_aviso_llega_como_antes(reales, panel, monkeypatch, roto):
    """Un fallo aquí no puede dejar a nadie sin su aviso (DECISIONES D48-D53)."""
    items, nombres = reales
    ultimos = items[-6:]

    def falla(*a):
        raise RuntimeError("dato raro")
    if roto == "tramo":
        panel(items, nombres)
        monkeypatch.setattr(mensaje_claro, "_aviso", falla)
        monkeypatch.setattr(mensaje_claro, "_linea_final", falla)
    else:
        monkeypatch.setattr(porque, "calendario", falla)
        assert all(p["dice"] == porque.FALLO for p in panel(items, nombres))
        antes = [mensaje_claro.bloque(n, g, HOY) for n, g in mensaje_claro.agrupar(ultimos, HOY)]
        assert mensaje_claro.bloques(ultimos, HOY) == antes
    texto = "\n".join(l for b in mensaje_claro.bloques(ultimos, HOY) for l in b)
    assert all(i.url.replace("&", "&amp;") in texto for i in ultimos[-3:])


# --- los recordatorios -----------------------------------------------------------

@pytest.fixture
def vuelta(monkeypatch, tmp_path):
    """`main()` de verdad, sin red: devuelve lo que se mandaría cada vez."""
    from vigia import main as main_module, storage as storage_module
    from vigia.sources.base import Source

    enviados, encontrados = [], []

    class Falsa(Source):
        name = "falsa"

        def fetch(self, since_date):
            return list(encontrados)
    monkeypatch.setattr(storage_module, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"falsa": Falsa})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["falsa"])
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "panel"))
    monkeypatch.setattr(mensaje_claro, "PROCESOS", {})
    monkeypatch.setattr(mensaje_claro, "EN_PANEL", set())
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(main_module, "send", lambda items, errors, run_date=None, reminders=None:
                        enviados.append((items, reminders)))

    def corre(*argumentos, raws=()):
        encontrados[:] = raws
        enviados.clear()
        monkeypatch.setattr("sys.argv", ["main.py", *argumentos])
        main_module.main()
        return enviados[0] if enviados else ([], [])
    return corre


def test_la_vuelta_del_23_de_diciembre_sin_la_ia(vuelta, monkeypatch, tmp_path):
    """Los dos avisos que fallaron, de la fuente al mensaje y con la IA apagada."""
    hoy = date.today()
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: _texto("bocm_san_fernando.txt"))
    boletin = RawItem("bocm", "https://www.bocm.es/bocm-20261222-84",
                      "– San Fernando de Henares. Ofertas de empleo. Proceso selectivo", hoy,
                      text="Proceso selectivo de enfermería del trabajo")
    rozas = RawItem("las_rozas", "https://r.es/c#PI-03/2024",
                    "Diplomado Universitario de Enfermería (DUE)", hoy, text="Anuncio contratación",
                    extra={"porque": _detalles()["PI-03/2024"]})
    items, _ = vuelta(raws=[rozas, boletin])
    fin = hoy + timedelta(days=20)
    while fin.weekday() >= 5:  # un plazo no acaba en fin de semana
        fin += timedelta(days=1)
    lineas = _primeras(items, hoy)
    assert lineas[0].startswith(f"🟢 Puedes apuntarte hasta el {fin.day} de {porque.MESES[fin.month - 1]}")
    assert lineas[1].startswith("⚪️ Ya no puedes apuntarte: acabó el 25 de marzo de 2025.")
    # Otro día la fuente vuelve a leer la misma plaza y ha cambiado el plazo.
    rozas.extra = {"porque": {"leido": True, "pide": "2025-04-01"}}
    vuelta(raws=[rozas])
    s = Storage(tmp_path / "seen.db")
    assert {i.source: i.deadline_inscripcion for i in s.iter_full_items()} == {
        "las_rozas": "2025-04-01", "bocm": fin.isoformat()}
    s.close()


def test_un_recordatorio_por_proceso_con_su_fecha_y_para_quien_es(vuelta, tmp_path):
    """La oposición de la Comunidad daba el 25/12 (contado por la IA); su página, el
    28. El recordatorio de «cierra mañana» habría salido tres días antes."""
    hoy = date.today()
    fin = hoy + timedelta(days=1)
    escrito = f"del 1 al {fin.day} de {porque.MESES[fin.month - 1]} de {fin.year}"
    s = Storage(tmp_path / "seen.db")
    avisos = [
        _item("Enfermero/a Especialista", f"https://x.es/ficha#{d}",
              (hoy - timedelta(days=9)).isoformat(),
              fase="propuesta_nombramiento", enriched_version=6, is_relevant=True,
              deadline_inscripcion=(hoy - timedelta(days=d)).isoformat(), deadline_estimated=True,
              change_summary=texto)
        for d, texto in ((2, "Relación de aprobados"), (1, f"Elección de plaza {escrito}"))]
    for a in avisos:
        s.save(a)
        s.update_enrichment(a)
        s.update_change_summary(a)
    _, (rem,) = vuelta()
    assert (rem.deadline_inscripcion, rem.days_left) == (fin.isoformat(), 1)
    linea = notifier._format_reminder(rem)[2]
    assert linea.startswith("⚪️ Solo para aprobados, hasta mañana, ")
    # Queda apuntado en todos los avisos de la oposición, y basta con uno.
    assert [s.get_sent_reminder_thresholds(a.id_hash) for a in avisos] == [{1, 3, 7}] * 2
    s._conn.execute("DELETE FROM deadline_reminders WHERE id_hash = ?", (rem.id_hash,))
    s._conn.commit()
    s.close()
    assert vuelta() == ([], [])
