"""
Lo que no encaja, en una línea (spec 010). La lista de estas pruebas es inventada:
la de verdad es privada y va en un secreto.

Lo grave es poner en una línea algo que sí se podía pedir: de ahí los casos de duda.
"""
from __future__ import annotations

import dataclasses
import logging
from datetime import date

import pytest

from vigia import mensaje_claro, no_encaja, notifier
from vigia.profile import get_active_profile, set_active_profile
from vigia.storage import Item

HOY = date(2026, 12, 29)
TODO = ("doctorado, qts, sin-visado, certificado-eeuu, habilitacion-alemana, nacionalidad,"
        "idioma:francés, idioma:aleman, ingles:c1")


@pytest.fixture(autouse=True)
def lista(monkeypatch):
    monkeypatch.setenv(no_encaja.VARIABLE, TODO)
    monkeypatch.setattr(mensaje_claro, "PROCESOS", {})
    no_encaja._ENTEROS.clear()
    no_encaja._codigos.cache_clear()


@pytest.mark.parametrize("titulo,requisito,dice", [
    ("Assistant Professor", "Ph.D. en Lingüística Hispánica antes del inicio", "doctorado"),
    ("Teacher of Spanish", "QTS (Qualified Teacher Status) imprescindible", "QTS"),
    ("Teacher of Spanish", "Derecho a trabajar en el Reino Unido (no patrocinan visados)",
     "permiso de trabajo"),
    ("Spanish Teacher", "Certificado válido de profesor de español de Nueva Jersey", "estado"),
    ("Lehrkraft", "Erste y Zweite Staatsprüfung para Gymnasium", "alemana"),
    ("MFL", "Capacidad para impartir francés en Secundaria", "también francés"),
    ("MFL", "Alemán C1 como mínimo", "también alemán"),
    ("Teacher of French & Spanish", "", "también francés"),
    ("Profesor", "Nivel C1 de inglés", "inglés C1"),
])
def test_lo_que_exige_algo_de_la_lista(titulo, requisito, dice):
    assert dice in no_encaja.motivo(titulo, [requisito], "ele")


@pytest.mark.parametrize("titulo,requisitos", [
    ("Lecturer", ["MA en Español (PhD preferido)"]),
    ("Lecturer", ["Máster o Ph.D. en Spanish"]),
    ("Lecturer", ["Doctorado valorado"]),
    ("Teacher", ["PGCE con QTS o equivalente"]),
    ("Teacher", ["Derecho a trabajar en la Unión Europea, sin patrocinio de visado"]),
    ("Teacher", ["Derecho a trabajar en el Reino Unido"]),  # no dice que no ayuden
    ("Teacher", ["Certificación de New Jersey",
                 "Certificado limitado para candidatos en proceso de certificación"]),
    ("Lehrer", ["Zweites Staatsexamen", "Alternativa: máster con experiencia"]),
    ("MFL Teacher (French or Spanish)", ["Grado en Francés, Español o materia afín"]),
    ("Profesor", ["Nivel intermedio en inglés, francés o árabe"]),
    ("Professeur", ["Español nativo (o español L1 con francés C2)"]),
    ("Professeur", ["Dominio de los programas franceses"]),
    ("Profesor en Berlín", ["Experiencia docente en Alemania"]),
    ("Language assistant french and spanish", []),
    ("Teacher - French & Spanish", ["Capacidad para enseñar francés, ventaja"]),
    ("Teacher", ["Inglés C1 valorado"]),
    ("Spanish Teacher", []),
])
def test_ante_la_duda_sale_entera(titulo, requisitos):
    assert no_encaja.motivo(titulo, requisitos, "ele") is None


@pytest.mark.parametrize("tipo", ["oposicion", "bolsa", "lectorado", "auxiliar", None])
def test_una_convocatoria_publica_no_se_toca(tipo):
    assert no_encaja.motivo("Plaza", ["Doctorado"], tipo) is None


@pytest.mark.parametrize("valor", ["", "doctorado, dotorado", "idioma:klingon"])
def test_sin_lista_o_mal_escrita_todo_como_siempre(monkeypatch, caplog, valor):
    monkeypatch.setenv(no_encaja.VARIABLE, valor)
    with caplog.at_level(logging.DEBUG):
        for _ in range(3):
            assert no_encaja.motivo("Plaza", ["Doctorado"], "ele") is None
    assert len(caplog.records) == (1 if valor else 0)
    assert "torado" not in caplog.text and "klingon" not in caplog.text  # el log es público


# --- El mensaje -------------------------------------------------------------

@pytest.fixture
def claro():
    antes = get_active_profile()
    set_active_profile(dataclasses.replace(antes, mensaje_claro=True))
    yield
    set_active_profile(antes)


def _oferta(n, titulo, reqs):
    return Item(source="tes", url=f"https://ej.es/{n}?a=1&b=2", titulo=titulo, fecha=HOY,
                categoria="ele", process_type="ele", organismo="Colegio <X>",
                summary=f"Resumen {n}.", requisitos_clave=reqs, is_relevant=True)


def test_lo_que_encaja_primero_y_entero_y_lo_demas_en_una_linea(claro, caplog):
    items = [_oferta(1, "Professor of Spanish", ["Doctorado en Español"]),
             _oferta(2, "Spanish Teacher", ["Grado en Español"])]
    with caplog.at_level(logging.DEBUG):
        texto = notifier._build_message(items, [], HOY)
    assert "Resumen 2." in texto and "Resumen 1." not in texto
    assert texto.index("Spanish Teacher") < texto.index(no_encaja.CABECERA)
    assert ('· <a href="https://ej.es/1?a=1&amp;b=2">Professor of Spanish</a> '
            "(Colegio &lt;X&gt;) — piden doctorado") in texto
    assert not caplog.records


def test_lo_que_se_guarda_en_la_base_no_dice_que_no_encaja(claro, monkeypatch):
    """La base es pública y guarda entero lo que Telegram no acepta."""
    monkeypatch.setattr(notifier, "TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(notifier, "TELEGRAM_CHAT_ID", "1")
    enviado = []
    monkeypatch.setattr(notifier, "_send_chunk",
                        lambda texto, *a, **k: enviado.append(texto) or ["1"])
    items = [_oferta(1, "Professor of Spanish", ["Doctorado en Español"]),
             _oferta(2, "MFL Teacher", ["Capacidad para impartir francés"])]
    with pytest.raises(notifier.TelegramUnavailable) as exc:
        notifier.send(items, [], run_date=HOY)
    guardado = "\n".join(t for _, t, _ in exc.value.pending)
    assert "piden doctorado" in "".join(enviado)
    assert "Resumen 1." in guardado and "Resumen 2." in guardado
    assert "encajan" not in guardado and "piden" not in guardado
