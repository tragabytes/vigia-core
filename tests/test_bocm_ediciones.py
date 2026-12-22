"""
BOCM: qué ediciones se leen y qué PDFs municipales se abren.

Fallos que impide (medidos el 22/12/2026):
- Ningún anuncio de empleo de un ayuntamiento se abría: el sumario los llama
  «GETAFE» y el código buscaba «ayuntamiento de getafe». Caso real perdido: las
  bases de una plaza fija de Enfermero/a del Trabajo en Getafe (BOCM-20261022-58),
  avisada 20 días tarde por el BOE.
- El boletín del sábado no se leía.
- Para «ayer» se leía el boletín de hoy, con la fecha de ayer.
- Un PDF que no se podía leer no dejaba rastro.
"""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest
import requests

from vigia.extractor import extract
from vigia.sources import base, bocm
from vigia.sources.bocm import BOCMSource

XML = """<sumario><metadatos><identificador>BOCM-{ymd}</identificador></metadatos>
<diario><secciones><seccion nombre="{seccion}"><apartado nombre="">
  <organismo nombre="{organismo}"><disposicion>
    <identificador>BOCM-{ymd}-58</identificador>
    <titulo>{titulo}</titulo>
    <url_html>https://www.bocm.es/bocm-{ymd}-58</url_html>
    <url_pdf>https://www.bocm.es/58.PDF</url_pdf>
  </disposicion></organismo></apartado></seccion></secciones></diario></sumario>"""
LOCAL = "III. ADMINISTRACIÓN LOCAL AYUNTAMIENTOS"
BASES = ("Bases para proveer una plaza de Técnico/a Medio/a Enfermero/a del "
         "Trabajo, personal laboral fijo, concurso-oposición, turno libre.")


@pytest.fixture(autouse=True)
def _sin_esperas(monkeypatch):
    monkeypatch.setattr(base, "_ESPERAS_REINTENTO", (0, 0))
    monkeypatch.setattr("vigia.sources.bocm.PAUSA_PDF_S", 0)


def _resp(content="", status=200):
    r = MagicMock(status_code=status, content=content.encode(), text=content)
    r.raise_for_status = lambda: None
    return r


def _xml(ymd="20261022", titulo="– Getafe. Ofertas de empleo. Proceso selectivo",
         organismo="GETAFE", seccion=LOCAL):
    return XML.format(ymd=ymd, titulo=titulo, organismo=organismo, seccion=seccion)


def _parse(xml, pdf=BASES):
    src = BOCMSource()
    kw = {"side_effect": pdf} if isinstance(pdf, Exception) else {"return_value": pdf}
    with patch.object(BOCMSource, "_extract_pdf_text", **kw) as abierto:
        items = src._parse_contenido(xml.encode(), date(2026, 10, 22))
    return src, items, abierto


def test_bases_de_getafe_se_abren_y_avisan():
    _, items, _ = _parse(_xml())
    assert [i.url for i in items] == ["https://www.bocm.es/bocm-20261022-58"]
    assert extract(items[0]) is not None


@pytest.mark.parametrize("titulo", [
    ". Móstoles. Ofertas de empleo. Bolsa de trabajo",
    "– Parla. Oferta de empleo. Bases",
    "– Coslada. Personal. Convocatoria bolsa de empleo",
])
def test_otros_anuncios_de_empleo_municipal_se_abren(titulo):
    _, _, abierto = _parse(_xml(titulo=titulo))
    abierto.assert_called_once()


@pytest.mark.parametrize("titulo", [
    "– Getafe. Régimen económico. Extracto convocatoria subvenciones",
    "– Alcorcón. Personal. Nombramiento",
    "– Madrid. Urbanismo. Área de Gobierno de Urbanismo",
])
def test_lo_que_no_es_empleo_municipal_no_se_abre(titulo):
    _, items, abierto = _parse(_xml(titulo=titulo))
    abierto.assert_not_called()
    assert items == []


def test_puesto_interino_de_sanidad_se_abre_por_el_epigrafe():
    xml = _xml(
        titulo="Puesto interino\n– Orden 121/2026, por la que se cubre un puesto",
        organismo="CONSEJERÍA DE SANIDAD", seccion="I. COMUNIDAD DE MADRID",
    )
    _, items, abierto = _parse(xml)
    abierto.assert_called_once()
    assert items[0].title.startswith("– Orden 121/2026")


def test_un_pdf_que_no_se_puede_leer_queda_como_error():
    src, items, abierto = _parse(_xml(), pdf=requests.ConnectionError("reset"))
    assert items == []
    assert abierto.call_count == 3  # se reintenta antes de rendirse
    assert src.last_errors == ["2026-10-22: 1 de 1 PDFs sin leer"]


def test_un_corte_suelto_no_pierde_el_pdf():
    src = BOCMSource()
    with patch.object(BOCMSource, "_extract_pdf_text",
                      side_effect=[requests.ConnectionError("reset"), BASES]):
        items = src._parse_contenido(_xml().encode(), date(2026, 10, 22))
    assert len(items) == 1 and src.last_errors == []


def test_un_xml_ilegible_queda_como_error():
    src = BOCMSource()
    assert src._parse_contenido(b"<sumario>", date(2026, 10, 22)) == []
    assert "XML ilegible" in src.last_errors[0]


class _Hoy(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 21)  # lunes


def test_lee_los_sabados_y_no_los_domingos(monkeypatch):
    monkeypatch.setattr(bocm, "date", _Hoy)
    vistos = []
    with patch.object(BOCMSource, "_fetch_day",
                      side_effect=lambda d: vistos.append(d) or []):
        BOCMSource().fetch(date(2026, 12, 18))
    assert [d.day for d in vistos] == [18, 19, 21]


def test_ayer_se_lee_de_ayer_y_no_de_hoy(monkeypatch):
    """Con la portada ya en el boletín de hoy, «ayer» sigue siendo el de ayer."""
    monkeypatch.setattr(bocm, "date", _Hoy)
    ayer = _Hoy.today() - timedelta(days=1)
    pedidas = []

    def get(url, **_):
        pedidas.append(url)
        return _resp(_xml(ymd=f"{ayer:%Y%m%d}"))

    with patch("vigia.sources.bocm.requests.get", side_effect=get), patch.object(
        BOCMSource, "_extract_pdf_text", return_value=BASES
    ):
        items = BOCMSource()._fetch_day(ayer)
    assert f"BOCM-{ayer:%Y%m%d}" in pedidas[0] and len(pedidas) == 1
    assert items[0].date == ayer


def test_dia_sin_boletin_no_es_error():
    with patch("vigia.sources.bocm.requests.get", return_value=_resp(status=404)):
        src = BOCMSource()
        assert src._fetch_day(date(2025, 12, 25)) == []
    assert src.last_errors == []


def test_si_la_url_por_fecha_deja_de_valer_se_usa_la_portada(monkeypatch):
    monkeypatch.setattr(bocm, "date", _Hoy)
    enlace = "/boletin/CM_Boletin_BOCM/2026/12/21/BOCM-20261221305.xml"

    def get(url, **_):
        if url.endswith("ultimo-bocm"):
            return _resp(f'<a href="{enlace}">XML</a>')
        if url.endswith("305.xml"):
            return _resp(_xml(ymd="20261221"))
        return _resp(status=404)

    with patch("vigia.sources.bocm.requests.get", side_effect=get), patch.object(
        BOCMSource, "_extract_pdf_text", return_value=BASES
    ):
        src = BOCMSource()
        assert len(src._fetch_day(_Hoy.today())) == 1
        assert src.probe_content_count() == 1


def test_el_probe_ve_una_portada_sin_edicion():
    with patch("vigia.sources.bocm.requests.get", return_value=_resp("<html></html>")):
        assert BOCMSource().probe_content_count() == 0


def test_con_reintento_no_insiste_ante_un_error_http():
    pedir = MagicMock(side_effect=requests.HTTPError("403"))
    with pytest.raises(requests.HTTPError):
        base.con_reintento(pedir)
    assert pedir.call_count == 1


def test_los_pdfs_se_piden_de_uno_en_uno_y_con_la_pausa_que_pide_la_web(monkeypatch):
    """robots.txt de bocm.es: `Crawl-delay: 10`."""
    pausas = []
    monkeypatch.setattr("vigia.sources.bocm.PAUSA_PDF_S", 10)
    monkeypatch.setattr("vigia.sources.bocm.time.sleep", pausas.append)
    uno = _xml()
    otro = uno[uno.index("<disposicion>"):uno.index("</disposicion>") + len("</disposicion>")]
    dos = uno.replace(otro, otro + otro.replace("-58<", "-59<"))
    _, _, abierto = _parse(dos)
    assert abierto.call_count == 2
    assert pausas == [10]


FAMILIA = "CONSEJERÍA DE FAMILIA, JUVENTUD  Y ASUNTOS SOCIALES"


def test_puestos_de_la_consejeria_de_familia_se_abren():
    """Caso real BOCM-20260807-9: puesto de la AMAS que pide la especialidad."""
    _, items, abierto = _parse(_xml(
        titulo="Puesto libre designación\n– Resolución 1911/2026, de 30 de julio, del "
               "Gerente de la Agencia Madrileña de Atención Social, por la que se aprueba "
               "convocatoria pública para la provisión de un puesto de carrera vacante",
        organismo=FAMILIA, seccion="I. COMUNIDAD DE MADRID"))
    assert abierto.called and items


@pytest.mark.parametrize("epigrafe", [
    "Convocatoria contrato", "Extracto convocatoria subvenciones", "Convocatoria ayudas",
])
def test_licitaciones_y_subvenciones_no_se_abren(epigrafe):
    _, _, abierto = _parse(_xml(
        titulo=f"{epigrafe}\n– Orden 1/2026, por la que se aprueba la convocatoria",
        organismo=FAMILIA, seccion="I. COMUNIDAD DE MADRID"))
    assert not abierto.called
