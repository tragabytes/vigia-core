"""El panel, abierto en un navegador de verdad (spec 005).

Del 22 al 24/12/2026 el panel se quedó en negro en los navegadores que no dejan guardar
nada, y ningún test lo vio: miraban el código, no la pantalla. Aquí se exportan los datos
como en la vuelta diaria, se abre el panel y se recorre como lo haría una persona.

Hace falta Playwright con su Chromium (`MANTENIMIENTO.md` §1). Sin él se saltan, menos
en el CI (`PANEL_OBLIGATORIO`), donde faltar es un fallo.
"""
from __future__ import annotations

import io
import json
import os
import re
import threading
from datetime import date, datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from PIL import Image, ImageChops  # la trae pdfplumber

from vigia import dashboard, publicar_panel
from vigia.storage import Item, Storage

if os.environ.get("PANEL_OBLIGATORIO"):
    import playwright.sync_api as pw
else:
    pw = pytest.importorskip("playwright.sync_api", reason="sin Playwright no se abre el panel")

AHORA = datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)  # miércoles, a las 12 en Madrid
HOY = AHORA.date()
ANCHOS = [(320, 568), (360, 740), (390, 844), (430, 932), (1280, 800)]
DIAS = ["nada", "normal", "54 abiertas"]


# --- los datos -------------------------------------------------------------

def _reales(base):
    """Los avisos de enfermería del 23/12/2026, con sus fichas."""
    crudo = json.loads((Path(__file__).parent / "datos" / "avisos_enfermeria.json")
                       .read_text(encoding="utf-8"))
    for c in crudo["items"]:
        item = Item(**{**c, "fecha": date.fromisoformat(c["fecha"]),
                       "first_seen_at": datetime.fromisoformat(c["first_seen_at"])})
        base.save(item)
        base.update_enrichment(item)
    for k, datos in crudo["fichas"].items():
        base.guardar_ficha(k, "", datos)


def _muchas(base):
    """54 abiertas, con nombres largos: las que tuvo docencia el día que más."""
    for n in range(54):
        item = Item(
            source="boe", url=f"https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-{n}",
            titulo=f"Enfermero/a Especialista en Enfermería del Trabajo, convocatoria {n}",
            fecha=HOY - timedelta(days=n % 9), categoria="oposicion",
            first_seen_at=datetime(2026, 12, 1, 9) + timedelta(hours=n),
            summary="Plaza de personal laboral fijo por concurso-oposición. " * 3,
            is_relevant=True, process_type="oposicion", fase="convocatoria", plazas=n + 1,
            organismo=f"Ayuntamiento de Villanueva de la Cañada número {n}",
            deadline_inscripcion=(HOY + timedelta(days=n)).isoformat(),
            requisitos_clave=["Título de Enfermería del Trabajo"], enriched_version=6)
        base.save(item)
        base.update_enrichment(item)


@pytest.fixture(scope="module")
def webs(tmp_path_factory):
    """`{día: (dirección, procesos vivos)}`, cada uno publicado como lo hace el bot."""
    sale, servidores = {}, []
    for dia, llena in zip(DIAS, (lambda base: None, _reales, _muchas)):
        carpeta = tmp_path_factory.mktemp("panel")
        publicar_panel.publicar(carpeta)
        base = Storage(carpeta / "seen.db")
        llena(base)
        base.anotar_lectura_con_datos("boe", HOY)
        (carpeta / "data").mkdir()
        dashboard._exportar_panel(base, carpeta / "data", AHORA)
        base.close()
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Callado, directory=str(carpeta)))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        servidores.append(servidor)
        vivos = json.loads((carpeta / "data" / "procesos.json").read_text(encoding="utf-8"))
        sale[dia] = f"http://127.0.0.1:{servidor.server_port}/", vivos
    yield sale
    for servidor in servidores:
        servidor.shutdown()


class _Callado(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# --- el navegador ----------------------------------------------------------

@pytest.fixture(scope="module")
def navegador():
    with pw.sync_playwright() as p:
        try:
            chromium = p.chromium.launch()
        except pw.Error as exc:
            if os.environ.get("PANEL_OBLIGATORIO"):
                raise
            pytest.skip(f"sin el Chromium de Playwright: {exc.message.splitlines()[0]}")
        yield chromium
        chromium.close()


@pytest.fixture
def abre(navegador):
    """Abre el panel. Al acabar no puede haber quedado ningún error en la consola."""
    contextos, errores = [], []

    def _abre(url, tam, quieto=False, antes=None):
        contexto = navegador.new_context(
            viewport={"width": tam[0], "height": tam[1]}, locale="es-ES",
            reduced_motion="reduce" if quieto else "no-preference")
        contextos.append(contexto)
        contexto.set_default_timeout(10_000)
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda e: errores.append(str(e)))
        pagina.on("console", lambda m: m.type == "error" and errores.append(m.text))
        pagina.clock.set_fixed_time(AHORA)
        if antes:
            pagina.add_init_script(antes)
        pagina.goto(url)
        return pagina

    _abre.errores = errores
    yield _abre
    for contexto in contextos:
        contexto.close()
    assert errores == []


# Lo que se sale por los lados, salvo lo que se desliza a propósito, lo que se corta con
# «…» en los teléfonos bajos o lo que solo se oye.
SE_SALE = """() => [...document.querySelectorAll('#app *')].filter((e) => {
  const r = e.getBoundingClientRect();
  const corta = e.parentElement.closest('.ahora, .quien');
  return r.width && r.height && !(corta && getComputedStyle(corta).textOverflow === 'ellipsis')
    && !e.closest('.tipos, .sr, svg, .ronda, [aria-hidden=true]') && (r.left < -1 || r.right > innerWidth + 1);
}).map((e) => `${e.tagName} ${e.id || e.className}: ${e.textContent.slice(0, 40)}`)"""


def _se_ve(pagina, que):
    """`que` está en la pantalla, con letras claras de verdad, y nada se sale por los lados."""
    pw.expect(pagina.locator("#app")).to_have_css("opacity", "1")
    e = pagina.locator(que).first
    pw.expect(e).to_be_visible()
    pw.expect(e).to_be_in_viewport()
    # Se espera a que acabe de entrar: la ficha llega deslizándose desde un lado.
    for _ in range(60):
        fuera = pagina.evaluate(SE_SALE)
        if not fuera and _letras(pagina.screenshot()) > 150:
            return
        pagina.wait_for_timeout(50)
    pytest.fail(f"{que}: se sale por los lados {fuera}" if fuera else f"{que}: pantalla en negro")


def _letras(png):
    """Puntos del color de las letras. La lluvia del fondo no llega: es verde y tenue."""
    r, g, b = Image.open(io.BytesIO(png)).convert("RGB").split()
    return ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: v > 140 and 255).histogram()[255]


def _recorre(pagina, vivos):
    """Todas las pantallas, tocando los botones."""
    ancha = pagina.viewport_size["width"] >= 900
    pw.expect(pagina.locator("#titular .sr")).to_have_text(re.compile(r"\w"))
    _se_ve(pagina, "#titular")
    _se_ve(pagina, "#nav")

    if vivos:
        elegidos = int(pagina.locator("#filtros [aria-pressed=true] b").inner_text()
                       if pagina.locator("#filtros").is_visible()
                       else pagina.locator(".punto").count())
        assert pagina.locator(".punto").count() == elegidos > 0
        if not ancha:  # en la ancha, el detalle ya está al lado
            pagina.get_by_role("button", name="Ver detalles").click()
        _se_ve(pagina, "#detalle h1")
        assert pagina.locator("#detalle h1 .sr").inner_text() in {p["titulo"] for p in vivos}
        pagina.get_by_role("button", name="¿Por qué me llega?").click()
        _se_ve(pagina, "#detalle .escena h1")
        pagina.get_by_role("button", name="< Volver").click()
        _se_ve(pagina, "#detalle #hoja h1")
        if not ancha:
            pagina.get_by_role("button", name="< Volver").click()
            pw.expect(pagina.locator("#detalle")).to_be_hidden()

    pagina.get_by_role("link", name="Lista", exact=True).click()
    _se_ve(pagina, "#busca")
    pw.expect(pagina.locator("#bloques .fila")).to_have_count(len(vivos))
    pagina.locator("#busca").fill("nada se llama así")
    pw.expect(pagina.locator("#bloques .nota")).to_contain_text("Nada con esas palabras")

    pagina.get_by_role("link", name="Pregunta", exact=True).click()
    pagina.get_by_role("button", name="¿Se ha leído todo?").click()
    pw.expect(pagina.locator("#voz .sr")).to_contain_text("Sí, las")
    _se_ve(pagina, "#voz")

    pagina.get_by_role("link", name="Radar", exact=True).click()
    _se_ve(pagina, "#titular")


# --- las pruebas -----------------------------------------------------------

@pytest.mark.parametrize("dia", DIAS)
@pytest.mark.parametrize("tam", ANCHOS, ids=lambda t: str(t[0]))
def test_se_ve_todo(webs, abre, dia, tam):
    url, vivos = webs[dia]
    assert bool(vivos) == (dia != "nada")
    _recorre(abre(url, tam), vivos)


@pytest.mark.parametrize("tam", [ANCHOS[1], ANCHOS[-1]], ids=lambda t: str(t[0]))
def test_con_reducir_movimiento(webs, abre, tam):
    url, vivos = webs["normal"]
    _recorre(abre(url, tam, quieto=True), vivos)


NO_DEJA_GUARDAR = """for (const k of ['localStorage', 'sessionStorage'])
  Object.defineProperty(window, k, { get() { throw new DOMException('no', 'SecurityError'); } });"""


@pytest.mark.parametrize("tam", [ANCHOS[1], ANCHOS[-1]], ids=lambda t: str(t[0]))
def test_donde_no_dejan_guardar_nada(webs, abre, tam):
    """El fallo del 22 al 24/12/2026: solo leer `sessionStorage` ya da error."""
    url, vivos = webs["normal"]
    _recorre(abre(url, tam, antes=NO_DEJA_GUARDAR), vivos)


@pytest.mark.parametrize("tam", [ANCHOS[1], ANCHOS[-1]], ids=lambda t: str(t[0]))
def test_los_enlaces_de_telegram_abren_su_ficha(webs, abre, tam):
    url, vivos = webs["normal"]
    p = vivos[-1]
    pagina = abre(f"{url}#p/{p['id']}", tam)
    pw.expect(pagina.locator("#detalle #hoja h1 .sr")).to_have_text(p["titulo"])
    _se_ve(pagina, "#detalle #hoja h1")
    pagina = abre(f"{url}#p/{p['id']}/porque", tam)
    pw.expect(pagina.locator("#detalle .escena .quien")).to_contain_text(p["titulo"])
    _se_ve(pagina, "#detalle .escena h1")


def test_sin_datos_lo_dice(webs, abre):
    pagina = abre(webs["nada"][0], ANCHOS[1])
    pagina.route("**/data/*", lambda r: r.abort())
    pagina.reload()
    pw.expect(pagina.locator("#titular")).to_have_text("No se han podido cargar los datos.")
    _se_ve(pagina, "#titular")
    abre.errores.clear()  # los de los ficheros que se le han quitado
