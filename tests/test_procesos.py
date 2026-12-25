"""Procesos del panel (spec 005), con los casos reales del 22/12/2026."""
from __future__ import annotations

import dataclasses
import json
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from vigia import dashboard, fichas, mensaje_claro, procesos
from vigia.profile import get_active_profile
from vigia.storage import Item, Storage

HOY = date(2026, 12, 22)


@pytest.fixture
def perfil(monkeypatch):
    """Cambia el panel del perfil activo para un test."""
    def pon(**panel):
        p = dataclasses.replace(get_active_profile(), panel={**get_active_profile().panel, **panel})
        for m in (procesos, fichas):
            monkeypatch.setattr(m, "get_active_profile", lambda: p)
        return p
    return pon


def _item(titulo, url, dia="2026-12-01", source="boe", **kw):
    i = Item(source=source, url=url, titulo=titulo, fecha=date.fromisoformat(dia),
             categoria=kw.pop("categoria", "oposicion"),
             first_seen_at=datetime.fromisoformat(dia + "T09:00:00"))
    for k, v in kw.items():
        setattr(i, k, v)
    return i


def _estado(*items, **ficha):
    p = procesos.montar(list(items), ficha or None)
    return p and procesos.estado(p, HOY)


# --- juntar ---------------------------------------------------------------

def test_la_misma_direccion_con_otro_titulo_es_otro_proceso():
    """codem.es/Canales/Ficha.aspx enseña noticias distintas en la misma URL."""
    u = "http://www.codem.es/Canales/Ficha.aspx"
    a, b = _item("El Ayuntamiento convoca una plaza", u), _item("Congreso en Palencia", u)
    assert len(procesos.juntar([a, b])) == 2


def test_los_cambios_de_una_pagina_van_con_ella():
    a = _item("Plaza de enfermería", "https://x.es/1")
    b = _item("Plaza de enfermería [snapshot 786904b067]", "https://x.es/1#listado", "2026-12-05")
    assert procesos.juntar([a, b]) == [[a, b]]


def test_promocion_interna_y_turno_libre_no_se_mezclan():
    """Hasta el 22/12/2026 Telegram los juntaba."""
    cola = "Diplomado en Enfermería Especialista, Especialidad Enfermería del Trabajo"
    libre = _item(f"Resolución del proceso selectivo, plazas de {cola}", "https://www.bocm.es/1")
    interna = _item(f"Resolución de promoción interna, plazas de {cola}", "https://www.bocm.es/2")
    assert len(procesos.juntar([libre, interna])) == 2
    nombres = [n for n, _ in mensaje_claro.agrupar([libre, interna], HOY)]
    assert len(set(nombres)) == 2 and None not in nombres


def test_la_misma_oferta_en_dos_portales_es_una(perfil):
    perfil(portales=("todoele", "tes"))
    a = _item("Spanish Teacher", "https://todoele.net/1", source="todoele", centro="Dulwich College Seoul")
    b = _item("Spanish teacher", "https://tes.com/2", source="tes", centro="Dulwich College Seoul")
    c = _item("Spanish Teacher", "https://tes.com/3", source="tes", centro="Boston College")
    assert [len(g) for g in procesos.juntar([a, b, c])] == [2, 1]


# --- estado ---------------------------------------------------------------

def test_un_plazo_para_quien_ya_aprobo_no_es_una_abierta():
    p = _item("Aprobados", "https://x.es/1", process_type="oposicion", fase="calificacion",
              deadline_inscripcion="2026-12-25")
    assert _estado(p) == "marcha"
    assert procesos.montar([p])["tramite"] == "2026-12-25"


@pytest.mark.parametrize("kw,estado", [
    (dict(process_type="oposicion", fase="convocatoria", deadline_inscripcion="2026-12-22"), "abierta"),
    (dict(process_type="oposicion", fase="convocatoria", deadline_inscripcion="2026-12-21"), "marcha"),
    (dict(process_type="ele", fase="otro", deadline_inscripcion="2027-01-10"), "abierta"),
    (dict(process_type="ele", fase="convocatoria", deadline_inscripcion="2026-12-10"), "cerrada"),
    (dict(process_type="ele", fase="convocatoria"), "sinfecha"),
    (dict(process_type="oposicion", fase="otro", categoria="oep"), "venir"),
])
def test_estados(kw, estado):
    assert _estado(_item("Una", "https://x.es/1", **kw)) == estado


def test_una_oferta_sin_fecha_deja_de_ofrecerse_a_los_45_dias():
    assert _estado(_item("Una", "https://x.es/1", "2026-10-01", process_type="ele",
                         fase="convocatoria")) == "cerrada"


def test_la_bolsa_permanente_no_caduca_y_sus_subsanaciones_no_lo_son():
    base = "https://sede.comunidad.madrid/oferta-empleo/especialista-enfermeria-trabajo"
    kw = dict(process_type="bolsa", fase="otro")
    assert _estado(_item("Bolsa", base, "2025-01-01", **kw)) == "sinfecha"
    assert _estado(_item("Bolsa", base + "-4", "2025-01-01", **kw)) == "cerrada"


def test_lo_que_el_perfil_excluye_no_se_ensena(monkeypatch):
    p = dataclasses.replace(get_active_profile(), excluded_process_types=("temporal",))
    monkeypatch.setattr(procesos, "get_active_profile", lambda: p)
    assert procesos.montar([_item("Una", "https://x.es/1", process_type="temporal")]) is None


@pytest.mark.parametrize("texto,tramite", [
    ("Publicada relación; plazo de elección de plaza del 14 al 28 de diciembre de 2026.", "2026-12-28"),
    ("Publicada relación; elección de plaza del 14 al 28 de diciembre.", "2026-12-25"),  # sin año no vale
    ("Se corrige la relación; plazo del 1 al 9 de noviembre de 2026.", "2026-12-25"),  # ya pasó
])
def test_sin_ficha_tambien_manda_la_fecha_escrita_en_un_paso(texto, tramite):
    calculada = _item("Aprobados", "https://x.es/1", dia="2026-12-11", fase="calificacion",
                      process_type="oposicion", deadline_inscripcion="2026-12-25", deadline_estimated=True)
    cambio = _item("Aprobados [snapshot 1]", "https://x.es/1", dia="2026-12-14", fase="calificacion",
                   process_type="oposicion", change_summary=texto)
    assert procesos.montar([calculada, cambio])["tramite"] == tramite


def test_la_ia_no_convierte_en_escrita_la_fecha_calculada():
    calculada = _item("Aprobados", "https://x.es/1", dia="2026-12-11", fase="calificacion",
                      process_type="oposicion", deadline_inscripcion="2026-12-25", deadline_estimated=True)
    copia = {"fecha_limite": "2026-12-25"}
    p = procesos.montar([calculada], copia)
    assert p["tramite"] == "2026-12-25" and p["calculado"]
    cambio = _item("Aprobados [snapshot 1]", "https://x.es/1", dia="2026-12-14", fase="calificacion",
                   process_type="oposicion",
                   change_summary="Elección de plaza del 14 al 28 de diciembre de 2026.")
    p = procesos.montar([calculada, cambio], copia)
    assert p["tramite"] == "2026-12-28" and "calculado" not in p


def test_manda_la_fecha_escrita_sobre_la_calculada():
    calculada = _item("Aprobados", "https://x.es/1", fase="calificacion", process_type="oposicion",
                      deadline_inscripcion="2026-12-25", deadline_estimated=True)
    p = procesos.montar([calculada], {"fecha_limite": "2026-12-28"})
    assert p["tramite"] == "2026-12-28" and "calculado" not in p


def test_la_ia_puede_quitar_un_verde_pero_no_ponerlo():
    abierta = _item("Una", "https://x.es/1", process_type="oposicion", fase="convocatoria",
                    deadline_inscripcion="2027-01-10")
    cerrada = _item("Una", "https://x.es/1", process_type="oposicion", fase="examen")
    assert _estado(abierta, se_puede_pedir=False) == "marcha"
    assert _estado(cerrada, se_puede_pedir=True) == "marcha"


# --- historia -------------------------------------------------------------

def test_solo_entran_en_la_historia_los_cambios_de_fondo():
    u = "https://x.es/1"
    g = [_item("Una", u),
         _item("Una [snapshot aaaaaaaaaa]", u, "2026-12-02", change_substantive=False, change_summary="Un pie"),
         _item("Una [snapshot bbbbbbbbbb]", u, "2026-12-03", change_substantive=True, change_summary="Sale la lista."),
         _item("Una [snapshot cccccccccc]", u, "2026-12-04", change_substantive=True,
               change_summary="El calendario retrocede a la versión anterior."),
         _item("Una [snapshot dddddddddd]", u, "2026-12-05")]
    p = procesos.montar(g)
    assert [x["t"] for x in p["pasos"]] == ["Sale la lista.", "Una"]
    assert p["movido"] == "2026-12-03"


def test_un_enlace_que_no_es_web_no_sale():
    p = procesos.montar([_item("Una", "javascript:alert(1)", url_bases="data:text/html,x")])
    assert "url" not in p and "bases" not in p and "u" not in p["pasos"][0]


# --- salida ---------------------------------------------------------------

def test_exporta_los_tres_ficheros_y_un_dato_raro_no_los_tumba(tmp_path, monkeypatch):
    s = Storage(db_path=tmp_path / "seen.db")
    s.save(_item("Buena", "https://x.es/1"))
    s.save(_item("Mala", "https://x.es/2"))
    montar = procesos.montar
    monkeypatch.setattr(procesos, "montar", lambda g, f=None: 1 / 0 if g[0].titulo == "Mala" else montar(g, f))
    dashboard.export_all(s, tmp_path / "out")
    s.close()
    lee = lambda n: json.loads((tmp_path / "out" / f"{n}.json").read_text(encoding="utf-8"))
    assert [p["titulo"] for p in lee("procesos") + lee("cerrados")] == ["Buena"]
    assert lee("panel")["leido"] is None and lee("panel")["nombre"]


def test_si_el_panel_falla_el_resto_se_exporta(tmp_path, monkeypatch):
    s = Storage(db_path=tmp_path / "seen.db")
    monkeypatch.setattr(procesos, "procesos", lambda *a: 1 / 0)
    dashboard.export_all(s, tmp_path / "out")
    s.close()
    assert (tmp_path / "out" / "items.json").exists()


def test_el_aviso_enlaza_a_su_proceso_solo_si_esta_en_el_panel(monkeypatch):
    i = _item("Una", "https://x.es/1")
    assert "#p/" not in "\n".join(mensaje_claro.bloque(None, [i], HOY))
    monkeypatch.setattr(mensaje_claro, "EN_PANEL", {i.id_hash[:10]})
    assert f"#p/{i.id_hash[:10]}" in "\n".join(mensaje_claro.bloque(None, [i], HOY))


def test_el_panel_se_copia_entero_y_con_version(tmp_path):
    from vigia.publicar_panel import ORIGEN, publicar

    publicar(tmp_path)
    pagina = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "panel.js?v=" in pagina and "panel.css?v=" in pagina
    assert {f.name for f in tmp_path.iterdir()} == {f.name for f in ORIGEN.iterdir()}
    assert sum(f.stat().st_size for f in tmp_path.iterdir()) < 150_000


@pytest.mark.parametrize("tipo,sale", [("oposicion", True), ("privada", False)])
def test_solo_una_oferta_privada_desaparece_por_caducada(perfil, tipo, sale):
    i = _item("Enfermero/a del Trabajo", "https://x.es/1", process_type=tipo, fase="convocatoria",
              deadline_inscripcion="2026-12-15")
    assert (procesos.montar([i], {"caducado": True}) is not None) is sale


# --- fichas ---------------------------------------------------------------

ENTRADA = "Título oficial: Plaza\nPlazas: 9\nPasos (2):\n1. 2026-12-01: Del 14 al 28 de diciembre de 2026.\n2. Otro"


def test_la_ficha_descarta_numeros_inventados_y_claves_desconocidas(perfil):
    perfil(opciones=(("con", "Sí"),))
    f = fichas.validar({"titulo": "Enfermero/a, 9 plazas", "corto": "Getafe", "detalle": "31.000 € al año",
                        "encaje": ["con", "otra"], "fecha_limite": "2026-12-28",
                        "pasos": ["Sale la lista", None]}, ENTRADA, 2)
    assert f["titulo"] == "Enfermero/a, 9 plazas" and f["detalle"] is None
    assert f["encaje"] == ["con"] and f["fecha_limite"] == "2026-12-28"
    assert f["pasos"] == ["Sale la lista", None]


@pytest.mark.parametrize("fecha", ["2026-12-25", "28/12/2026", "mañana", None])
def test_la_ficha_no_calcula_fechas(fecha):
    assert fichas.validar({"fecha_limite": fecha}, ENTRADA, 2)["fecha_limite"] is None


def test_sin_clave_no_se_llama_a_la_ia(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    s = Storage(db_path=tmp_path / "seen.db")
    assert fichas.completar(s, HOY) == 0
    s.close()


@pytest.mark.parametrize("modelo,con_esfuerzo", [("claude-haiku-5-5", True), ("claude-sonnet-4-6", False)])
def test_un_modelo_que_piensa_tiene_sitio_para_contestar(modelo, con_esfuerzo):
    llamadas = []

    class Cliente:
        def __init__(self, texto):
            self.messages, self.texto = self, texto

        def create(self, **k):
            llamadas.append(k)
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.texto)],
                                   stop_reason="max_tokens", usage=None)

    assert fichas._pedir(Cliente('{"titulo": "Corta"}'), modelo, ENTRADA)["datos"] == {"titulo": "Corta"}
    assert (llamadas[0].get("output_config") == {"effort": "low"}) is con_esfuerzo
    assert (llamadas[0]["max_tokens"] >= 8000) is con_esfuerzo
    with pytest.raises(ValueError, match="max_tokens"):
        fichas._pedir(Cliente(""), modelo, ENTRADA)


def test_cada_ficha_se_escribe_una_vez_y_un_fallo_no_para_las_demas(tmp_path, monkeypatch):
    pytest.importorskip("anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    pedidas = []

    def pedir(cliente, modelo, entrada):
        pedidas.append(entrada)
        if "Mala" in entrada:
            raise ValueError("sin JSON")
        return {"datos": {"titulo": "Corta"}, "entra": 1, "sale": 1}

    monkeypatch.setattr(fichas, "_pedir", pedir)
    s = Storage(db_path=tmp_path / "seen.db")
    for n, t in enumerate(("Buena", "Mala", "Cerrada")):
        i = _item(t, f"https://x.es/{n}", process_type="ele", fase="convocatoria",
                  deadline_inscripcion="2026-12-01" if t == "Cerrada" else "2027-01-10",
                  enriched_version=2, enriched_at="2026-12-01T09:00:00")
        s.save(i)
        s.update_enrichment(i)
    assert fichas.completar(s, HOY) == 1 and len(pedidas) == 2
    assert fichas.completar(s, HOY) == 0 and len(pedidas) == 3  # solo reintenta la que falló
    vivos, _ = procesos.procesos(s, HOY)
    assert {p["titulo"] for p in vivos} == {"Corta", "Mala"}
    s.close()


# --- enlaces --------------------------------------------------------------

@pytest.mark.parametrize("tipo, bases, sale", [
    ("ele", "https://x.es/empleo", ("https://x.es/empleo", "https://x.es/empleo")),
    ("privada", "https://x.es/empleo", ("https://x.es/empleo", "https://x.es/empleo")),
    ("ele", "https://x.es/bases", ("https://x.es/empleo", "https://x.es/bases")),
    ("oposicion", "https://x.es/empleo", (None, "https://x.es/empleo")),
])
def test_en_una_oferta_el_enlace_repetido_es_el_de_apuntarse(tipo, bases, sale):
    """El 25/12/2026, en ocho ofertas abiertas de TodoELE la dirección para apuntarse salía
    como «Bases», y su ficha no tenía «Inscribirme». Con las dos, el panel solo enseña esa.
    En una convocatoria oficial sí son las bases: la de la Generalitat Valenciana lleva a un
    índice de seis procesos."""
    p = procesos.montar([_item("Profesor/a de español", "https://todoele.net/1", process_type=tipo,
                               url_inscripcion="https://x.es/empleo", url_bases=bases)])
    assert (p.get("inscripcion"), p.get("bases")) == sale
