"""
Dónde están las bases de una convocatoria y cómo se abren (spec 006, fase 2).

El anuncio casi nunca trae lo que decide: el de San Fernando de Henares (22/12/2026)
no decía que piden carné de conducir. Las bases pueden estar dentro del anuncio, en
otro boletín que cita, en Convoca, un portal que comparten varios ayuntamientos, en
la ficha de una subvención o en la dirección que escribe.

Solo se abre eso (R-012): https, direcciones públicas y 5 MB. Si una web dice que no,
no se insiste. Y si no está claro que sean las de ese anuncio, no se usan: en San
Fernando había tres procesos de enfermería a la vez.
"""
from __future__ import annotations

import ipaddress
import json
import logging
import re
import socket
import time
import xml.etree.ElementTree as ET
from datetime import date
from html import unescape
from typing import NamedTuple, Optional
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from vigia.clausulas import apartados, objeto, son_bases
from vigia.config import USER_AGENT, normalize
from vigia.extractor import extract
from vigia.plazos import MESES
from vigia.sources._pdf import leer_documento
from vigia.sources.base import RawItem, con_reintento, motivo_antirobots
from vigia.sources.bocm import PAUSA_PDF_S, BOCMSource
from vigia.sources.boe import BOE_SUMARIO_URL
from vigia.sources.codem import _SELECTOR_CUERPO_FICHA

logger = logging.getLogger(__name__)

MAX_BYTES = 5 * 1024 * 1024
SEGUNDOS = 10
DIAS_ANTES, DIAS_DESPUES = 60, 15   # las bases salen antes que su anuncio, o casi a la vez

NO_DICE = "el anuncio no dice dónde están"
NO_ABRE = "están en una web que no puedo abrir"
BUSCAR = "hay que buscarlas en la web que da el anuncio"
RESUMEN = "en el boletín solo sale un resumen"
VARIAS = "en esa web hay varias y no sé cuáles son las de este anuncio"
ILEGIBLES = "las he encontrado, pero no sé leerlas"


class Bases(NamedTuple):
    """Sin `texto` no se han leído; `motivo`, por qué, con las palabras del aviso."""
    url: Optional[str]
    texto: str = ""
    motivo: str = ""
    corrige: Optional[date] = None   # el anuncio solo corrige la convocatoria de ese día
    falta: bool = False              # la web no ha contestado: mañana puede que sí
    extracto: str = ""               # sin bases, el del otro boletín: el de Getafe da el sueldo


class Anuncio(NamedTuple):
    titulo: str
    url: str
    fecha: date
    texto: str
    direcciones: list
    citado: bool = False   # el que cita otro anuncio: de ahí ya no se salta a otro boletín


# ---------------------------------------------------------------------------
# Abrir
# ---------------------------------------------------------------------------

class Rechazo(Exception):
    """No se puede abrir, y mañana tampoco: no se insiste."""


def _permitida(url: str) -> bool:
    """Solo https, sin usuario ni puertos raros, y hacia internet, nunca a la red de
    dentro: las direcciones las escriben otros."""
    try:
        u = urlsplit(url)
        if (u.scheme != "https" or not u.hostname or u.username is not None
                or u.port not in (None, 443)):
            return False
    except ValueError:
        return False
    sitios = socket.getaddrinfo(u.hostname, 443, type=socket.SOCK_STREAM)
    return all(ipaddress.ip_address(s[4][0]).is_global for s in sitios)


def abrir(url: str, **cabeceras) -> bytes:
    """El contenido de una dirección. `Rechazo` si no se puede; un fallo de red o de
    la web, que puede arreglarse solo, sale como lo que es (`OSError`)."""
    return con_reintento(lambda: _abrir(url, cabeceras))[1]


def misma_web(una: str, otra: str) -> bool:
    """¿Son del mismo sitio? `sede.comunidad.madrid` y `www.comunidad.madrid`, sí. Dentro de
    `gob.es`, cada ministerio es uno."""
    a, b = (partes[-3 if re.search(r"\b(?:gob|com|org|edu)\.es$", ".".join(partes)) else -2:]
            for partes in ((urlsplit(u).hostname or "").split(".") for u in (una, otra)))
    return a == b != [""]


def _de_muchas(url: str) -> bool:
    """Una lista o una portada, como la de RTVE."""
    u = urlsplit(url)
    return bool(u.fragment) or not (u.path.strip("/") or u.query)


def su_pagina(url: str) -> str:
    """El texto de la página de un anuncio. "" si no es solo suya: lo que diga puede ser de
    otra plaza. Las de SPMAS, desde el 29/12/2026, acaban en la lista de su portal nuevo."""
    if _de_muchas(url):
        return ""
    acaba, contenido = con_reintento(lambda: _abrir(url, {}))
    return _texto(contenido) if misma_web(acaba, url) and not _de_muchas(acaba) else ""


def _abrir(url: str, cabeceras: dict) -> tuple:
    """`(dónde acaba, lo que hay)`."""
    tope = time.monotonic() + 6 * SEGUNDOS
    for _ in range(5):  # cada salto se comprueba igual que el primero
        if not _permitida(url):
            raise Rechazo(f"no es una dirección que se pueda abrir: {url}")
        # Al BOE y al BOCM, la misma paciencia que les tiene el resto del bot.
        r = requests.get(url, headers={"User-Agent": USER_AGENT, **cabeceras},
                         timeout=SEGUNDOS * (3 if urlsplit(url).hostname in _BOLETINES else 1),
                         stream=True, allow_redirects=False)
        try:
            if r.is_redirect:
                url = urljoin(url, r.headers["location"])
                continue
            if motivo_antirobots(r) or 400 <= r.status_code < 500:
                raise Rechazo(f"{url} contesta {r.status_code}")
            r.raise_for_status()
            cuerpo = bytearray()
            for trozo in r.iter_content(65536):
                cuerpo += trozo
                if len(cuerpo) > MAX_BYTES or time.monotonic() > tope:
                    raise Rechazo(f"{url} pesa demasiado")
            return url, bytes(cuerpo)
        finally:
            r.close()
    raise Rechazo(f"{url} da demasiadas vueltas")


_DIRECCION_RE = re.compile(r"(?:https?://|\bwww\.)[^\s<>()«»“”\"]+", re.I)
_DE_LAS_BASES_RE = re.compile(r"\bbases\b|convocatoria|\bintegr|\bcompleto")
_BOLETINES = ("boe.es", "www.boe.es", "bocm.es", "www.bocm.es")


def direcciones(texto: str, html: str = "") -> list:
    """Las que un anuncio escribe al hablar de sus bases, con https. El BOCM recorta
    las largas («…/empleados-publicos/...»): la entera está en el enlace."""
    enlaces, out = [unescape(e) for e in re.findall(r'href="(https?://[^"]+)"', html)], []
    for frase in re.split(r"\.\s", " ".join(texto.split())):
        if not _DE_LAS_BASES_RE.search(normalize(frase)):
            continue
        for escrita in _DIRECCION_RE.findall(frase):
            url = escrita.rstrip(".,;:…")
            if escrita.endswith(("..", "…")):
                url = next((e for e in enlaces if e.startswith(url)), url)
            url = re.sub(r"^(?:http://|(?=www\.))", "https://", url, flags=re.I)
            if url not in out and urlsplit(url).hostname not in _BOLETINES:
                out.append(url)
    return out


def _texto(contenido: bytes) -> str:
    """El texto, con cada párrafo en su línea. Una frase no se corta donde la web cambia
    de letra: el BOE escribe «concu<span>rso-op</span>osición», y así no hay quien la
    encuentre después."""
    if contenido.lstrip()[:5] == b"%PDF-":
        return leer_documento(contenido)
    sopa = BeautifulSoup(contenido, "lxml")
    raiz = sopa.select_one("#textoxslt") or sopa.body or sopa
    for x in raiz.select("script, style, noscript, header, footer, nav"):
        x.decompose()
    for x in raiz.find_all(string=True):
        x.replace_with(re.sub(r"\s+", " ", x))
    for x in raiz.select("p, div, li, tr, td, th, dt, dd, br, h1, h2, h3, h4, h5, h6"):
        x.insert_before("\n")
        x.insert_after("\n")
    return "\n".join(s.strip() for s in raiz.get_text().split("\n") if s.strip())


def anuncio(item) -> str:
    """El texto de un anuncio del BOE o del BOCM."""
    return _texto(abrir(item.url))


def _anuncio(titulo: str, url: str, fecha: date, citado: bool = False) -> Anuncio:
    contenido = abrir(url)
    texto = _texto(contenido)
    return Anuncio(titulo, url, fecha, texto,
                   direcciones(texto, contenido.decode("utf-8", "replace")), citado)


# ---------------------------------------------------------------------------
# ¿Son las de este anuncio?
# ---------------------------------------------------------------------------

_REGIMENES = {
    "laboral": re.compile(r"\bpersonal laboral\b|\blaboral (?:fijo|temporal|indefinido)"),
    "funcionario": re.compile(r"\bfuncionari[oa]s? de carrera\b|\bescala de administracion"),
    "estatutario": re.compile(r"\bestatutari"),
}


def _mismo_regimen(uno: str, otro: str) -> bool:
    """Falso solo si los dos lo dicen y no coinciden."""
    a, b = ({k for k, r in _REGIMENES.items() if r.search(normalize(t))} for t in (uno, otro))
    return not a or not b or bool(a & b)


def _del_perfil(texto: str) -> bool:
    return extract(RawItem(source="bases", url="", title=texto[:300], date=date.today(),
                           text=texto[:6000])) is not None


def _leidas(a: Anuncio, url: str, texto: str) -> Optional[Bases]:
    """Las bases, si lo son y son de la misma plaza."""
    partes = apartados(texto)
    if not son_bases(partes):
        return None
    que = objeto(partes)
    return Bases(url, texto) if _mismo_regimen(a.texto, que) and _del_perfil(texto) else None


# ---------------------------------------------------------------------------
# Subvenciones: la Base de Datos Nacional. El extracto cita su número:
# «BDNS(Identif.):945687».
# ---------------------------------------------------------------------------

_BDNS = "https://www.infosubvenciones.es/bdnstrans/api/convocatorias"
_BDNS_FICHA = "https://www.infosubvenciones.es/bdnstrans/GE/es/convocatoria/"
_NUMERO_RE = re.compile(r"\bBDNS\s*\(\s*Identif\.?\s*\)\s*[:.]?\s*(\d{5,7})\b", re.IGNORECASE)
_EXTRACTO_RE = re.compile(r"\W*extracto de\b", re.IGNORECASE)


def es_subvencion(titulo: str) -> bool:
    """Las subvenciones salen en el boletín como «Extracto de la Resolución…»."""
    return bool(_EXTRACTO_RE.match(titulo))


def cierre_de_subvencion(texto: str) -> Optional[str]:
    """El día en que cierra (AAAA-MM-DD) según su ficha oficial. None si el anuncio no
    cita ninguna, si la ficha no trae el día o si no contesta.

    El BOE publica un extracto con el plazo en días. Contados, los 15 días hábiles de
    los profesores visitantes acababan el 24/12/2026; la ficha pone el 28, porque el 7
    fue festivo en Madrid y aquí solo se cuentan los nacionales."""
    numero = _NUMERO_RE.search(texto)
    if not numero:
        return None
    try:
        r = requests.get(_BDNS, params={"vpd": "GE", "numConv": numero.group(1)},
                         headers={"User-Agent": USER_AGENT}, timeout=15)
        r.raise_for_status()
        return date.fromisoformat(r.json()["fechaFinSolicitud"]).isoformat()
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        logger.warning("Sin fecha en la ficha de la subvención %s: %s", numero.group(1), exc)
        return None


def _en_subvenciones(a: Anuncio) -> Optional[Bases]:
    numero = _NUMERO_RE.search(a.texto)
    if not numero:
        return None
    ficha = _BDNS_FICHA + numero.group(1)
    docs = json.loads(abrir(f"{_BDNS}?vpd=GE&numConv={numero.group(1)}")).get("documentos") or []
    # Hay una copia por lengua: la que lo diga, en español.
    docs.sort(key=lambda d: "espanol" not in normalize(d.get("descripcion") or ""))
    for d in docs[:2]:
        url = f"{_BDNS}/documentos?idDocumento={int(d['id'])}"
        texto = _texto(abrir(url))
        if son_bases(apartados(texto)):  # las de ese número: no hay más que comprobar
            return Bases(ficha, texto)
    return Bases(ficha, motivo=ILEGIBLES if docs else "hay que buscarlas en su ficha oficial")


# ---------------------------------------------------------------------------
# Convoca: el portal que comparten varios ayuntamientos
# ---------------------------------------------------------------------------

_CONVOCA = "https://apigw.convoca.online/"
_PORTAL_RE = re.compile(r"https://[\w-]+\.convoca\.online", re.I)
_NO_SON_BASES_RE = re.compile(r"\banuncio|rectific|correccion|modificacion|\banexo|solicitud")


def _es(valor) -> str:
    """Convoca da cada texto por idiomas, y a veces vacío: {"es-ES": "BASES"} o {}."""
    if isinstance(valor, dict):
        valor = valor.get("es-ES") or next(iter(valor.values()), "")
    return valor or ""


def _palabras(texto: str) -> set:
    return {p[:5] for p in re.findall(r"[a-z]{4,}", normalize(texto))}


def elegir_en_convoca(a: Anuncio, docs: list, ofertas: list) -> Optional[dict]:
    """El documento con las bases de ese anuncio. None si no está claro cuál es."""
    dicho, objetos = _palabras(a.texto), {_es(o.get("title")): _es(o.get("description"))
                                          for o in ofertas}
    suyas: dict = {}
    for d in docs:
        proceso = _es(d.get("processTitle"))
        nombre = normalize(f"{_es(d.get('name'))} {_es(d.get('description'))}")
        dias = (date.fromisoformat(d["publicationDate"][:10]) - a.fecha).days
        que = f"{proceso}. {objetos.get(proceso, '')}"
        if ("bases" in nombre and not _NO_SON_BASES_RE.search(nombre)
                and -DIAS_ANTES <= dias <= DIAS_DESPUES
                and _palabras(proceso) <= dicho
                and _mismo_regimen(a.texto, que) and _del_perfil(que)):
            suyas.setdefault(proceso, []).append(d)
    # «Enfermero/a (contrato relevo)» antes que «Enfermero/a»: la que más concreta. Si
    # hay dos igual de concretas, o dos documentos de la misma, ninguna.
    orden = sorted(suyas, key=lambda p: -len(_palabras(p)))
    if not orden or len(suyas[orden[0]]) > 1 or (
            len(orden) > 1 and len(_palabras(orden[0])) == len(_palabras(orden[1]))):
        return None
    return suyas[orden[0]][0]


def _en_convoca(a: Anuncio) -> Optional[Bases]:
    portal = _PORTAL_RE.search(a.texto)
    if not portal:
        return None
    portal = portal.group(0).lower()
    de_alli = {"Origin": portal, "Referer": portal + "/"}
    docs, ofertas = (json.loads(abrir(f"{_CONVOCA}api/{q}", **de_alli))
                     for q in ("publications/100", "calls"))
    doc = elegir_en_convoca(a, docs, ofertas)
    if not doc:
        return Bases(portal, motivo=VARIAS)
    url = doc.get("externalUrl") or f"{_CONVOCA}{doc['url']}?origin={portal}"
    texto = _texto(abrir(url, **de_alli))
    return _leidas(a, url, texto) or Bases(url, motivo=ILEGIBLES)


# ---------------------------------------------------------------------------
# Otro boletín
# ---------------------------------------------------------------------------

# «En el «Boletín Oficial de Gipuzkoa» número 114, de 19 de junio de 2026, se han
# publicado las bases…». A veces falta el número o pone «del día».
_CITA_RE = re.compile(
    r"((?:bolet[ií]n?|butllet[ií]|diario?) oficial de(?:l| la| las)? [^»”\",;()\d]{3,60}?)\s*[»”\"]?"
    r"\s*(?:\([A-Z]{2,7}\)\s*)?,?\s*(?:n[uú]mero\s*(\d+)\s*,?\s*)?"
    r"(?:del?|el)\s+(?:d[ií]a\s+|fecha\s+(?:de\s+)?)?"
    rf"(\d{{1,2}}) de ({'|'.join(MESES)}) de (\d{{4}})", re.I)
_PAGINAS = {  # la de cada número
    "boletin oficial de la comunidad de madrid": "https://www.bocm.es/boletin/bocm-{d:%Y%m%d}-{n}",
    "boletin oficial de gipuzkoa":
        "https://egoitza.gipuzkoa.eus/gao-bog/castell/bog/{d:%Y/%m/%d}/bc{d:%y%m%d}.htm",
}


def _pagina(nombre: str, numero: Optional[str], dia: date) -> Optional[str]:
    """La de ese número del boletín, si se sabe cómo son las suyas."""
    pagina = _PAGINAS.get(normalize(nombre))
    if not pagina or not numero and "{n}" in pagina:
        return None
    return pagina.format(d=dia, n=numero)


_SITIO_RE = re.compile(r"\b(?:ayuntamiento|mancomunidad|concejo)(?: de| del)? ([^,(]+)", re.I)
_CORRIGE_RE = re.compile(r"\b(?:corrig|correccion|rectific|modific|ampli[aeo])")


def boletin_citado(texto: str, publicado: date, corrige: bool = False) -> Optional[tuple]:
    """`(nombre, número o "", día)` del boletín donde dice que están las bases. El BOE
    lo citan todos, por las leyes: cuenta si el anuncio corrige una convocatoria."""
    una = re.sub(r"\bn[uú]m\.\s*", "número ", " ".join(texto.split()), flags=re.I)
    for frase in re.split(r"\.\s", una):
        plano = normalize(frase)
        if "publi" not in plano or not re.search(r"\bbases\b(?! generales)|\bconvoca", plano):
            continue
        for nombre, numero, d, mes, anio in _CITA_RE.findall(frase):
            try:
                dia = date(int(anio), MESES.index(mes.lower()) + 1, int(d))
            except ValueError:  # 31 de febrero
                continue
            if ("estado" not in nombre.lower() or corrige) and (
                    0 <= (publicado - dia).days <= 365):
                return nombre.strip(), numero, dia
    return None


_GENERALES_RE = re.compile(
    rf"\bbases generales\b(?:[^.;]{{0,300}}?{_CITA_RE.pattern}|[^.;]{{0,40}}?\bayuntamiento\b)", re.I)


def generales(texto: str) -> Optional[dict]:
    """`{t, u}`: dónde están las bases generales a las que remiten estas, que no se leen
    (R39): las de Donostia dejan ahí la tasa. None si no remiten a ninguna."""
    m = _GENERALES_RE.search(" ".join(texto.split()))
    if not m:
        return None
    nombre, numero, dia, mes, anio = m.groups()
    if not nombre:
        return {"t": "las de su ayuntamiento"}
    out = {"t": f"las del {nombre.strip()}" + (f", número {numero}," if numero else "")
                + f" de {int(dia)} de {mes.lower()} de {anio}"}
    try:
        out["u"] = _pagina(nombre.strip(), numero,
                           date(int(anio), MESES.index(mes.lower()) + 1, int(dia)))
    except ValueError:  # 31 de febrero
        pass
    return {k: v for k, v in out.items() if v}


def _bocm(a: Anuncio, dia: date) -> list:
    contenido, sitio = BOCMSource()._fetch_edicion(dia), _SITIO_RE.search(a.titulo)
    out = []
    for d in ET.fromstring(contenido).iter("disposicion") if contenido else ():
        titulo = normalize(d.findtext("titulo") or "")
        # «– Getafe. Ofertas de empleo. Proceso selectivo»: del sitio, y de empleo.
        if (normalize(sitio.group(1)) in titulo if sitio else _del_perfil(titulo)) and re.search(
                r"empleo|personal|selectiv|convoca|plaza|bases", titulo):
            out.append((d.findtext("titulo"), d.findtext("url_html")))
    return out


def _gipuzkoa(a: Anuncio, dia: date) -> list:
    indice, out = _PAGINAS["boletin oficial de gipuzkoa"].format(d=dia), []
    for li in BeautifulSoup(abrir(indice), "html.parser").select("ul.anuncios > li"):
        titulo, enlace = li.select_one(".titulo_anuncio"), li.select_one("a.descarga_html[href]")
        titulo = " ".join(titulo.get_text().split()) if titulo else ""
        if enlace and _del_perfil(titulo):
            out.append((titulo, urljoin(indice, enlace["href"])))
    return out


def _boe(a: Anuncio, dia: date) -> list:
    """La convocatoria que corrige: todo su título está en el de la corrección."""
    def anuncios(nodo):
        if isinstance(nodo, dict):
            if "titulo" in nodo and "url_html" in nodo:
                yield nodo["titulo"], nodo["url_html"]
            nodo = list(nodo.values())
        for x in nodo if isinstance(nodo, list) else ():
            yield from anuncios(x)

    sumario = json.loads(abrir(BOE_SUMARIO_URL.format(fecha=f"{dia:%Y%m%d}"),
                               Accept="application/json"))
    dicho = _palabras(a.titulo)
    return [(t, u) for t, u in anuncios(sumario)
            if "convoca" in normalize(t) and _palabras(t) <= dicho]


_INDICES = {"boletin oficial de la comunidad de madrid": _bocm,
            "boletin oficial de gipuzkoa": _gipuzkoa,
            "boletin oficial del estado": _boe}


def _en_boletin(a: Anuncio) -> Optional[Bases]:
    corrige = bool(_CORRIGE_RE.search(normalize(a.titulo)))
    citado = None if a.citado else boletin_citado(a.texto, a.fecha, corrige)
    if not citado:
        return None
    nombre, numero, dia = citado
    # De los demás boletines, cada uno con su web, se dice cuál es. Y del que no contesta.
    no = Bases(_pagina(nombre, numero, dia), motivo=f"están en el {nombre}" + (
        f", número {numero}," if numero else "") + (
        f" de {dia.day} de {MESES[dia.month - 1]} de {dia.year}"))
    buscar_en = _INDICES.get(normalize(nombre))
    suyos = []
    try:
        for n, (titulo, url) in enumerate(buscar_en(a, dia)[:5] if buscar_en else ()):
            if n:
                time.sleep(PAUSA_PDF_S)  # lo que pide el BOCM entre una página y otra
            otro = _anuncio(titulo, url, dia, citado=True)
            if _del_perfil(f"{titulo}\n{otro.texto}") and (
                    _leidas(a, url, otro.texto) or not son_bases(apartados(otro.texto))):
                suyos.append(otro)
    except (Rechazo, OSError) as exc:
        logger.warning("bases: %s", str(exc)[:200])
        return no._replace(falta=not isinstance(exc, Rechazo))
    if len(suyos) != 1:
        return no
    b = _buscar(suyos[0])
    return b._replace(url=b.url or suyos[0].url, corrige=dia if corrige else None,
                      motivo=RESUMEN if b.motivo == NO_DICE else b.motivo,
                      extracto="" if b.texto else suyos[0].texto)


# ---------------------------------------------------------------------------
# La dirección que escribe el anuncio
# ---------------------------------------------------------------------------

def _en_la_web(a: Anuncio) -> Optional[Bases]:
    """Casi todos los ayuntamientos dan su portada o una lista: solo valen si lo que
    se abre son ya las bases."""
    no = None
    for url in a.direcciones[:3]:
        try:
            texto = _texto(abrir(url))
        except (Rechazo, OSError) as exc:
            logger.info("bases: %s", str(exc)[:200])
            no = no or Bases(url, motivo=NO_ABRE, falta=not isinstance(exc, Rechazo))
            continue
        b = _leidas(a, url, texto)
        if b:
            return b
        if not no or no.motivo == NO_ABRE:
            no = Bases(url, motivo=BUSCAR)
    return no


def _buscar(a: Anuncio) -> Bases:
    if son_bases(apartados(a.texto)):
        return Bases(a.url, a.texto)
    no = None
    for buscar_en in (_en_subvenciones, _en_convoca, _en_boletin, _en_la_web):
        b = buscar_en(a)
        if b and b.texto:
            return b
        no = no or b
    return no or Bases(None, motivo=NO_DICE)


_ABIERTO: dict = {}   # en esta vuelta: dirección del anuncio → (sus bases, su texto)


def buscar(item) -> Bases:
    """Las bases de un anuncio del BOE o del BOCM, o por qué no se han podido leer."""
    a = _anuncio(item.titulo, item.url, item.fecha)
    b = _buscar(a)
    _ABIERTO[item.url] = b, a.texto
    return b


def del_colegio(item) -> Optional[Bases]:
    """Las que enlaza una noticia del Colegio de Enfermería: «BASES DE LA CONVOCATORIA
    PINCHANDO AQUÍ». None si no enlaza ninguna: una oferta de empresa no las tiene."""
    ficha = BeautifulSoup(abrir(item.url), "lxml").select_one(_SELECTOR_CUERPO_FICHA)
    enlaces = {re.sub("^http://", "https://", urljoin(item.url, x["href"])): normalize(x.get_text())
               for x in (ficha.select("a[href]") if ficha else ())}
    suyos = sorted((u for u, t in enlaces.items() if re.search(r"\bbases\b|\bconvocatoria\b", t)),
                   key=lambda u: "bases" not in enlaces[u])
    a = Anuncio(item.titulo, item.url, item.fecha, _texto(str(ficha or "").encode()), suyos)
    b = _en_la_web(a)
    if b and b.motivo == BUSCAR and b.url.lower().endswith(".pdf"):
        b = b._replace(motivo=ILEGIBLES)
    _ABIERTO[item.url] = b or Bases(None), a.texto
    return b


def con_su_anuncio(item) -> tuple:
    """`(las bases, el texto del anuncio)`. Lo que se acaba de abrir no se pide otra vez."""
    if item.url not in _ABIERTO:
        (del_colegio if item.source == "codem" else buscar)(item)
    return _ABIERTO.pop(item.url)
