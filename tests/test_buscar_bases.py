"""Encontrar las bases de un anuncio y abrir solo lo que se puede (spec 006, fase 2).

Lo que impiden, y cuándo se vio:
- leer las de otra plaza: el 22/12/2026 San Fernando de Henares tenía tres procesos de
  enfermería en el mismo portal (R30);
- insistir ante una web que ha dicho que no, o acabar en una dirección de dentro (R35).
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pytest
import requests

from vigia import bases
from vigia.sources.bocm import BOCMSource
from vigia.storage import Item

DATOS = Path(__file__).parent / "datos"
CONVOCA = json.loads((DATOS / "convoca_san_fernando.json").read_text(encoding="utf-8"))
RELEVO = (DATOS / "bocm_san_fernando.txt").read_text(encoding="utf-8")
FUNCIONARIO = (  # BOE-A-2026-24666
    "En el «Boletín Oficial de la Comunidad de Madrid» número 277, de 18 de noviembre de 2026, "
    "se han publicado las bases que han de regir la convocatoria para proveer:\n"
    "Una plaza de Enfermero/a, perteneciente a la escala de Administración Especial, subescala "
    "Técnica y clase Superior, por el sistema de oposición, en turno libre.")
DONOSTIA = (  # BOE-A-2026-23939
    "En el «Boletín Oficial de Gipuzkoa» número 114, de 19 de junio de 2026, se han publicado "
    "íntegramente las bases que han de regir la convocatoria para proveer:\n"
    "Una plaza de Enfermero/a de empresa, perteneciente a la escala de Administración Especial.")


# ---------------------------------------------------------------------------
# Abrir
# ---------------------------------------------------------------------------

class Respuesta:
    def __init__(self, codigo=200, cuerpo=b"<body>Bases</body>", destino=None):
        self.status_code, self.cuerpo = codigo, cuerpo
        self.is_redirect = destino is not None
        self.headers = {"location": destino} if destino else {}
        self.text = cuerpo.decode("utf-8", "replace")
        self.content = cuerpo

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def iter_content(self, n):
        return (self.cuerpo[i:i + n] for i in range(0, len(self.cuerpo), n))

    def close(self):
        pass


@pytest.fixture
def red(monkeypatch):
    """Internet de mentira: qué contesta cada dirección, dónde está cada nombre y qué
    se ha pedido."""
    estado = {"web": {}, "ip": {}, "pedidas": []}

    def get(url, **kw):
        boletin = bases.urlsplit(url).hostname in ("www.boe.es", "www.bocm.es")
        assert kw["timeout"] == (30 if boletin else 10) and kw["allow_redirects"] is False
        estado["pedidas"].append(url)
        return estado["web"].get(url, Respuesta())
    monkeypatch.setattr(bases.requests, "get", get)
    monkeypatch.setattr(bases.socket, "getaddrinfo", lambda nombre, *a, **k: [
        (2, 1, 6, "", (estado["ip"].get(nombre, "93.184.216.34"), 443))])
    return estado


def test_a_los_boletines_se_les_espera_mas(red):
    """Con 10 segundos, el BOE y el BOCM fallaban desde GitHub un día sí y otro no."""
    for url in ("https://www.bocm.es/a", "https://www.boe.es/a", "https://www.ayto.es/a"):
        assert bases.abrir(url) == b"<body>Bases</body>"


@pytest.mark.parametrize("url, ip", [
    ("http://www.ayto.es/bases.pdf", None),
    ("ftp://www.ayto.es/bases.pdf", None),
    ("file:///etc/passwd", None),
    ("https://usuario:clave@www.ayto.es/", None),
    ("https://@www.ayto.es/", None),
    ("https://www.ayto.es:8443/", None),
    ("https://www.ayto.es:puerto/", None),
    ("https:///bases.pdf", None),
    ("https://localhost/", "127.0.0.1"),
    ("https://intranet.ayto.es/", "10.0.0.4"),
    ("https://nube.ayto.es/", "169.254.169.254"),
    ("https://seis.ayto.es/", "::1"),
    ("https://mapeada.ayto.es/", "::ffff:10.0.0.4"),
])
def test_solo_se_abren_direcciones_publicas_y_con_https(red, url, ip):
    if ip:
        red["ip"][bases.urlsplit(url).hostname] = ip
    with pytest.raises(bases.Rechazo):
        bases.abrir(url)
    assert red["pedidas"] == []


@pytest.mark.parametrize("destino", [
    "https://intranet.ayto.es/", "http://www.ayto.es/", "//intranet.ayto.es/x"])
def test_cada_salto_se_comprueba_como_el_primero(red, destino):
    red["ip"]["intranet.ayto.es"] = "10.0.0.4"
    red["web"]["https://www.ayto.es/"] = Respuesta(302, destino=destino)
    with pytest.raises(bases.Rechazo):
        bases.abrir("https://www.ayto.es/")
    assert red["pedidas"] == ["https://www.ayto.es/"]


def test_una_direccion_que_da_vueltas_se_deja(red):
    red["web"]["https://www.ayto.es/"] = Respuesta(302, destino="https://www.ayto.es/")
    with pytest.raises(bases.Rechazo):
        bases.abrir("https://www.ayto.es/")
    assert len(red["pedidas"]) == 5


def test_si_la_web_dice_que_no_no_se_insiste(red):
    red["web"]["https://www.ayto.es/"] = Respuesta(403)
    with pytest.raises(bases.Rechazo):
        bases.abrir("https://www.ayto.es/")
    assert len(red["pedidas"]) == 1


def test_un_fallo_de_la_web_no_es_un_rechazo(red):
    """Mañana puede ir: se vuelve a intentar."""
    red["web"]["https://www.ayto.es/"] = Respuesta(503)
    with pytest.raises(OSError):
        bases.abrir("https://www.ayto.es/")


@pytest.mark.parametrize("donde", ["al pedirla", "a medias"])
def test_un_corte_suelto_se_reintenta(red, monkeypatch, donde):
    """El 24/12/2026 el BOCM cortó la conexión, y las bases de San Fernando de Henares se
    quedaron sin leer: respondía bien un minuto después."""
    bien, cortes = bases.requests.get, [requests.exceptions.ChunkedEncodingError("cortado")]

    def get(url, **kw):
        r = bien(url, **kw)
        if cortes and donde == "al pedirla":
            cortes.pop()
            raise requests.ConnectionError("Connection reset by peer")
        if cortes:
            r.iter_content = lambda n: (_ for _ in ()).throw(cortes.pop())
        return r
    monkeypatch.setattr(bases.requests, "get", get)
    assert bases.abrir("https://www.bocm.es/a") == b"<body>Bases</body>"
    assert len(red["pedidas"]) == 2


def test_lo_que_pesa_demasiado_se_deja(red):
    red["web"]["https://www.ayto.es/"] = Respuesta(cuerpo=b"x" * (bases.MAX_BYTES + 1))
    with pytest.raises(bases.Rechazo):
        bases.abrir("https://www.ayto.es/")


def test_se_abre_lo_que_se_puede(red):
    red["web"]["https://www.ayto.es/"] = Respuesta(301, destino="/bases")
    red["web"]["https://www.ayto.es/bases"] = Respuesta(cuerpo="años".encode())
    assert bases.abrir("https://www.ayto.es/") == "años".encode()


# ---------------------------------------------------------------------------
# Qué dice el anuncio
# ---------------------------------------------------------------------------

def test_las_direcciones_que_escribe_al_hablar_de_sus_bases():
    texto = ("Para dudas, https://www.ayto.es/contacto. Las bases completas están en "
             "www.ayto.es/empleo/bases.pdf y en http://sede.ayto.es/tablon. La convocatoria "
             "sale en https://www.boe.es/boe/dias. Texto íntegro en https://www.ayto.es/es/"
             "empleados-publicos/... Lo que se publica.")
    html = '<a href="https://www.ayto.es/es/empleados-publicos/2026/bases?a=1&amp;b=2">…</a>'
    assert bases.direcciones(texto, html) == [
        "https://www.ayto.es/empleo/bases.pdf", "https://sede.ayto.es/tablon",
        "https://www.ayto.es/es/empleados-publicos/2026/bases?a=1&b=2"]


@pytest.mark.parametrize("texto, sale", [
    (DONOSTIA, ("Boletín Oficial de Gipuzkoa", "114", date(2026, 6, 19))),
    ("En el «Boletín Oficial de la Ciudad Autónoma de Ceuta» núm. 6623, de 5 de junio de 2026, "
     "se han publicado las bases",
     ("Boletín Oficial de la Ciudad Autónoma de Ceuta", "6623", date(2026, 6, 5))),
    ("En el Diario Oficial de Galicia del 4 de noviembre de 2026 se publica la convocatoria",
     ("Diario Oficial de Galicia", "", date(2026, 11, 4))),
    ("Que en el «Diari Oficial de la Generalitat Valenciana» de fecha 14 de diciembre de 2026, "
     "se publica la Orden 30/2026, por la que se convoca el procedimiento",
     ("Diari Oficial de la Generalitat Valenciana", "", date(2026, 12, 14))),
    # Unas bases generales, una ley y un nombramiento no llevan a las de este anuncio.
    ("Se aplican las bases generales publicadas en el «Boletín Oficial de Gipuzkoa» número 119, "
     "de 25 de junio de 2026.", None),
    ("La Ley 7/1985, de 2 de abril, se publicó en el «Boletín Oficial del Estado» número 80, "
     "de 3 de abril de 2026, y rige la convocatoria.", None),
    ("Bases publicadas en el «Boletín Oficial de Gipuzkoa» número 1, de 2 de enero de 2020.", None),
    ("Bases publicadas en el «Boletín Oficial de Gipuzkoa» número 1, de 31 de febrero de 2026.",
     None),
])
def test_el_boletin_donde_dice_que_estan(texto, sale):
    assert bases.boletin_citado(texto, date(2026, 12, 20)) == sale


def test_las_palabras_que_parte_el_boe_se_leen_enteras():
    """14a1c0b7d9: «concu<span>rso-op</span>osición» y una dirección en tres trozos."""
    html = ('<body><div id="textoxslt"><p>El concu<span>rso-op</span>osición,\n en (http'
            '<span>s</span><span>://c</span>eice.gva.es/es).</p><p>Otro<br>párrafo</p></div>'
            "<p>Pie</p></body>").encode()
    assert bases._texto(html) == (
        "El concurso-oposición, en (https://ceice.gva.es/es).\nOtro\npárrafo")


# ---------------------------------------------------------------------------
# Que sean las de esa plaza (R30)
# ---------------------------------------------------------------------------

def _anuncio(texto, fecha, titulo="Ofertas de empleo. Proceso selectivo"):
    return bases.Anuncio(titulo, "https://www.bocm.es/x", fecha, texto, [])


def _elegida(texto, fecha, docs=None, ofertas=None):
    d = bases.elegir_en_convoca(_anuncio(texto, fecha), CONVOCA["publications"] if docs is None
                                else docs, CONVOCA["calls"] if ofertas is None else ofertas)
    return d and (d["processTitle"]["es-ES"], d["name"]["es-ES"])


def test_con_las_plazas_de_san_fernando_delante_elige_la_de_relevo():
    assert _elegida(RELEVO, date(2026, 12, 22)) == (
        "ENFERMERO/A (CONTRATO RELEVO)", "DECRETO BASES ESPECÍFICAS ENFERMERO")


def test_y_con_el_anuncio_de_la_otra_la_otra():
    assert _elegida(FUNCIONARIO, date(2026, 11, 24)) == (
        "ENFERMERO/A", "DECRETO BASES ESPECIFICAS ENFERMERO/A")


def test_si_no_esta_claro_cual_es_ninguna():
    docs = CONVOCA["publications"]
    otra = dict(next(d for d in docs if d["name"]["es-ES"].endswith("ESPECÍFICAS ENFERMERO")))
    # Dos documentos de bases de la misma plaza, dos plazas que casan igual, y ninguna.
    assert _elegida(RELEVO, date(2026, 12, 22), docs + [otra]) is None
    otra["processTitle"] = {"es-ES": "PLAZA ENFERMERO/A RELEVO"}
    assert _elegida(RELEVO, date(2026, 12, 22), docs + [otra]) is None
    assert _elegida(RELEVO, date(2026, 6, 22)) is None  # las de otro año
    assert _elegida("Una plaza de Arquitecto/a", date(2026, 12, 22)) is None
    assert _elegida(RELEVO, date(2026, 12, 22), [], []) is None


# ---------------------------------------------------------------------------
# El camino entero
# ---------------------------------------------------------------------------

def _pagina(texto):
    return ("<body>" + "".join(f"<p>{s}</p>" for s in texto.split("\n")) + "</body>").encode()


@pytest.fixture
def abre(monkeypatch):
    """Lo que hay en cada dirección; lo demás, no se deja abrir."""
    sitios: dict = {}

    def abrir(url, **cabeceras):
        if url not in sitios:
            raise bases.Rechazo(url)
        return sitios[url]
    monkeypatch.setattr(bases, "abrir", abrir)
    monkeypatch.setattr(bases, "PAUSA_PDF_S", 0)
    monkeypatch.setattr(bases, "leer_documento", lambda b: (
        DATOS / b.decode()[5:]).read_text(encoding="utf-8"))
    return sitios


def _item(texto, abre, fecha, titulo="Convocatoria"):
    abre["https://www.boe.es/a"] = _pagina(texto)
    return Item(source="boe", url="https://www.boe.es/a", titulo=titulo, fecha=fecha,
                categoria="oposicion", first_seen_at=datetime(2026, 12, 22, 9))


def test_las_de_san_fernando_estan_en_convoca(abre):
    api, portal = "https://apigw.convoca.online/", "https://ayto-sanfernando.convoca.online"
    abre[api + "api/publications/100"] = json.dumps(CONVOCA["publications"]).encode()
    abre[api + "api/calls"] = json.dumps(CONVOCA["calls"]).encode()
    suyo = next(d for d in CONVOCA["publications"]
                if d["name"]["es-ES"].endswith("ESPECÍFICAS ENFERMERO"))
    abre[f"{api}{suyo['url']}?origin={portal}"] = b"%PDF-bases_san_fernando.txt"
    b = bases.buscar(_item(RELEVO, abre, date(2026, 12, 22)))
    assert "permiso de conducir de la clase B" in b.texto and not b.motivo
    # Si el portal cambia y solo quedan otras, no se cogen.
    abre[api + "api/publications/100"] = b"[]"
    b = bases.buscar(_item(RELEVO, abre, date(2026, 12, 22)))
    assert b == bases.Bases(portal, motivo=bases.VARIAS)


def test_las_de_donostia_en_el_boletin_de_gipuzkoa(abre):
    sitio = "https://egoitza.gipuzkoa.eus/gao-bog/castell/bog/2026/06/19/"
    abre[sitio + "bc260619.htm"] = (DATOS / "bog_20260619.html").read_bytes()
    abre[sitio + "c2603814.htm"] = _pagina(
        (DATOS / "bases_donostia.txt").read_text(encoding="utf-8"))
    b = bases.buscar(_item(DONOSTIA, abre, date(2026, 11, 13)))
    assert b.url == sitio + "c2603814.htm" and "euskera" in b.texto


def test_de_las_de_getafe_solo_hay_un_resumen(abre, monkeypatch):
    """El extracto del BOCM no dice qué piden: se dice dónde están las completas."""
    monkeypatch.setattr(BOCMSource, "_fetch_edicion", lambda self, dia: (
        DATOS / "bocm_20261022.xml").read_bytes())
    abre["https://www.bocm.es/bocm-20261022-58"] = _pagina(
        (DATOS / "bocm_getafe.txt").read_text(encoding="utf-8").replace("PAGE_CODE=P\n", "PAGE_CODE=P"))
    abre["https://www.bocm.es/bocm-20261022-59"] = _pagina(
        "Proceso selectivo para dos plazas de Técnico/a de Educación Infantil.")
    texto = (DATOS / "boe_getafe.txt").read_text(encoding="utf-8")
    item = _item(texto, abre, date(2026, 11, 11), "Resolución de 5 de noviembre de 2026, del "
                 "Ayuntamiento de Getafe (Madrid), referente a la convocatoria para proveer una plaza.")
    b = bases.buscar(item)
    assert not b.texto and b.motivo == bases.NO_ABRE
    assert b.url.startswith("https://sede.getafe.es/sta/") and b.url.endswith("PTS2_EMPLEO_EMPLEO")
    abre[b.url] = _pagina("Sede electrónica. Tablón de anuncios.")  # contesta, y no son las bases
    assert bases.buscar(item).motivo == bases.BUSCAR


@pytest.mark.parametrize("contesta, falta", [
    (requests.Timeout("tarda"), True), (bases.Rechazo("no"), False)])
def test_si_el_boletin_no_contesta_se_dice_cual_es_y_se_enlaza(abre, monkeypatch, contesta, falta):
    """Desde GitHub el BOCM falla muchos días, y «hoy no he podido leerlas» no ayuda."""
    def no_abre(self, dia):
        raise contesta
    monkeypatch.setattr(BOCMSource, "_fetch_edicion", no_abre)
    texto = (DATOS / "boe_getafe.txt").read_text(encoding="utf-8")
    assert bases.buscar(_item(texto, abre, date(2026, 11, 11))) == bases.Bases(
        "https://www.bocm.es/boletin/bocm-20261022-252", falta=falta, motivo="están en el Boletín "
        "Oficial de la Comunidad de Madrid, número 252, de 22 de octubre de 2026")


def test_de_los_demas_boletines_se_dice_cual_numero_y_fecha(abre):
    b = bases.buscar(_item("En el «Boletín Oficial de la Ciudad Autónoma de Ceuta» número 6623, de 5 "
                           "de junio de 2026, se han publicado íntegramente las bases.", abre,
                           date(2026, 6, 16)))
    assert b.motivo == ("están en el Boletín Oficial de la Ciudad Autónoma de Ceuta, número 6623, "
                        "de 5 de junio de 2026")
    b = bases.buscar(_item("Se convoca una plaza. Puedes ir a preguntar.", abre, date(2026, 6, 16)))
    assert b.motivo == bases.NO_DICE and b.url is None


@pytest.mark.parametrize("cuales, sale", [
    ("publicadas en el Boletín Oficial de Gipuzkoa de 25 de junio de 2025", {
        "t": "las del Boletín Oficial de Gipuzkoa de 25 de junio de 2025",
        "u": "https://egoitza.gipuzkoa.eus/gao-bog/castell/bog/2025/06/25/bc250625.htm"}),
    ("publicadas en el Boletín Oficial de la Provincia de Toledo de 31 de febrero de 2025",
     {"t": "las del Boletín Oficial de la Provincia de Toledo de 31 de febrero de 2025"}),
    ("del Ayuntamiento", {"t": "las de su ayuntamiento"})])
def test_si_remiten_a_unas_generales_se_dice_cuales(cuales, sale):
    """Las de Donostia dejan ahí la tasa (R39). Un día que no existe no rompe nada."""
    assert bases.generales(f"En lo no previsto rigen las bases generales {cuales}.") == sale


def test_una_correccion_lleva_a_la_convocatoria_que_corrige(abre):
    """966400e0a4 (24/12/2026): dos días después corrigen unas plazas. Las bases son las
    de la convocatoria, y el plazo que abre la corrección, el que vale."""
    corrige = ("Advertidos errores en la Resolución de 18 de diciembre de 2026, publicada en el "
               "«Boletín Oficial del Estado» número 316, de 22 de diciembre de 2026, por la que se "
               "convoca proceso selectivo, se procede a su rectificación.")
    titulo = ("Resolución de 18 de diciembre de 2026, por la que se convoca proceso selectivo de la "
              "Escala de Gestión, especialidad de Enfermería.")
    abre[bases.BOE_SUMARIO_URL.format(fecha="20261222")] = json.dumps({"data": {"sumario": {
        "diario": [{"seccion": {"departamento": [
            {"item": {"titulo": titulo, "url_html": "https://www.boe.es/buena"}},
            {"epigrafe": {"item": [{"titulo": "Resolución por la que se convoca otra cosa.",
                                    "url_html": "https://www.boe.es/otra"}]}}]}}]}}}).encode()
    abre["https://www.boe.es/buena"] = _pagina(
        (DATOS / "bases_egoa.txt").read_text(encoding="utf-8"))
    b = bases.buscar(_item(corrige, abre, date(2026, 12, 24), "Resolución de 22 de diciembre de 2026, "
                           "por la que se corrigen errores en la de 18 de diciembre de 2026, por la "
                           "que se convoca proceso selectivo de la Escala de Gestión, especialidad "
                           "de Enfermería."))
    assert b.url == "https://www.boe.es/buena" and b.texto and b.corrige == date(2026, 12, 22)


def test_una_direccion_solo_vale_si_lo_que_abre_son_ya_las_bases(abre):
    texto = "Una plaza de Enfermero/a. Las bases íntegras están en https://www.ayto.es/empleo."
    item = _item(texto, abre, date(2026, 12, 22))
    assert bases.buscar(item) == bases.Bases("https://www.ayto.es/empleo", motivo=bases.NO_ABRE)
    abre["https://www.ayto.es/empleo"] = _pagina("Ofertas de empleo. Policía. Enfermería.")
    assert bases.buscar(item) == bases.Bases("https://www.ayto.es/empleo", motivo=bases.BUSCAR)
    abre["https://www.ayto.es/empleo"] = b"%PDF-bases_san_fernando.txt"
    assert bases.buscar(item).texto
    # Las de un laboral no son las de un funcionario, aunque estén en su dirección.
    item = _item(texto.replace("Enfermero/a", "Enfermero/a, funcionario de carrera"), abre,
                 date(2026, 12, 22))
    assert not bases.buscar(item).texto


# ---------------------------------------------------------------------------
# Las que enlaza la web del Colegio de Enfermería (historia 5, R-020)
# ---------------------------------------------------------------------------

FICHA = "https://www.codem.es/Canales/Ficha.aspx?Cod=55baaf30"
BANCO = "https://www.bde.es/f/webbe/PER/convoca/be/ficheros/2026A36_Bases_Personal_Enfermeria.pdf"
NOTICIA = """<html><body><a href="https://www.codem.es/bases">BASES DEL CONCURSO DE FOTOGRAFÍA</a>
<div id="ctl00_ch_panFicha"><a href="http://www.facebook.com/sharer.php?u=x"></a>
<p>El Banco de España ha convocado cuatro plazas fijas de <b>Enfermería del Trabajo</b>.</p>
<a href="https://www.bde.es/pers-enfermeria-trabajo.html">INFORMACIÓN E INSCRIPCIÓN PINCHANDO AQUÍ</a>
%s</div></body></html>"""
LAS_BASES = '<a href="%s">BASES DE LA CONVOCATORIA PINCHANDO AQUÍ</a>'


def _noticia(abre, enlace=LAS_BASES % BANCO):
    abre[FICHA] = (NOTICIA % enlace).encode()
    return Item(source="codem", url=FICHA, titulo="El Banco de España convoca cuatro plazas",
                fecha=date(2026, 12, 30), categoria="oposicion",
                first_seen_at=datetime(2026, 12, 30, 9))


def test_las_del_banco_de_espana_las_enlaza_el_colegio(abre):
    """El 30/12/2026 no se abrieron: solo se buscaban las de los boletines."""
    item = _noticia(abre)
    abre[BANCO] = b"%PDF-bases_banco.txt"
    b = bases.del_colegio(item)
    assert b.url == BANCO and "relación jurídica de naturaleza laboral" in b.texto and not b.motivo
    # El enlace puede ir sin https, y entonces se abre con él.
    assert bases.del_colegio(_noticia(abre, LAS_BASES % BANCO.replace("https", "http"))) == b


def test_una_oferta_de_empresa_no_tiene_bases_y_no_se_dice_que_falten(abre):
    """R43: «Lee las bases antes de apuntarte» en una oferta que no las tiene."""
    assert bases.del_colegio(_noticia(abre, "")) is None
    _, texto = bases.con_su_anuncio(_noticia(abre, ""))
    assert "cuatro plazas fijas de Enfermería del Trabajo" in texto and "FOTOGRAFÍA" not in texto


def test_si_la_web_de_las_bases_dice_que_no_se_da_el_enlace(abre):
    """R-020: no se insiste, y ella puede abrirlas."""
    b = bases.del_colegio(_noticia(abre))
    assert (b.url, b.motivo, b.texto, b.falta) == (BANCO, bases.NO_ABRE, "", False)
    abre[BANCO] = _pagina("Un documento que no son unas bases.")
    assert bases.del_colegio(_noticia(abre)).motivo == bases.ILEGIBLES


@pytest.mark.parametrize("una, otra, son", [
    ("https://sede.comunidad.madrid/a", "https://www.comunidad.madrid/b", True),
    ("https://sede.sanidad.gob.es/a", "https://www.sanidad.gob.es/b", True),
    # Dentro de gob.es, cada ministerio es una web.
    ("https://www.sanidad.gob.es/a", "https://www.defensa.gob.es/b", False),
    ("https://spmas.epreselec.com/a", "https://spmas.viterbit.site/b", False),
    ("", "", False),
])
def test_cuando_son_la_misma_web(una, otra, son):
    """De ella depende decir «lo dan en su web» y creer una página que salta a otra."""
    assert bases.misma_web(una, otra) is son


def test_del_colegio_solo_se_abren_los_enlaces_a_las_bases(abre, monkeypatch):
    """Tres como mucho, y con las reglas de siempre: ni http, ni otros enlaces de la página."""
    abiertas, abrir = [], bases.abrir
    monkeypatch.setattr(bases, "abrir", lambda u, **k: abiertas.append(u) or abrir(u, **k))
    enlaces = "".join(LAS_BASES % f"https://a.es/{n}" for n in range(5))
    bases.del_colegio(_noticia(abre, '<a href="https://a.es/x">Convocatoria</a>' + enlaces))
    assert abiertas == [FICHA, "https://a.es/0", "https://a.es/1", "https://a.es/2"]


def test_lo_que_se_acaba_de_abrir_no_se_pide_otra_vez(abre, monkeypatch):
    texto = "Una plaza de Enfermero/a. Las bases íntegras están en https://www.ayto.es/empleo."
    item = _item(texto, abre, date(2026, 12, 22))
    abre["https://www.ayto.es/empleo"] = b"%PDF-bases_san_fernando.txt"
    b, abrir, veces = bases.buscar(item), bases.abrir, []
    monkeypatch.setattr(bases, "abrir", lambda u, **k: veces.append(u) or abrir(u, **k))
    assert bases.con_su_anuncio(item) == (b, texto) and not veces
    assert bases.con_su_anuncio(item) == (b, texto) and len(veces) == 2  # otra vuelta


def test_el_extracto_de_getafe_no_se_pierde(abre, monkeypatch):
    """Sin las bases, es el único sitio donde dice «S. Base: 38.515,17 euros»."""
    monkeypatch.setattr(BOCMSource, "_fetch_edicion", lambda self, dia: (
        DATOS / "bocm_20261022.xml").read_bytes())
    abre["https://www.bocm.es/bocm-20261022-58"] = _pagina(
        (DATOS / "bocm_getafe.txt").read_text(encoding="utf-8"))
    abre["https://www.bocm.es/bocm-20261022-59"] = _pagina("Dos plazas de Educación Infantil.")
    b = bases.buscar(_item((DATOS / "boe_getafe.txt").read_text(encoding="utf-8"), abre,
                           date(2026, 11, 11), "Resolución del Ayuntamiento de Getafe (Madrid), "
                           "referente a la convocatoria para proveer una plaza."))
    assert not b.texto and "S. Base: 38.515,17 euros" in b.extracto
