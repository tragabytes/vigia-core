"""El tipo de plaza y el sueldo, de la web al aviso y al panel (spec 006, historia 5).

Lo que impiden:
- decir «no dicen el sueldo» sin haberlo leído entero, o porque algo no ha contestado;
- que el aviso y el panel digan cosas distintas;
- que la cifra de la tabla se quede con el año pasado sin decirlo;
- que un bot sin tabla propia (docencia) cambie una sola letra.
"""
from __future__ import annotations

import dataclasses
import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from vigia import bases, leer_bases, mensaje_claro, procesos, sueldo
from vigia.profile import get_active_profile
from vigia.sources._pdf import Documento
from vigia.storage import Item, Storage

DATOS = Path(__file__).parent / "datos"
HOY = date(2026, 12, 30)
FICHA = "https://www.codem.es/Canales/Ficha.aspx?Cod=55baaf30"
LAS_BASES = "https://www.bde.es/f/webbe/PER/convoca/be/ficheros/2026A36_Bases.pdf"
TRABAJAR = "https://www.bde.es/wbe/es/sobre-banco/trabajar-banco/trabajar-un-banco-central/"
NOTICIA = f"""<body><div id="ctl00_ch_panFicha">
<p>El Banco de España ha convocado un proceso selectivo para cubrir cuatro plazas fijas de
Enfermería del Trabajo, correspondientes al nivel 14 del grupo directivo.</p>
<p>{'Las candidaturas deberán tramitarse a través de la página web del Banco de España. ' * 6}</p>
<a href="{LAS_BASES}">BASES DE LA CONVOCATORIA PINCHANDO AQUÍ</a></div></body>"""
DEL_BANCO = {
    "plaza": [["quedarán ligadas al Banco de España por una relación jurídica de naturaleza laboral",
               "los procesos selectivos de empleo fijo del Banco de España"]],
    "sueldo": ["La retribución salarial será la del nivel y grupo a los que se refiere la "
               "convocatoria, la cual puede consultarse en Trabajar en un Banco Central - Banco de "
               "España (ver paquete retributivo)."]}
# Lo que contesta la IA a la otra pregunta, la de siempre.
TRAS_LAS_BASES = {"examen": [{"dato": "cuestionario tipo test", "frases": [
    "La prueba consistirá en la resolución de un cuestionario tipo test."]}]}
SEDE = "https://sede.comunidad.madrid/oferta-empleo/especialista-enfermeria-trabajo"


def _texto(nombre):
    return (DATOS / nombre).read_text(encoding="utf-8")


def _pagina(texto):
    return ("<body>" + "".join(f"<p>{s}</p>" for s in texto.split("\n")) + "</body>").encode()


def _banco(**kw):
    datos = dict(
        source="codem", url=FICHA, fecha=date(2026, 12, 30), categoria="oposicion",
        titulo="El Banco de España convoca cuatro plazas fijas de Enfermería del Trabajo",
        first_seen_at=datetime(2026, 12, 30, 9), fase="convocatoria", process_type="oposicion",
        organismo="Banco de España", enriched_version=1, plazas=4, tasas_eur=24.0,
        next_action="Inscribirse telemáticamente en la web del Banco de España "
                    "(seleccion@bde.es) antes del 26/01/2027 a las 14:00h.",
        url_bases=FICHA, url_inscripcion="https://www.bde.es", deadline_inscripcion="2027-01-26",
        is_relevant=True)
    return Item(**{**datos, **kw})


def _sermas(**kw):
    return _banco(**{**dict(
        source="comunidad_madrid", url=SEDE, fecha=date(2026, 12, 1), plazas=None, tasas_eur=None,
        titulo="Bolsa única de empleo temporal de Especialista en Enfermería del Trabajo",
        organismo="Servicio Madrileño de Salud (SERMAS) — Consejería de Sanidad",
        next_action="Presentar solicitud", url_bases=None, url_inscripcion=None), **kw})


@pytest.fixture
def bot(tmp_path, monkeypatch):
    """El bot de un día, sin red ni IA. `web`: lo que hay en cada dirección (o el error que
    da); lo demás no se deja abrir. `lleva`: a qué otra dirección salta. `dice`: lo que
    contesta la IA, o su error."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "de-mentira")
    monkeypatch.setattr(mensaje_claro, "PROCESOS", {})
    monkeypatch.setattr(mensaje_claro, "EN_PANEL", set())
    monkeypatch.setattr(bases, "_ABIERTO", {})
    b = SimpleNamespace(web={}, lleva={}, dice={}, abiertas=[], pedido=[],
                        base=Storage(tmp_path / "seen.db"))

    def abrir(url, cabeceras):
        b.abiertas.append(url)
        hay = b.web.get(url, bases.Rechazo(url))
        if isinstance(hay, Exception):
            raise hay
        return b.lleva.get(url, url), hay

    def documento(contenido):
        d = Documento(_texto(contenido.decode()[5:]))
        d.enlaces = (("Trabajar en un Banco Central - Banco de España", TRABAJAR),)
        return d

    def create(**kw):
        b.pedido.append(kw)
        dice = b.dice if kw["system"] == sueldo.SISTEMA else TRAS_LAS_BASES
        if isinstance(dice, Exception):
            raise dice
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=1, output_tokens=1), content=[
            SimpleNamespace(type="text", text=json.dumps(dice))])

    def guarda(*items):
        for item in items:
            b.base.save(item)
            b.base.update_enrichment(item)
            b.base.guardar_porque(item.id_hash, {"leido": True})

    def vuelta(hoy=HOY):
        """Lo que hace cada día antes de avisar. Devuelve el proceso como sale en el panel."""
        leer_bases.completar(b.base, hoy)
        leer_bases.sueldos(b.base, hoy)
        return panel(hoy)

    def panel(hoy=HOY):
        vivos, cerrados = procesos.procesos(b.base, hoy)
        for nombre, lista in (("procesos", vivos), ("cerrados", cerrados)):
            (tmp_path / f"{nombre}.json").write_text(json.dumps(lista), encoding="utf-8")
        mensaje_claro.leer_panel(tmp_path)
        (p,) = vivos + cerrados
        return p
    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: SimpleNamespace(
        messages=SimpleNamespace(create=create)))
    monkeypatch.setattr(bases, "_abrir", abrir)
    monkeypatch.setattr(bases, "con_reintento", lambda pide: pide())
    monkeypatch.setattr(bases, "PAUSA_PDF_S", 0)
    monkeypatch.setattr(bases, "leer_documento", documento)
    b.guarda, b.vuelta, b.panel = guarda, vuelta, panel
    yield b
    b.base.close()


def _aviso(*items, hoy=HOY):
    """El de hoy de un solo proceso, sin negritas."""
    (lineas,) = mensaje_claro.bloques(list(items), hoy)
    return [re.sub(r"</?b>", "", s).replace("\u00a0", " ") for s in lineas]


def _linea(*items, hoy=HOY):
    """La 💶, sin su enlace. None si no la lleva."""
    lineas = [re.sub(r"<[^>]+>", "", s)[2:] for s in _aviso(*items, hoy=hoy) if s.startswith("💶")]
    assert len(lineas) < 2
    return lineas[0] if lineas else None


# ---------------------------------------------------------------------------
# El aviso
# ---------------------------------------------------------------------------

def _con_el_banco(bot, **kw):
    bot.web.update({FICHA: NOTICIA.encode(), LAS_BASES: b"%PDF-bases_banco.txt"})
    bot.dice, item = DEL_BANCO, _banco(**kw)
    bot.guarda(item)
    return item


def test_el_aviso_del_banco_como_en_el_documento(bot):
    """Lo aprobado el 30/12/2026: lo nuevo son la línea 💶 y el enlace a las bases."""
    item = _con_el_banco(bot)
    bot.base.guardar_ficha(item.id_hash, "x", {
        "titulo": "4 plazas fijas de Enfermería del Trabajo",
        "quien": "Banco de España, Div. Prevención de Riesgos"})
    p = bot.vuelta()
    assert _aviso(item) == [
        "🟢 Puedes apuntarte hasta el 26 de enero.",
        "4 plazas fijas de Enfermería del Trabajo",
        "🏛️ Banco de España, Div. Prevención de Riesgos",
        "💶 Personal laboral fijo · El sueldo es el del nivel 14 del grupo directivo: "
        f'<a href="{TRABAJAR}">lo dan en su web</a>',
        "🎯 Inscribirse telemáticamente en la web del Banco de España (seleccion@bde.es) antes del "
        "26/01/2027 a las 14:00h.",
        "📊 Oposición · 4 plazas · 24 € de tasa",
        f'🔗 <a href="{FICHA}">CODEM</a> · <a href="{LAS_BASES}">Bases</a> · '
        '<a href="https://www.bde.es">Inscripción</a> · '
        f'<a href="{get_active_profile().dashboard_url}#p/{p["id"]}">Ver en el panel</a>']
    # Lo abierto para leer las bases no se pide otra vez, ni al día siguiente.
    assert bot.abiertas == [FICHA, LAS_BASES] and len(bot.pedido) == 2
    bot.vuelta(HOY + timedelta(days=1))
    assert len(bot.abiertas) == len(bot.pedido) == 2


def test_un_cambio_en_su_pagina_no_la_repite(bot):
    """R-014: los pasos siguientes de algo ya avisado no la llevan. Está en el panel."""
    item = _con_el_banco(bot)
    cambio = _banco(titulo=item.titulo + " [snapshot a0f2f73a2d]", first_seen_at=datetime(2027, 1, 4),
                    change_summary="Han ampliado el plazo.", change_substantive=True)
    bot.vuelta()
    bot.guarda(cambio)
    p = bot.vuelta(date(2027, 1, 4))
    assert len(p["ids"]) == 2 and p["cobra"]["plaza"]["t"] == "Personal laboral fijo"
    assert _linea(cambio, hoy=date(2027, 1, 4)) is None
    assert _linea(item, cambio, hoy=date(2027, 1, 4)).startswith("Personal laboral fijo")


def test_de_lo_que_ya_no_se_puede_pedir_no_se_dice(bot):
    item = _con_el_banco(bot)
    bot.vuelta()
    bot.panel(date(2027, 2, 1))
    assert _linea(item, hoy=date(2027, 2, 1)) is None


def test_si_se_estropea_el_aviso_llega_igual_sin_ella(bot):
    item = _con_el_banco(bot)
    bot.vuelta()
    ((clave, datos),) = bot.base.get_sueldos().items()
    bot.base.guardar_sueldos(clave, {**datos, "plaza": 7})
    assert "cobra" not in bot.panel()
    assert _linea(item) is None and _aviso(item)[0] == "🟢 Puedes apuntarte hasta el 26 de enero."
    p = mensaje_claro.PROCESOS[item.id_hash[:10]]
    p["cobra"] = {"de": item.id_hash[:10], "plaza": {}}
    assert _linea(item) is None and len(_aviso(item)) == 6


# ---------------------------------------------------------------------------
# Sin haberlo leído no se dice que no lo dan
# ---------------------------------------------------------------------------

def test_en_unas_bases_leidas_enteras_se_dice_que_no_lo_dicen(bot):
    item = _con_el_banco(bot)
    bot.web[LAS_BASES] = b"%PDF-bases_donostia.txt"
    bot.dice = {"plaza": [["la provisión como personal funcionario de carrera"]], "sueldo": []}
    bot.vuelta()
    assert _linea(item).endswith(" · Las bases no dicen el sueldo")


@pytest.mark.parametrize("contesta, repite", [
    (None, False),                                     # 403
    (OSError("no contesta"), True),
    (_pagina("Pardon Our Interruption"), False),       # la de SPMAS, el 30/12/2026
    (_pagina("Página no encontrada. " * 60), False),   # contesta, y no es el anuncio
])
def test_si_la_pagina_no_se_ha_leido_no_se_dice_que_no_lo_dan(bot, contesta, repite):
    item = _sermas(organismo="SPMAS", titulo="Enfermero/a del trabajo - Madrid - Temporal")
    if contesta:
        bot.web[SEDE] = contesta
    bot.guarda(item)
    bot.vuelta()
    assert _linea(item) == "Plaza temporal · No he podido averiguar el sueldo"
    veces = len(bot.abiertas)
    for _ in range(8):
        bot.vuelta()
    assert len(bot.abiertas) == (5 if repite else veces) and not bot.pedido


@pytest.mark.parametrize("acaba", ["https://spmas.viterbit.site/ofertas", SEDE[:29], SEDE])
def test_si_el_portal_se_ha_mudado_no_se_cree_lo_que_diga_el_nuevo(bot, acaba):
    """SPMAS, 30/12/2026: la oferta acababa en la lista de otra web, y el ensayo con la IA
    real dijo «El anuncio no dice el sueldo ni el tipo de plaza»."""
    item = _sermas(organismo=None, titulo="Enfermero/a general o especialista en enfermería del "
                                          "trabajo - Madrid")
    bot.lleva[SEDE] = acaba
    lista = "Médico del trabajo - Madrid. Salario: 45.000 € brutos al año. Enfermería - Toledo. " * 9
    bot.web[SEDE] = _pagina(lista if acaba == SEDE else item.titulo + lista)
    bot.guarda(item)
    bot.vuelta()
    assert _linea(item) == "No he podido averiguar el sueldo ni el tipo de plaza" and not bot.pedido


@pytest.mark.parametrize("url", [SEDE + "#0123456789ab", "https://www.convocatorias.rtve.es"])
def test_una_pagina_de_muchos_anuncios_no_es_la_suya(bot, url):
    item = _sermas(url=url)
    bot.guarda(item)
    bot.vuelta()
    assert not bot.abiertas and "No he podido averiguar el sueldo" in _linea(item)


def test_un_anuncio_en_pdf_no_se_parte_por_renglones(bot):
    """Los de la Universidad de Alcalá lo son. En un PDF, una frase ocupa varias líneas."""
    url = "https://www.uah.es/export/sites/uah/es/empleo-publico/PAS/convocatoria.pdf"
    item = _sermas(url=url, titulo="Bases del Banco de España", organismo="Universidad de Alcalá")
    bot.web[url], bot.dice = b"%PDF-bases_banco.txt", DEL_BANCO
    bot.guarda(item)
    bot.vuelta()
    assert _linea(item).startswith("Personal laboral fijo · El sueldo es el del nivel 14")


def test_si_falla_la_ia_el_aviso_sale_sin_la_linea_y_se_repite(bot):
    """Diría «no lo dicen» con un solo lector."""
    item = _con_el_banco(bot)
    bot.dice = RuntimeError("sin saldo")
    assert "cobra" not in bot.vuelta() and _linea(item) is None
    bot.dice = DEL_BANCO
    assert "cobra" in bot.vuelta()


def test_si_las_bases_no_se_abren_solo_cuenta_lo_que_dice_la_noticia(bot):
    """R-020 y R-016: se da el enlace, y de una noticia no vale una cifra."""
    item = _con_el_banco(bot)
    bot.web[LAS_BASES] = bases.Rechazo("contesta 403")
    bot.web[FICHA] = NOTICIA.replace(
        "<p>Las", "<p>El salario es de 43.098,04 euros brutos al año.</p><p>Las").encode()
    bot.dice = {"plaza": [["cubrir cuatro plazas fijas de Enfermería del Trabajo"]],
                "sueldo": ["El salario es de 43.098,04 euros brutos al año."]}
    bot.vuelta()
    assert _linea(item) == "Plaza fija · No he podido averiguar el sueldo"
    assert (f'📄 Lee las bases antes de apuntarte: <a href="{LAS_BASES}">están en una web que no '
            "puedo abrir</a>.") in _aviso(item)


def test_una_oferta_del_colegio_sin_bases_sigue_como_estaba(bot):
    """R43: no se manda leer unas bases que no existen, falle o no su página."""
    item = _con_el_banco(bot)
    for pagina in (re.sub("<a .*</a>", "", NOTICIA).encode(), OSError("no contesta"), None):
        bot.web.pop(FICHA, None)
        if pagina:
            bot.web[FICHA] = pagina
        for tabla in ("bases", "sueldos"):
            bot.base._conn.execute(f"DELETE FROM {tabla}")
        p = bot.vuelta()
        assert "sin_leer" not in p and "leido" not in p
        assert [s for s in _aviso(item) if "💶" not in s] == _aviso_de_siempre(bot, item)


def _aviso_de_siempre(bot, item):
    for tabla in ("bases", "sueldos"):
        bot.base._conn.execute(f"DELETE FROM {tabla}")
    bot.panel()
    return _aviso(item)


# ---------------------------------------------------------------------------
# La tabla oficial, y lo que ya se había leído
# ---------------------------------------------------------------------------

def test_la_cifra_de_la_tabla_dice_su_anio_y_se_cambia_sin_releer_nada(bot, monkeypatch):
    """R-017. En enero sigue saliendo la de 2026, y lo dice."""
    bot.web[SEDE], item = _pagina(_texto("sede_sermas.txt")), _sermas()
    bot.guarda(item)
    bot.vuelta()
    assert _linea(item) == ("Personal estatutario temporal · 32.134,80 € brutos al año, según la "
                            "tabla oficial de 2026")
    assert "32.134" not in json.dumps(bot.base.get_sueldos())
    perfil = get_active_profile()
    nueva = tuple(f._replace(euros="33.000,00\u00a0€", anio=2027) for f in perfil.sueldos)
    monkeypatch.setattr(procesos, "get_active_profile",
                        lambda: dataclasses.replace(perfil, sueldos=nueva))
    bot.panel()
    assert _linea(item).endswith("33.000,00 € brutos al año, según la tabla oficial de 2027")
    assert len(bot.pedido) == 1


def test_del_sermas_vale_tambien_si_quien_lo_cuenta_es_el_colegio(bot):
    """Su noticia no dice el sueldo ni lleva a unas bases; la tabla, sí lo dice."""
    noticia = re.sub("<a .*</a>", "", NOTICIA).replace(
        "El Banco de España ha", "El Servicio Madrileño de Salud (SERMAS) ha")
    bot.web[FICHA] = noticia.encode()
    item = _banco(titulo="El SERMAS convoca plazas temporales de Enfermería del Trabajo",
                  organismo="Servicio Madrileño de Salud (SERMAS)")
    bot.guarda(item)
    bot.vuelta()
    assert "32.134,80 € brutos al año, según la tabla oficial de 2026" in _linea(item)


def test_otro_anuncio_que_no_lleva_a_las_bases_no_borra_lo_que_dijeron(bot):
    item = _con_el_banco(bot)
    bot.vuelta()
    otro = _banco(url=FICHA + "&n=2", fecha=date(2027, 1, 10), first_seen_at=datetime(2027, 1, 10))
    bot.web[otro.url] = NOTICIA.replace("<a ", "<b ").replace("</a>", "</b>").encode()
    bot.dice = {}
    bot.guarda(otro)
    p = bot.vuelta(date(2027, 1, 10))
    assert len(p["ids"]) == 2 and p["cobra"]["de"] == otro.id_hash[:10]
    assert _linea(otro, hoy=date(2027, 1, 10)).startswith("Personal laboral fijo · El sueldo es")
    assert item.id_hash[:10] in p["ids"]


def test_la_cifra_de_unas_bases_viejas_no_tapa_la_del_anuncio_nuevo(bot):
    """Lo que dijeron las bases vale si el anuncio nuevo no dice nada, no si trae su cifra."""
    item = _sermas(organismo="Ayuntamiento de Getafe", titulo="Enfermero/a del trabajo, temporal")
    bot.web[SEDE] = _pagina("Enfermero/a del trabajo, temporal.\n" * 20 + "Salario: 34.000 € al año")
    bot.dice = {"plaza": [], "sueldo": ["Salario: 34.000 € al año"]}
    bot.guarda(item)
    bot.base.guardar_sueldos(item.id_hash, {
        "de": "el de octubre", "del": "2026-10-01", "que": "bases",
        "plaza": {"t": "Plaza temporal"}, "sueldo": {"t": "30.000 € al año", "f": ["x"]}})
    bot.vuelta()
    assert _linea(item) == "Plaza temporal · 34.000 € al año"


# ---------------------------------------------------------------------------
# Lo mismo en el panel, y nada en docencia
# ---------------------------------------------------------------------------

def test_el_panel_dice_lo_mismo_con_su_frase_al_lado(bot, tmp_path):
    """R-021, ejecutando el `panel.js`."""
    node = shutil.which("node")
    if not node:
        pytest.skip("sin node no se puede ejecutar el panel")
    item = _con_el_banco(bot)
    banco = bot.vuelta()["cobra"]
    dice = _linea(item)
    js = (Path(procesos.__file__).parent / "panel" / "panel.js").read_text(encoding="utf-8")
    piezas = [re.search(patron, js, re.M | re.S)[0] for patron in (
        r"^function conEnlaces.*?^}", r"^const sinHttp.*?^}", r"^const cobra = .*?$",
        r"^const fuera = .*?$")]
    guion = tmp_path / "ficha.js"
    guion.write_text("""
const h = (tag, at, ...hijos) => ({ tag, at, hijos: hijos.flat().filter(Boolean) });
const texto = (n) => (typeof n === 'string' ? n : n.hijos.map(texto).join(''));
const enlace = (u) => u;
""" + "\n".join(piezas) + f"""
const c = {json.dumps(banco)}, no = {json.dumps({"t": "Las bases no dicen el sueldo"})};
const ve = (d) => cobra(d).filter(Boolean).map((n) => [n.tag, n.at && n.at.href, n.hijos.map((x) => (x.tag ? [x.tag, texto(x)] : x))]);
console.log(JSON.stringify([ve(c.plaza), ve(c.sueldo), ve(no)]));""", "utf-8")
    plaza, cuanto, no = json.loads(
        subprocess.run([node, str(guion)], capture_output=True, check=True).stdout)
    assert plaza[0][0] == "details" and plaza[0][2] == [
        ["summary", "Personal laboral fijo"], *(["q", f] for f in banco["plaza"]["f"])]
    assert any("de naturaleza laboral" in f for f in banco["plaza"]["f"])
    assert f"{plaza[0][2][0][1]} · {cuanto[0][2][0][1]}" == dice
    assert cuanto[1] == ["a", TRABAJAR, ["Verlo allí"]]
    assert no == [["div", None, ["Las bases no dicen el sueldo"]]]
    # Y la ficha los pinta: sin esto, el panel callaría lo que dice el aviso.
    assert "dato('Tipo de plaza', ...cobra(p.cobra.plaza)), dato('Sueldo', ...cobra(p.cobra" in js


def test_un_bot_sin_tabla_no_cambia_ni_una_letra(bot, monkeypatch):
    """El de docencia: ni pregunta, ni abre nada, ni dice nada, aunque hubiera algo guardado."""
    perfil = dataclasses.replace(get_active_profile(), sueldos=None)
    for modulo in (leer_bases, procesos, mensaje_claro):
        monkeypatch.setattr(modulo, "get_active_profile", lambda: perfil)
    bot.web[SEDE], item = _pagina(_texto("sede_sermas.txt")), _sermas()
    bot.guarda(item)
    antes, aviso = bot.panel(), _aviso(item)
    assert leer_bases.sueldos(bot.base, HOY) == 0 and not bot.pedido and not bot.abiertas
    bot.base.guardar_sueldos(item.id_hash, {
        "de": item.id_hash, "que": "anuncio", "plaza": {"t": "Plaza temporal"},
        "sueldo": {"no": "nada"}})
    assert bot.panel() == antes and _aviso(item) == aviso
