"""
Recordatorios de cierre de plazo solo para los tipos de proceso que el perfil
quiere recordar (D70).

Laureano (21/12/2026), en docencia: los recordatorios solo para procesos
públicos (oposiciones, bolsas, traslados, lectorados). Las ofertas de colegios
(«privada») y de español para extranjeros («ele») se avisan una vez, al salir.
Del 16/10 al 21/12 eran 577 de los 643 recordatorios de docencia.

Fallos que impiden estos tests:
- Que una oposición o un lectorado deje de dar recordatorios. Nadie lo notaría:
  simplemente no llegaría el aviso de que cierra el plazo.
- Que un item sin clasificar (el enricher falló) se quede sin recordatorio.
- Que enfermería (perfil sin lista) pierda algún recordatorio.
"""
from __future__ import annotations

import dataclasses
from contextlib import contextmanager
from datetime import date, timedelta

from vigia import profile as profile_mod
from vigia._default_profile import DEFAULT
from vigia.sources.base import Source
from vigia.storage import Item, Storage

OFERTAS = ("privada", "ele")


@contextmanager
def _con_perfil(perfil):
    profile_mod.set_active_profile(perfil)
    try:
        yield
    finally:
        profile_mod.set_active_profile(None)  # vuelve al DEFAULT perezoso


def _seed(storage, *, url, titulo, deadline, process_type):
    """Item relevante con plazo y tipo de proceso (source=boe: el
    DetailWatcher no lo abre, así main() no sale a la red)."""
    item = Item(
        source="boe", url=url, titulo=titulo,
        fecha=date(2026, 1, 1), categoria="oposicion",
    )
    storage.save(item)
    storage._conn.execute(
        "UPDATE items SET deadline_inscripcion = ?, is_relevant = 1, "
        "process_type = ? WHERE id_hash = ?",
        (deadline, process_type, item.id_hash),
    )
    storage._conn.commit()


def _sembrar_tipos(storage, today):
    plazo = (today + timedelta(days=3)).isoformat()
    _seed(storage, url="https://e/opo", titulo="Oposición",
          deadline=plazo, process_type="oposicion")
    _seed(storage, url="https://e/lect", titulo="Lectorado",
          deadline=plazo, process_type="lectorado")
    _seed(storage, url="https://e/tras", titulo="Traslados",
          deadline=plazo, process_type="concurso_traslados")
    _seed(storage, url="https://e/sin", titulo="Sin clasificar",
          deadline=plazo, process_type=None)
    _seed(storage, url="https://e/ele", titulo="Spanish Teacher",
          deadline=plazo, process_type="ele")
    _seed(storage, url="https://e/priv", titulo="Colegio privado",
          deadline=plazo, process_type="privada")


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

class TestStorageTiposExcluidos:
    def test_sin_lista_entran_todos(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        today = date(2026, 12, 21)
        _sembrar_tipos(s, today)
        titulos = sorted(r.titulo for r in s.iter_items_with_open_deadline(today))
        s.close()
        assert titulos == sorted([
            "Oposición", "Lectorado", "Traslados", "Sin clasificar",
            "Spanish Teacher", "Colegio privado",
        ])

    def test_ofertas_fuera_y_lo_publico_y_sin_clasificar_dentro(self, tmp_path):
        s = Storage(db_path=tmp_path / "seen.db")
        today = date(2026, 12, 21)
        _sembrar_tipos(s, today)
        titulos = sorted(
            r.titulo for r in s.iter_items_with_open_deadline(today, OFERTAS)
        )
        s.close()
        assert titulos == sorted(
            ["Oposición", "Lectorado", "Traslados", "Sin clasificar"]
        )


# ---------------------------------------------------------------------------
# Perfil
# ---------------------------------------------------------------------------

def test_enfermeria_no_excluye_ningun_tipo():
    """El perfil por defecto (enfermería) recuerda todo, como antes."""
    assert DEFAULT.deadline_reminder_excluded_types == ()


# ---------------------------------------------------------------------------
# main(): lee la lista del perfil activo al usarla
# ---------------------------------------------------------------------------

class _SilentSource(Source):
    name = "silent"

    def fetch(self, since_date):
        return []


def _recordatorios_de_un_run(monkeypatch, tmp_path, perfil):
    from vigia import main as main_module
    from vigia import storage as storage_module

    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"silent": _SilentSource})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["silent"])
    db = tmp_path / "seen.db"
    monkeypatch.setattr(storage_module, "DB_PATH", db)
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "dash"))

    s = Storage(db_path=db)
    _sembrar_tipos(s, date.today())
    s.close()

    cap = {}

    def fake_send(items, errors, run_date=None, reminders=None):
        cap["reminders"] = reminders

    monkeypatch.setattr(main_module, "send", fake_send)
    monkeypatch.setattr("sys.argv", ["main.py"])
    with _con_perfil(perfil):
        main_module.main()
    return sorted(r.titulo for r in (cap.get("reminders") or []))


class TestMainSoloPublicos:
    def test_perfil_con_lista_no_recuerda_ofertas(self, monkeypatch, tmp_path):
        perfil = dataclasses.replace(
            DEFAULT, deadline_reminder_excluded_types=OFERTAS
        )
        titulos = _recordatorios_de_un_run(monkeypatch, tmp_path, perfil)
        assert titulos == sorted(
            ["Oposición", "Lectorado", "Traslados", "Sin clasificar"]
        )

    def test_perfil_sin_lista_recuerda_todo(self, monkeypatch, tmp_path):
        titulos = _recordatorios_de_un_run(monkeypatch, tmp_path, DEFAULT)
        assert "Spanish Teacher" in titulos
        assert "Colegio privado" in titulos
        assert len(titulos) == 6
