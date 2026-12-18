"""
Tests del DetailWatcher genérico.

Cubre:
  1. Query "items vivos" del Storage filtra por deadline + excluded_sources
     + escoge el title más reciente cuando hay varios snapshots por URL.
  2. Seed mode implícito: primera vez que se ve una URL, guarda sin emitir.
  3. Cambio detectado: emite RawItem con source original y `[snapshot]`.
  4. Sin cambio: no emite.
  5. Build de title limpia `[snapshot XXX]` previo y trunca a 150 chars.
  6. HTTP error en una URL no detiene el resto, queda en last_errors.
  7. Body cap a 16 KB defensivo (test sintético con body grande).
  8. Source excluido no se procesa.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, patch

from vigia.storage import Item, Storage
from vigia.watchers.detail_watcher import (
    DetailWatcher,
    EXCLUDED_SOURCES,
    MAX_BODY_BYTES,
)


def _resp(html: str, status: int = 200):
    r = MagicMock()
    r.status_code = status
    r.text = html
    if status >= 400:
        r.raise_for_status = MagicMock(side_effect=Exception(f"HTTP {status}"))
    else:
        r.raise_for_status = lambda: None
    return r


def _persist_item(storage, **kw):
    """Crea, persiste y enriquece (sólo deadline) un item de test."""
    item = Item(
        source=kw.get("source", "canal_isabel_ii"),
        url=kw.get("url", "https://canal.example.com/x"),
        titulo=kw.get("titulo", "Proceso de prueba"),
        fecha=kw.get("fecha", date(2026, 4, 10)),
        categoria=kw.get("categoria", "oposicion"),
        first_seen_at=kw.get("first_seen_at"),
    )
    storage.save(item)
    deadline = kw.get("deadline_inscripcion")
    if deadline is not None:
        storage._conn.execute(
            "UPDATE items SET deadline_inscripcion = ? WHERE id_hash = ?",
            (deadline, item.id_hash),
        )
        storage._conn.commit()
    if "first_seen_at" in kw:
        # Re-escribimos first_seen_at (save() escribe el del dataclass al
        # insertar, que podría no coincidir con el del kw).
        storage._conn.execute(
            "UPDATE items SET first_seen_at = ? WHERE id_hash = ?",
            (kw["first_seen_at"].isoformat(), item.id_hash),
        )
        storage._conn.commit()
    return item


HTML_BASE = """
<html><body>
<header>cabecera</header>
<main>
  <h1>Convocatoria viva — Enfermería del Trabajo</h1>
  <p>Información del proceso, fechas, plazos, etc.</p>
</main>
<footer>pie</footer>
</body></html>
"""

HTML_MODIFICADO = """
<html><body>
<main>
  <h1>Convocatoria viva — Enfermería del Trabajo</h1>
  <p>NUEVO: Lista provisional de admitidos publicada.</p>
</main>
</body></html>
"""


# --------------------------------------------------------------------------
# Storage.iter_live_items_for_detail_watch
# --------------------------------------------------------------------------


class TestQueryItemsVivos:
    def test_excluye_sources_de_lista_negra(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="boe", url="https://boe.es/a",
                      deadline_inscripcion="2099-01-01")
        _persist_item(s, source="canal_isabel_ii", url="https://canal/x",
                      deadline_inscripcion="2099-01-01")
        rows = s.iter_live_items_for_detail_watch(
            excluded_sources={"boe", "bocm"},
        )
        urls = [r[1] for r in rows]
        s.close()
        assert "https://canal/x" in urls
        assert "https://boe.es/a" not in urls

    def test_deadline_pasado_excluido(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="ciemat", url="https://ciemat/old",
                      deadline_inscripcion="2020-01-01")
        _persist_item(s, source="ciemat", url="https://ciemat/new",
                      deadline_inscripcion="2099-01-01")
        rows = s.iter_live_items_for_detail_watch(
            excluded_sources=set(), today=date(2026, 5, 25),
        )
        urls = [r[1] for r in rows]
        s.close()
        assert "https://ciemat/new" in urls
        assert "https://ciemat/old" not in urls

    def test_sin_deadline_y_first_seen_reciente_incluido(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="ciemat", url="https://ciemat/sin_deadline_reciente",
                      first_seen_at=datetime(2026, 5, 20, 10, 0))
        rows = s.iter_live_items_for_detail_watch(
            excluded_sources=set(),
            days_without_deadline=90,
            today=date(2026, 5, 25),
        )
        urls = [r[1] for r in rows]
        s.close()
        assert "https://ciemat/sin_deadline_reciente" in urls

    def test_sin_deadline_y_first_seen_antiguo_excluido(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="ciemat", url="https://ciemat/antiguo",
                      first_seen_at=datetime(2025, 1, 1, 10, 0))
        rows = s.iter_live_items_for_detail_watch(
            excluded_sources=set(),
            days_without_deadline=90,
            today=date(2026, 5, 25),
        )
        urls = [r[1] for r in rows]
        s.close()
        assert "https://ciemat/antiguo" not in urls

    def test_url_duplicada_devuelve_titulo_mas_reciente(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        url = "https://canal/mismo"
        _persist_item(s, source="canal_isabel_ii", url=url,
                      titulo="Snapshot viejo",
                      first_seen_at=datetime(2026, 5, 1, 10, 0),
                      deadline_inscripcion="2099-01-01")
        _persist_item(s, source="canal_isabel_ii", url=url,
                      titulo="Snapshot nuevo",
                      first_seen_at=datetime(2026, 5, 20, 10, 0),
                      deadline_inscripcion="2099-01-01")
        rows = s.iter_live_items_for_detail_watch(
            excluded_sources=set(), today=date(2026, 5, 25),
        )
        s.close()
        # Una sola fila para la URL, con el título más reciente
        assert len(rows) == 1
        assert rows[0][2] == "Snapshot nuevo"


# --------------------------------------------------------------------------
# DetailWatcher.run + _process_one
# --------------------------------------------------------------------------

class TestDetailWatcher:
    def test_seed_implicito_primera_vez_no_emite_pero_persiste(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="canal_isabel_ii",
                      url="https://canal/seed",
                      titulo="Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_BASE),
        ):
            raws = dw.run()
        snap = s.get_detail_snapshot("https://canal/seed")
        s.close()
        assert raws == []  # seed: no emite
        assert snap is not None
        assert len(snap[0]) == 10  # hash sha1[:10]

    def test_cambio_detectado_emite_raw_item_con_source_original(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="canal_isabel_ii",
                      url="https://canal/change",
                      titulo="Convocatoria Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        # Primera pasada: seed (no emite)
        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_BASE),
        ):
            dw.run()
        # Segunda pasada con HTML modificado: emite snapshot
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_MODIFICADO),
        ):
            raws = dw.run()
        s.close()
        assert len(raws) == 1
        raw = raws[0]
        assert raw.source == "canal_isabel_ii"  # source ORIGINAL
        assert raw.url == "https://canal/change"
        assert "[snapshot " in raw.title
        assert "Convocatoria Enfermería del Trabajo" in raw.title
        assert raw.extra.get("detected_by") == "detail_watcher"
        assert raw.extra.get("previous_hash")  # truthy

    def test_sin_cambio_no_emite(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="canal_isabel_ii",
                      url="https://canal/same",
                      titulo="Algo Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_BASE),
        ):
            dw.run()  # seed
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_BASE),
        ):
            raws = dw.run()  # idéntico
        s.close()
        assert raws == []

    def test_url_sintetica_de_listado_no_se_vigila(self, tmp_path):
        """Fallo que impide: 19 "ACTUALIZACIÓN" de la UAM (jun-sep 2026)
        sobre convocatorias ajenas. El item tenía URL sintética
        `<listado>#<sha1>`; el GET devuelve el listado entero y cualquier
        vecino que cambie saltaba como snapshot del item de Enfermería."""
        s = Storage(db_path=tmp_path / "seen.db")
        sintetica = "https://uni.example/listado#0123456789ab"
        _persist_item(s, source="universidades_madrid", url=sintetica,
                      titulo="Enfermero/a Servicio de Prevención",
                      deadline_inscripcion="2099-01-01")
        _persist_item(s, source="canal_isabel_ii",
                      url="https://canal/real",
                      titulo="Convocatoria Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_BASE),
        ) as get_seed:
            dw.run()  # seed
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_MODIFICADO),
        ) as get_cambio:
            raws = dw.run()
        snap_sintetico = s.get_detail_snapshot(sintetica)
        s.close()
        fetched = {c.args[0] for c in get_seed.call_args_list} | {
            c.args[0] for c in get_cambio.call_args_list
        }
        assert fetched == {"https://canal/real"}  # la sintética ni se pide
        assert snap_sintetico is None
        assert [r.url for r in raws] == ["https://canal/real"]

    def test_portal_spa_de_rtve_no_se_vigila(self, tmp_path):
        """Fallo que impide: error diario "cuerpo vacío tras limpieza" en el
        dashboard (jul-sep 2026). `convocatorias.rtve.es` es una SPA Angular
        cuyo HTML sin JS está vacío: vigilarla falla siempre. El PDF de bases
        de la misma fuente sí se sigue vigilando."""
        s = Storage(db_path=tmp_path / "seen.db")
        portal = "https://www.convocatorias.rtve.es"
        pdf = "https://www.rtve.es/bases.pdf"
        _persist_item(s, source="rtve", url=portal,
                      titulo="Banco de Datos de Enfermería de Empresa",
                      deadline_inscripcion="2099-01-01")
        _persist_item(s, source="rtve", url=pdf,
                      titulo="Banco de Datos de Enfermería de Empresa",
                      deadline_inscripcion="2099-01-01")
        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp("<html><body></body></html>"),
        ) as get:
            dw.run()
        s.close()
        assert {c.args[0] for c in get.call_args_list} == {pdf}
        assert not any("convocatorias.rtve.es" in e for e in dw.last_errors)

    def test_http_error_no_detiene_y_queda_en_last_errors(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="canal_isabel_ii",
                      url="https://canal/ok",
                      titulo="OK Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        _persist_item(s, source="ciemat",
                      url="https://ciemat/down",
                      titulo="Down Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")

        def fake_get(url, **kw):
            if "down" in url:
                return _resp("", status=500)
            return _resp(HTML_BASE)

        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            side_effect=fake_get,
        ):
            dw.run()  # seed
            # Cambiamos HTML para el de OK, dejamos roto el otro
            def fake_get_2(url, **kw):
                if "down" in url:
                    return _resp("", status=500)
                return _resp(HTML_MODIFICADO)
            with patch(
                "vigia.watchers.detail_watcher.requests.get",
                side_effect=fake_get_2,
            ):
                raws = dw.run()
        s.close()
        # El URL OK genera snapshot pese al fallo del down
        urls_emitidas = [r.url for r in raws]
        assert "https://canal/ok" in urls_emitidas
        assert any("down" in e for e in dw.last_errors)

    def test_excluded_sources_no_se_consultan(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="boe", url="https://boe.es/a",
                      titulo="BOE Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        # BOE está en EXCLUDED_SOURCES por defecto
        dw = DetailWatcher(s)
        # patcheamos requests.get para detectar si se invoca
        with patch(
            "vigia.watchers.detail_watcher.requests.get"
        ) as mock_get:
            dw.run()
        s.close()
        assert mock_get.call_count == 0

    def test_ciemat_excluido_por_defecto_no_se_consulta(self, tmp_path):
        # ciemat está en EXCLUDED_SOURCES: su cert no envía el intermedio y el
        # GET genérico (verify=True) revienta con SSLError en cada run. El
        # watcher por defecto no debe tocar items ciemat guardados en BD.
        assert "ciemat" in EXCLUDED_SOURCES
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="ciemat",
                      url="https://www.ciemat.es/ofertas-de-empleo/-/ofertas/oferta/2380",
                      titulo="CIEMAT Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        dw = DetailWatcher(s)  # excluded_sources por defecto
        with patch(
            "vigia.watchers.detail_watcher.requests.get"
        ) as mock_get:
            dw.run()
        s.close()
        assert mock_get.call_count == 0

    def test_epreselec_excluido_por_defecto_no_se_consulta(self, tmp_path):
        """Fallo que impide: 53 avisos de SPMAS del 1/11 al 18/12/2026 que eran
        solo 4 ofertas. ePreselec no tiene página por oferta: el enlace
        `Ofertas.aspx?idOferta=N` devuelve el listado entero de la empresa, así
        que cada alta o baja de cualquier provincia salía como «actualización»
        de cada oferta de Madrid vigilada. Una página pública vecina se sigue
        vigilando."""
        assert "epreselec" in EXCLUDED_SOURCES
        s = Storage(db_path=tmp_path / "seen.db")
        oferta = "https://spmas.epreselec.com/Ofertas/Ofertas.aspx?idOferta=3376479"
        _persist_item(s, source="epreselec", url=oferta,
                      titulo="Enfermero/a general o Especialista en Enfermería "
                             "del Trabajo - Madrid (Temporal)")
        _persist_item(s, source="comunidad_madrid",
                      url="https://sede.comunidad.madrid/oferta-empleo/x",
                      titulo="Proceso de acceso libre Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        dw = DetailWatcher(s)  # excluded_sources por defecto
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_BASE),
        ) as get_seed:
            dw.run()  # seed
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(HTML_MODIFICADO),
        ) as get_cambio:
            raws = dw.run()
        snap_oferta = s.get_detail_snapshot(oferta)
        s.close()
        fetched = {c.args[0] for c in get_seed.call_args_list} | {
            c.args[0] for c in get_cambio.call_args_list
        }
        assert oferta not in fetched
        assert snap_oferta is None
        assert [r.url for r in raws] == [
            "https://sede.comunidad.madrid/oferta-empleo/x"
        ]

    def test_body_grande_se_trunca_a_max_body_bytes(self, tmp_path):
        """Body > 16 KB se trunca defensivamente al persistir."""
        s = Storage(db_path=tmp_path / "seen.db")
        _persist_item(s, source="canal_isabel_ii",
                      url="https://canal/big",
                      titulo="Big Enfermería del Trabajo",
                      deadline_inscripcion="2099-01-01")
        # 50 KB de texto repetido dentro de <main>
        big_html = f"<html><body><main>{'A' * 50_000}</main></body></html>"
        dw = DetailWatcher(s, excluded_sources=frozenset())
        with patch(
            "vigia.watchers.detail_watcher.requests.get",
            return_value=_resp(big_html),
        ):
            dw.run()  # seed con body truncado
        snap = s.get_detail_snapshot("https://canal/big")
        s.close()
        assert snap is not None
        assert len(snap[1].encode("utf-8")) <= MAX_BODY_BYTES

    def test_titulo_largo_se_trunca_a_150_chars(self):
        long_title = "X" * 300
        result = DetailWatcher._build_snapshot_title(long_title, "abc1234567")
        assert len(result) <= 150 + len(" [snapshot abc1234567]") + 2
        assert result.endswith("[snapshot abc1234567]")

    def test_titulo_con_snapshot_previo_se_limpia(self):
        original = "Convocatoria X [snapshot abcd123456]"
        result = DetailWatcher._build_snapshot_title(original, "newhash999")
        assert "[snapshot abcd123456]" not in result
        assert result == "Convocatoria X [snapshot newhash999]"
