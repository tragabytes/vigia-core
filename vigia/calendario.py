"""
Lo que sale cada año y ninguna fuente trae (`Profile.calendario`, spec 009).

Al llegar el día sale un aviso, una vez al año. Nunca dice que esté abierto: dice
cuándo abrió la última vez. No pasa por la IA.
"""
from __future__ import annotations

from datetime import date, timedelta

MARGEN_DIAS = 30  # si el daily falla ese día, sale en el siguiente; más tarde ya no


def _dia(anio: int, mes_dia: str) -> date:
    mes, dia = map(int, mes_dia.split("-"))
    return date(anio, mes, dia)


def que_toca(citas, avisadas: set, hoy: date) -> list:
    """[(cita, año)] por avisar. El año es el del día apuntado: lo del 28/12 que se
    avisa en enero cuenta como del año anterior."""
    toca = []
    for cita in citas:
        for anio in (hoy.year - 1, hoy.year):
            dia = _dia(anio, cita.dia)
            if dia <= hoy <= dia + timedelta(days=MARGEN_DIAS) and (cita.clave, anio) not in avisadas:
                toca.append((cita, anio))
    return toca


def bloque(cita) -> list:
    from vigia.notifier import _escape

    url = _escape(cita.url).replace('"', "&quot;")
    return [f"📅 <b>Suele abrir ahora: {_escape(cita.titulo)}</b>",
            f"{_escape(cita.ultima_vez)} No sé si ya está abierta: compruébalo.",
            f'🔗 <a href="{url}">Dónde mirarlo</a>']
