"""
Spec 003 — solo trabajo fijo y, en lo privado, solo empresa final.

Laureano (18/12/2026): a su mujer le llegaban avisos de SPMAS (servicio de
prevención ajeno), todos temporales. Decidió: fuera los contratos temporales
sueltos, pero las bolsas y las interinidades públicas siguen llegando; fuera
las mutuas; de SPMAS solo sus ofertas «Empresa cliente».

Fallos que impiden estos tests:
- Que una oposición, una estabilización o una bolsa pública deje de llegar por
  descartarla como temporal. Nadie lo notaría: simplemente no llegaría.
- Que vigia-docencia (perfil sin lista de excluidos) empiece a descartar.
- Que vuelvan las ofertas temporales de SPMAS o las de su propia red.
"""
from __future__ import annotations

import dataclasses
from contextlib import contextmanager
from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from vigia import enricher
from vigia import profile as profile_mod
from vigia._default_profile import DEFAULT
from vigia.extractor import extract
from vigia.profile import Profile
from vigia.sources import epreselec
from vigia.sources.epreselec import EpreselecEmpresa, EpreselecSource
from vigia.storage import Item, Storage


@contextmanager
def _con_perfil(perfil):
    profile_mod.set_active_profile(perfil)
    try:
        yield
    finally:
        profile_mod.set_active_profile(None)  # vuelve al DEFAULT perezoso


def _item() -> Item:
    return Item(
        source="epreselec",
        url="https://x.epreselec.com/Ofertas/Ofertas.aspx?idOferta=1",
        titulo="Enfermero/a del Trabajo - Madrid",
        fecha=date(2026, 12, 18),
        categoria="otro",
    )


def _aplicar(process_type: str, is_relevant=True, reason="Enfermería del Trabajo"):
    item = _item()
    enricher._apply_enrichment(item, {
        "is_relevant": is_relevant, "relevance_reason": reason,
        "process_type": process_type, "summary": "x", "fase": "convocatoria",
    })
    return item


# ---------------------------------------------------------------------------
# Tipos de proceso excluidos por el perfil
# ---------------------------------------------------------------------------

class TestTiposExcluidos:
    def test_por_defecto_el_nucleo_no_excluye_nada(self):
        campo = {f.name: f for f in dataclasses.fields(Profile)}
        assert campo["excluded_process_types"].default == ()

    def test_perfil_sin_lista_no_descarta_temporal(self):
        """Como vigia-docencia: sin lista, todo sigue igual que antes."""
        with _con_perfil(dataclasses.replace(DEFAULT, excluded_process_types=())):
            item = _aplicar("temporal")
        assert item.is_relevant is True
        assert item.relevance_reason == "Enfermería del Trabajo"

    def test_enfermeria_descarta_temporal_con_el_motivo(self):
        with _con_perfil(DEFAULT):
            item = _aplicar("temporal")
        assert item.is_relevant is False
        assert "temporal" in item.relevance_reason
        assert item.relevance_reason.endswith("Enfermería del Trabajo")

    @pytest.mark.parametrize(
        "tipo", ["oposicion", "bolsa", "interinaje", "concurso_traslados", "otro"],
    )
    def test_enfermeria_no_descarta_el_resto(self, tipo):
        """Lo más grave que puede romperse en silencio: oposiciones,
        estabilizaciones (salen como oposición), bolsas e interinidades
        públicas deben seguir llegando (Laureano, 18/12/2026)."""
        with _con_perfil(DEFAULT):
            item = _aplicar(tipo)
        assert item.is_relevant is True

    def test_se_lee_el_perfil_activo_al_usarlo(self):
        """Regla 7: la lista no se congela al importar el enricher."""
        with _con_perfil(dataclasses.replace(DEFAULT, excluded_process_types=("bolsa",))):
            assert _aplicar("bolsa").is_relevant is False
            assert _aplicar("temporal").is_relevant is True

    def test_un_no_relevante_del_llm_no_se_toca(self):
        with _con_perfil(DEFAULT):
            item = _aplicar("temporal", is_relevant=False, reason="Salud Mental")
        assert item.is_relevant is False
        assert item.relevance_reason == "Salud Mental"

    def test_lo_excluido_no_da_recordatorios(self, tmp_path):
        """R-002: el recordatorio de cierre de plazo ignora lo no relevante."""
        s = Storage(db_path=tmp_path / "seen.db")
        with _con_perfil(DEFAULT):
            item = _aplicar("temporal")
        item.deadline_inscripcion = "2099-01-01"
        s.save(item)
        s.update_enrichment(item)
        abiertos = s.iter_items_with_open_deadline(date(2026, 12, 18))
        s.close()
        assert abiertos == []


# ---------------------------------------------------------------------------
# ePreselec: filtros de título del perfil de enfermería
# ---------------------------------------------------------------------------

def _listado(titulos: list) -> str:
    """Listado de ePreselec con la estructura real (SPMAS deja la provincia
    vacía y pone la ciudad en el título)."""
    filas = "".join(
        f'<li><a data_idoferta="{i}"><span class="op-titulo">{t}</span>'
        f'<span class="op-provincia"></span>'
        f'<span class="op-fecha">11 de diciembre, 2026</span></a></li>'
        for i, t in enumerate(titulos, start=1)
    )
    return f"<html><body><ul>{filas}</ul></body></html>"


# Títulos reales de SPMAS (guardados en producción, nov-dic 2026), más dos de
# Madrid «Empresa cliente» construidos con su mismo formato: aún no ha habido
# ninguno de enfermería en Madrid.
_SPMAS_MADRID_CLIENTE = (
    "Enfermero/a General o Especialista en Enfermería del Trabajo - Empresa cliente (Madrid)"
)
_SPMAS = [
    "Enfermero/a general o  Especialista en Enfermería del Trabajo - Madrid (Temporal)",
    "Enfermero/a  general o especialista en enfermería del trabajo- Madrid- Temporal",
    "Enfermero/a  general o especialista en enfermería del trabajo- Madrid",
    "Enfermero/a General o Especialista en Enfermería del Trabajo - Empresa cliente (A Coruña)",
    "Enfermero/a general o especialista del trabajo - empresa cliente Mungia",
    "Médico/a General - Empresa cliente- Madrid y Guadalajara",
    "Enfermero/a General o Especialista en Enfermería del Trabajo - Empresa cliente- Madrid (Temporal)",
    _SPMAS_MADRID_CLIENTE,
]


def _resp(text: str):
    r = MagicMock()
    r.status_code = 200
    r.text = text
    r.raise_for_status = lambda: None
    return r


class TestEpreselecEnfermeria:
    def _fetch(self, por_host: dict):
        pedidos = []

        def fake_get(url, **kw):
            pedidos.append(url)
            host = url.split("//")[1].split(".")[0]
            return _resp(por_host.get(host, _listado([])))

        with _con_perfil(DEFAULT), patch.object(
            epreselec.requests, "get", side_effect=fake_get,
        ):
            items = EpreselecSource().fetch(since_date=date(2000, 1, 1))
        return items, pedidos

    def test_de_spmas_solo_empresa_cliente_de_madrid_no_temporal(self):
        items, _ = self._fetch({"spmas": _listado(_SPMAS)})
        assert [it.title for it in items] == [_SPMAS_MADRID_CLIENTE]

    def test_la_oferta_que_pasa_la_reconoce_el_extractor(self):
        items, _ = self._fetch({"spmas": _listado(_SPMAS)})
        assert extract(items[0]) is not None

    def test_fraternidad_no_se_lee(self):
        _, pedidos = self._fetch({})
        hosts = {u.split("//")[1].split(".")[0] for u in pedidos}
        assert hosts == {"spmas", "applus"}

    def test_applus_sin_empresa_cliente_pero_sin_temporales(self):
        """Applus+ es empresa final: no necesita «Empresa cliente»."""
        items, _ = self._fetch({"applus": _listado([
            "Enfermero/a Especialista en Vigilancia de la Salud - Madrid",
            "Enfermero/a del Trabajo - Madrid (Temporal)",
        ])})
        assert [it.title for it in items] == [
            "Enfermero/a Especialista en Vigilancia de la Salud - Madrid",
        ]


class TestEpreselecGenerico:
    def test_empresa_sin_filtro_por_defecto(self):
        emp = EpreselecEmpresa("X", "X", "https://x.epreselec.com")
        assert emp.solo_titulos_con == ()

    def test_perfil_sin_excluir_titulos_no_filtra_temporales(self):
        perfil = dataclasses.replace(DEFAULT, source_params={"epreselec": {
            "empresas": [EpreselecEmpresa("X", "X", "https://x.epreselec.com")],
        }})
        with _con_perfil(perfil), patch.object(
            epreselec.requests, "get",
            return_value=_resp(_listado(["Enfermero/a del Trabajo - Madrid (Temporal)"])),
        ):
            items = EpreselecSource().fetch(since_date=date(2000, 1, 1))
        assert len(items) == 1
