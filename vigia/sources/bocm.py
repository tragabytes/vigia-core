"""
Fuente BOCM: XML sumario diario + descarga selectiva de PDFs.

Estrategia (validada con datos reales el 25/04/2026):
  1. Scrape /ultimo-bocm para obtener la URL del XML del día
  2. Parsear el XML sumario (estructura: sumario/diario/secciones/seccion/apartado/organismo/disposicion)
  3. Comprobar títulos contra keywords
  4. Para disposiciones de la sección "B) Autoridades y Personal" de organismos
     sanitarios (SERMAS, Consejería de Sanidad) cuyo título NO hace match pero
     que contiene "concurso", "proceso selectivo" o "convocatoria" + "especialista" /
     "personal sanitario": descargar el PDF y extraer texto de las primeras 3 páginas

  5. Ayuntamientos: el sumario solo dice «GETAFE» y «Getafe. Ofertas de empleo.
     Proceso selectivo», sin la categoría. Se abre el PDF de todos los anuncios
     de empleo de la sección de ayuntamientos (unos 6 al día)

Descubrimiento de la edición: la web sirve el XML POR LA FECHA de la URL; el
número del final se ignora (comprobado el 22/12/2026: con cualquier número
devuelve la misma edición, y 404 si ese día no hubo). Por eso no hace falta
adivinar el número, y se comprueba siempre que la edición recibida es la pedida.

Hallazgo clave (18/03/2024, BOCM-20240318-17):
  El título del sumario dice "categorías de personal sanitario del Grupo A, Subgrupo A2"
  pero el PDF contiene "en Enfermería del Trabajo" en el cuerpo del documento.
"""
from __future__ import annotations

import logging
import re
import time
from datetime import date, timedelta
from xml.etree import ElementTree as ET

import requests

from vigia.config import FAST_KEYWORDS, normalize
from vigia.sources.boe import UNIV_STAFF_TITLE_KEYWORDS
from vigia.sources._pdf import download_and_extract_pdf
from vigia.sources.base import RawItem, Source, con_reintento

logger = logging.getLogger(__name__)

BOCM_HOME = "https://www.bocm.es"
BOCM_ULTIMO = "https://www.bocm.es/ultimo-bocm"
BOCM_XML_PATTERN = (
    "https://www.bocm.es/boletin/CM_Boletin_BOCM/{year}/{month:02d}/{day:02d}/"
    "BOCM-{year}{month:02d}{day:02d}{num:03d}.xml"
)

# Organismos relevantes que justifican descargar el PDF de la disposición
# para buscar la especialidad en el cuerpo del documento (minúsculas sin tildes).
# Ampliado para cubrir empresas públicas con servicio de prevención propio
# (FNMT, EMT, Canal de Isabel II, Metro Madrid) y ayuntamientos grandes de
# la Comunidad de Madrid donde puede haber Enfermería del Trabajo.
HEALTH_ORGS = [
    # Sanidad / SERMAS
    "consejeria de sanidad",
    "sermas",
    "servicio madrileno de salud",
    "hospital",
    "gerencia",
    "agencia sanitaria",
    # Residencias y centros de la AMAS: el puesto de Coordinador de Enfermería
    # del BOCM-20260807-9 pedía la especialidad y no se abrió.
    "consejeria de familia",
    # Organismos Públicos de Investigación con servicio de prevención propio
    "isciii",
    "instituto de salud carlos iii",
    "ciemat",
    "iac",
    "instituto de astrofisica de canarias",
    "csic",
    "consejo superior de investigaciones cientificas",
    "inia",
    "instituto nacional de investigacion y tecnologia agraria",
    "ieo",
    "instituto espanol de oceanografia",
    # Empresas públicas con servicio de prevención propio
    "canal de isabel",
    "metro de madrid",
    "casa de la moneda",
    "fabrica nacional de moneda",
    "fnmt",
    "empresa municipal de transportes",
    "emt",
    # Empresas públicas estatales con servicio médico/SP propio: convocan
    # plazas de Enfermería del Trabajo / de Empresa periódicamente.
    "rtve",
    "radio y television espanola",
    "renfe",
    "renfe operadora",
    "adif",
    "administrador de infraestructuras ferroviarias",
    "navantia",
    "aena",
    "correos",
    "sociedad estatal correos",
    "paradores",
    "paradores de turismo",
    "loterias y apuestas",
    # OJO: los nombres de ayuntamiento que siguen no casan con el sumario, que
    # los llama «GETAFE» a secas dentro de «III. ADMINISTRACIÓN LOCAL
    # AYUNTAMIENTOS»: hasta el 22/12/2026 no se abrió ninguno. Los anuncios
    # municipales se reconocen por la sección (_es_empleo_municipal); la lista
    # se queda por si un organismo viniera con el nombre largo.
    # Grandes ayuntamientos de la Comunidad de Madrid (>100k hab.)
    "ayuntamiento de mostoles",
    "ayuntamiento de alcala de henares",
    "ayuntamiento de fuenlabrada",
    "ayuntamiento de leganes",
    "ayuntamiento de getafe",
    "ayuntamiento de alcorcon",
    "ayuntamiento de torrejon",
    "ayuntamiento de parla",
    "ayuntamiento de alcobendas",
    # Corredor A-6 (noroeste): municipios medianos sin boletín propio
    "ayuntamiento de las rozas",
    "ayuntamiento de pozuelo",
    "ayuntamiento de majadahonda",
    "ayuntamiento de boadilla",
    "ayuntamiento de collado villalba",
    "ayuntamiento de villanueva de la canada",
    "ayuntamiento de villanueva del pardillo",
    "ayuntamiento de galapagar",
    "ayuntamiento de torrelodones",
    "ayuntamiento de san lorenzo",
    "ayuntamiento de el escorial",
    "ayuntamiento de guadarrama",
    # Corredor A-5 (suroeste): los grandes ya están arriba (Móstoles, Alcorcón)
    "ayuntamiento de arroyomolinos",
    "ayuntamiento de navalcarnero",
    "ayuntamiento de villaviciosa de odon",
]

# Palabras en el título que justifican descargar el PDF
PDF_TRIGGER_WORDS = [
    "concurso de meritos",
    "proceso selectivo",
    "convocatoria proceso selectivo",
    "convocatoria",
    "bolsa de empleo",
    # Títulos sin la palabra «convocatoria» y sin la categoría: «se convoca para
    # su cobertura interina un puesto de trabajo en esta Consejería de Sanidad».
    "puesto interino",
    "cobertura interina",
    "oferta de empleo",
]

# Anuncios de empleo de los ayuntamientos y mancomunidades. El epígrafe del
# BOCM es fijo («X. Ofertas de empleo. …»); «Personal. …» es sobre todo
# nombramientos y plantillas, y solo interesa si anuncia una bolsa o plazas.
_EMPLEO_MUNICIPAL_RE = re.compile(
    r"\bofertas? de empleo\b"
    r"|\bpersonal\b.{0,60}\b(?:bolsa|convocatoria|bases|proceso selectivo)\b"
)

# Licitaciones y subvenciones: dicen «convocatoria» pero no son empleo. Eran uno
# de cada cinco PDFs abiertos en 2026 (611 de 3.338).
_NO_ES_EMPLEO_RE = re.compile(
    r"^\W*(?:(?:extracto )?convocatoria (?:contrato|subvenciones|ayudas)"
    r"|concesion subvenciones)\b"
)

# Segundos entre un PDF y el siguiente, de uno en uno: es lo que pide la web en
# su robots.txt (`Crawl-delay: 10`), y si se le pide más rápido corta conexiones.
# En 2026 tocan 10 PDFs por edición (mediana; máximo 50): unos 2 minutos.
PAUSA_PDF_S = 10

_EDICION_RE = re.compile(r"BOCM-(\d{8})\d{3}\.xml", re.IGNORECASE)


def _es_empleo_municipal(seccion: str, titulo_norm: str) -> bool:
    """¿Es un anuncio de empleo de un ayuntamiento? Su título no dice la
    categoría, así que hay que abrir el PDF para saberlo."""
    return (
        "administracion local" in normalize(seccion)
        and _EMPLEO_MUNICIPAL_RE.search(titulo_norm) is not None
    )


def _es_edicion_de(content: bytes, target: date) -> bool:
    """¿El sumario recibido es el de `target`? Antes, al pedir el de ayer se
    leía el de hoy y se guardaba con la fecha de ayer."""
    return f"BOCM-{target:%Y%m%d}".encode() in content[:1000]


class BOCMSource(Source):
    name = "bocm"
    probe_url = BOCM_ULTIMO  # /ultimo-bocm: la portada del último boletín

    def fetch(self, since_date: date) -> list[RawItem]:
        items: list[RawItem] = []
        for delta in range((date.today() - since_date).days + 1):
            target = since_date + timedelta(days=delta)
            if target.weekday() == 6:
                continue  # el BOCM sale de lunes a sábado
            try:
                items.extend(self._fetch_day(target))
            except Exception as exc:
                logger.warning("BOCM %s error: %s", target, exc)
                self.last_errors.append(f"{target}: {exc}")
        return items

    def _fetch_day(self, target: date) -> list[RawItem]:
        content = self._fetch_edicion(target)
        if content is None:
            logger.info("BOCM: sin edición para %s", target)
            return []
        return self._parse_contenido(content, target)

    def _fetch_edicion(self, target: date) -> bytes | None:
        """XML del sumario de `target`, o None si ese día no hubo boletín.

        Se pide por la fecha. Si la web dijera que no hay edición, se mira la
        portada antes de creerlo: si enlaza un XML de ese día es que las URLs
        han cambiado, y se usa ese enlace en vez de perder el boletín.
        """
        url = BOCM_XML_PATTERN.format(
            year=target.year, month=target.month, day=target.day, num=1,
        )
        resp = con_reintento(lambda: requests.get(
            url, headers=self._default_headers(), timeout=30,
        ))
        if resp.status_code != 404:
            resp.raise_for_status()
            if _es_edicion_de(resp.content, target):
                return resp.content
        if target >= date.today() - timedelta(days=1):
            enlace = self._xml_en_portada(target)
            if enlace:
                resp = requests.get(
                    enlace, headers=self._default_headers(), timeout=30
                )
                resp.raise_for_status()
                if _es_edicion_de(resp.content, target):
                    return resp.content
                raise ValueError(f"la portada enlaza {enlace}, que no es de ese día")
        return None

    def _xml_en_portada(self, target: date | None = None) -> str | None:
        """Enlace al XML en /ultimo-bocm (el de `target`, si se pide uno)."""
        from bs4 import BeautifulSoup

        resp = con_reintento(lambda: requests.get(
            BOCM_ULTIMO, headers=self._default_headers(), timeout=20,
        ))
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        for a in soup.find_all("a", href=True):
            m = _EDICION_RE.search(a["href"])
            if m and (target is None or m.group(1) == target.strftime("%Y%m%d")):
                href = a["href"]
                return href if href.startswith("http") else BOCM_HOME + href
        return None

    def probe_content_count(self) -> int:
        """Anuncios del último boletín, pedido POR LA FECHA como en `fetch`.

        Si la web dejara de servirlo así, `fetch` diría «sin edición» cada día
        sin dar error; esto lo saca en el probe."""
        enlace = self._xml_en_portada()
        if not enlace:
            return 0
        ymd = _EDICION_RE.search(enlace).group(1)
        content = self._fetch_edicion(
            date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:]))
        )
        if content is None:
            return 0
        return sum(1 for _ in ET.fromstring(content).iter("disposicion"))

    def _parse_xml(self, xml_url: str, target: date) -> list[RawItem]:
        resp = requests.get(xml_url, headers=self._default_headers(), timeout=30)
        resp.raise_for_status()
        return self._parse_contenido(resp.content, target)

    def _parse_contenido(self, content: bytes, target: date) -> list[RawItem]:
        try:
            root = ET.fromstring(content)
        except ET.ParseError as exc:
            logger.error("BOCM: error parseando el XML de %s: %s", target, exc)
            self.last_errors.append(f"{target}: XML ilegible ({exc})")
            return []

        # Primera pasada: qué hay y de qué hay que abrir el PDF.
        candidatos: list[tuple[str, str, str]] = []   # (título, url, pdf a abrir)
        seen_ids: set[str] = set()
        for disp in root.iter("disposicion"):
            id_elem = disp.find("identificador")
            if id_elem is None:
                continue
            item_id = id_elem.text or ""
            if item_id in seen_ids:
                continue
            seen_ids.add(item_id)

            titulo_elem = disp.find("titulo")
            titulo = (titulo_elem.text or "").strip() if titulo_elem is not None else ""
            # Para decidir si se abre el PDF, el título entero: el epígrafe de
            # la primera línea («Puesto interino») a veces es la única pista.
            titulo_completo = normalize(titulo)
            # El título puede tener un encabezado corto antes del '•'
            if "•" in titulo or "\n" in titulo:
                titulo = titulo.replace("•", "\n").split("\n", 1)[-1].strip()

            url_html_elem = disp.find("url_html")
            url_html = (url_html_elem.text or "") if url_html_elem is not None else ""
            url_pdf_elem = disp.find("url_pdf")
            url_pdf = (url_pdf_elem.text or "") if url_pdf_elem is not None else ""

            if any(kw in normalize(titulo) for kw in FAST_KEYWORDS):
                candidatos.append((titulo, url_html or url_pdf, ""))
                continue
            if url_pdf and self._hay_que_abrir(
                titulo_completo,
                self._find_organismo(root, item_id),
                self._find_seccion(root, item_id),
            ):
                candidatos.append((titulo, url_html or url_pdf, url_pdf))

        # Segunda pasada: los PDFs, de uno en uno y sin prisa.
        textos: list[str | None] = []
        abiertos = 0
        for _, _, url_pdf in candidatos:
            if url_pdf and abiertos:
                time.sleep(PAUSA_PDF_S)
            abiertos += bool(url_pdf)
            textos.append(self._texto_pdf(url_pdf))

        fallidos = sum(1 for t in textos if t is None)
        if fallidos:
            # Un PDF sin leer es un aviso que se puede perder: que se vea.
            self.last_errors.append(
                f"{target}: {fallidos} de {sum(1 for c in candidatos if c[2])} "
                "PDFs sin leer"
            )

        items: list[RawItem] = []
        for (titulo, url, _), pdf_text in zip(candidatos, textos):
            pdf_text = pdf_text or ""
            if not any(kw in normalize(f"{titulo} {pdf_text}") for kw in FAST_KEYWORDS):
                continue  # No hay nada relevante
            items.append(
                RawItem(
                    source=self.name,
                    url=url,
                    title=titulo,
                    date=target,
                    text=pdf_text,
                )
            )
        return items

    @staticmethod
    def _hay_que_abrir(titulo_norm: str, organismo: str, seccion: str) -> bool:
        """¿El título deja en duda la categoría y merece abrir el PDF?"""
        if _es_empleo_municipal(seccion, titulo_norm):
            return True
        if _NO_ES_EMPLEO_RE.search(titulo_norm):
            return False
        org_norm = normalize(organismo)
        relevante = any(kw in org_norm for kw in HEALTH_ORGS)
        # Universidades: solo personal no docente (mismo hueco y mismas
        # palabras que en el BOE).
        if not relevante and "universidad" in org_norm:
            relevante = any(kw in titulo_norm for kw in UNIV_STAFF_TITLE_KEYWORDS)
        return relevante and any(kw in titulo_norm for kw in PDF_TRIGGER_WORDS)

    def _texto_pdf(self, url_pdf: str) -> str | None:
        """Texto del PDF ("" si no hay que abrir ninguno); None si falló."""
        if not url_pdf:
            return ""
        try:
            return con_reintento(lambda: self._extract_pdf_text(url_pdf))
        except Exception as exc:
            logger.warning("BOCM: PDF sin leer %s: %s", url_pdf, exc)
            return None

    def _find_organismo(self, root: ET.Element, item_id: str) -> str:
        """Busca el nombre del organismo para un item_id dado."""
        for org in root.iter("organismo"):
            for disp in org:
                id_e = disp.find("identificador")
                if id_e is not None and id_e.text == item_id:
                    return org.get("nombre", "")
        return ""

    def _find_seccion(self, root: ET.Element, item_id: str) -> str:
        """Busca el nombre de la sección para un item_id dado."""
        for sec in root.iter("seccion"):
            for elem in sec.iter("disposicion"):
                id_e = elem.find("identificador")
                if id_e is not None and id_e.text == item_id:
                    return sec.get("nombre", "")
        return ""

    def _extract_pdf_text(self, pdf_url: str) -> str:
        """Descarga el PDF del BOCM y devuelve texto completo.

        `max_pages=None`: el keyword puede vivir más allá de la página
        30 (caso histórico: página 19 de 26). PDFs individuales son
        ~200-500 KB, el cap de 5 MB del helper sobra.
        """
        return download_and_extract_pdf(
            pdf_url,
            headers=self._default_headers(),
            timeout=30,
            max_pages=None,
        )
