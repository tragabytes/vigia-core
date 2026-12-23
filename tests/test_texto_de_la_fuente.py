"""
Lo que cuenta la fuente no se puede perder porque la IA falle ese día.

Fallo que impide: 18 ofertas de TES llegaron el 22/12/2026 con la API sin saldo.
Su plazo solo estaba en el texto de la fuente (la página no se deja leer) y no se
guardaba, así que al día siguiente se resumieron «sin plazo».
"""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock

from tests.test_telegram_caido import _respuesta, _SinDetalles, telegram  # noqa: F401
from vigia import enricher, main as main_module, notifier, storage
from vigia.sources.base import RawItem, Source
from vigia.storage import Item, Storage

URL = "https://www.tes.com/jobs/vacancy/1"
PLAZO = "Enfermería del Trabajo. Plazo de solicitud: hasta el 07/01/2027."


def _daily(monkeypatch, tmp_path, responde, extra=None):
    """Un daily; la IA `responde` o falla. Devuelve (mensajes, textos que leyó)."""
    class _Tes(Source):
        name = "tes"

        def fetch(self, since_date):
            return [RawItem(source="tes", url=URL, title="Enfermero/a del Trabajo",
                            date=date.today(), text=PLAZO, extra=extra or {})]

    leidos = []

    def _enrich(items):
        for it in items:
            if responde:
                leidos.append(it.extra["raw_text"])
                it.is_relevant, it.enriched_version = True, 6
                it.enriched_at = date.today().isoformat() + "T08:00:00"
        return items

    post = MagicMock(return_value=_respuesta())
    monkeypatch.setattr(enricher, "enrich", _enrich)
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: "La página no carga")
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"tes": _Tes})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["tes"])
    monkeypatch.setattr(main_module, "DetailWatcher", _SinDetalles)
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(notifier.requests, "post", post)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr("sys.argv", ["main.py"])
    main_module.main()
    return " ".join(c.kwargs["json"]["text"] for c in post.call_args_list), leidos


def test_si_la_ia_falla_al_dia_siguiente_lee_lo_que_conto_la_fuente(
    telegram, monkeypatch, tmp_path,  # noqa: F811
):
    assert _daily(monkeypatch, tmp_path, responde=False)[1] == []
    _, (leido,) = _daily(monkeypatch, tmp_path, responde=True)
    assert "07/01/2027" in leido and "La página no carga" in leido
    # Resumida, el texto ya no hace falta y no se vuelve a preguntar.
    s = Storage(tmp_path / "seen.db")
    assert s.get_textos() == {}
    s.close()
    assert _daily(monkeypatch, tmp_path, responde=True)[1] == []


def test_una_fuente_puede_pedir_otro_resumen_una_vez_y_sin_avisar(
    telegram, monkeypatch, tmp_path,  # noqa: F811
):
    texto, _ = _daily(monkeypatch, tmp_path, responde=True)
    assert URL in texto
    manana = (date.today() + timedelta(days=1)).isoformat()
    ayer = (date.today() - timedelta(days=1)).isoformat()

    texto, (leido,) = _daily(
        monkeypatch, tmp_path, responde=True, extra={"volver_a_resumir": manana})
    assert "07/01/2027" in leido and texto == ""
    # Con un resumen posterior a la fecha pedida, no se repite.
    assert _daily(monkeypatch, tmp_path, responde=True,
                  extra={"volver_a_resumir": ayer})[1] == []


def test_ni_textos_largos_ni_viejos_se_quedan_en_la_base(tmp_path):
    def _item(n, texto):
        return Item(source="boe", url=f"https://x/{n}", titulo=str(n),
                    fecha=date.today(), categoria="oposicion", extra={"raw_text": texto})

    s = Storage(tmp_path / "seen.db")
    viejo, largo, hoy = _item(1, "a"), _item(2, "a" * 20_001), _item(3, "b")
    s.guardar_textos([viejo], hoy=date.today() - timedelta(days=31))
    s.guardar_textos([largo, hoy])
    assert s.get_textos() == {hoy.id_hash: "b"}
