"""
¿Puede apuntarse? Lo que dice la primera línea de cada aviso (spec 006).

Un solo veredicto por proceso, para el mensaje, los recordatorios y el panel: el
15/12/2026 Telegram decía «presentar documentación y elegir plaza» y el panel,
«solo para quien ya está en el proceso».

Manda un plazo escrito, después la fase y al final la IA, que sola nunca basta
para un «no»: el 22/12/2026 dio por cerrada una plaza abierta de San Fernando de
Henares. Lo que no se ha podido leer es «no lo sé».

Viaja con su calendario (qué se dice hasta cada día), así que el teléfono no
repite ninguna regla. Aquí no se abre ninguna página: entran datos, salen datos.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from vigia.config import normalize
from vigia.plazos import MESES, cierre_segun_texto, espera_segun_texto, fecha_escrita

DIAS_SIN_FECHA = 45   # sin fecha de cierre: cuánto se da por abierta
LETRAS_LEIDO = 500    # con menos no es un anuncio, es un título o un error
# Lo que un festivo que no es nacional puede alargar un plazo contado: con los de
# Madrid, uno de cada cinco acaba más tarde, hasta 6 días (2024-2027).
DIAS_FESTIVOS = 7

_NO_LEIDO = ("No lo sé seguro:", "no he podido leer el anuncio.")
# Si falla el cálculo: el panel dice que no lo sabe y el mensaje sale como antes.
FALLO = [{"e": "nolose", "k": "nolose", "d": list(_NO_LEIDO)}]

_ESPERA = {
    "oep": "falta que salga la convocatoria.",
    "boe": "el plazo se abre cuando salga en el BOE.",
    "nada": "no dice cuándo se abre el plazo.",
}
# fase → (por qué ya no, para quién es un plazo vivo, a quién le toca hacer algo)
_FASES = {
    "admitidos_provisional": (
        "ya ha salido la lista de admitidos.", "quien se apuntó", "Si te apuntaste:"),
    "admitidos_definitivo": (
        "ya ha salido la lista de admitidos.", "quien se apuntó", "Si te apuntaste:"),
    "examen": ("van por el examen.", "quien se examina", "Si te examinas:"),
    "calificacion": ("ya han salido las notas.", "quien se examinó", "Si te examinaste:"),
    "propuesta_nombramiento": (
        "la selección ya ha terminado.", "aprobados", "Si estás entre los aprobados:"),
}

# La IA resume también lo que no ha podido abrir, y lo confiesa con otras palabras
# cada vez. Solo vale para lo resumido antes de que lo apuntara el programa
# (`marcas["leido"]`): comprobado con los 627 avisos de los dos bots, 23/12/2026.
_A_MEDIAS_RE = re.compile(
    r"no se (?:ha podido|pudo|pueden|puede) (?:acceder|leer|abrir|consultar|verificar|"
    r"confirmar|obtener|recuperar)|no (?:permite|deja) leer|"
    r"no (?:se )?(?:ha )?carg(?:o|a|ado)\b|(?:error|fallo) de carga|sin acceso|"
    r"no (?:esta |fue |es )?(?:accesible|legible)|sin contenido legible|"
    r"(?:texto|contenido) (?:no disponible|incompleto|recibido)|no se dispone del texto|"
    r"solo (?:se )?(?:dispone |consta |conocen? )?(?:d?el |los )?titulo|"
    r"extracto (?:recibido|no (?:incluye|muestra))|"
    r"(?:detalles|visibles|disponibles) en el extracto|"
    r"sin verificar|verificados|verificables|verificar (?:en la url|la oferta)|"
    r"sin datos de [a-z0-9 ]{0,60}disponibles")
_INTERNA_RE = re.compile(r"\W*(?:solo (?:para |por )?)?promocion interna\b(?!.*\blibre\b)", re.S)
_FIN_RE = re.compile(
    r"\b(?:hasta(?: el)?(?: aprox\.?)?|antes del?|al|y el) (?:"
    rf"(\d{{1,2}}) de ({'|'.join(MESES)}) de (\d{{4}})|(\d{{1,2}})/(\d{{1,2}})/(\d{{4}}))\b")
_CERRADA_RE = re.compile(
    r"\besta oferta (?:de empleo )?esta cerrada\b|\bel plazo de inscripcion ha finalizado\b")


# ---------------------------------------------------------------------------
# Lo que se comprueba en el texto de un anuncio
# ---------------------------------------------------------------------------

def se_ha_leido(titulo: str, texto: str) -> bool:
    """¿Es el anuncio? Que la web conteste no basta: puede contestar con un error
    (TES) o con una comprobación anti-robots. Cuenta si nombra el puesto y dice
    algo más."""
    if len(texto) < LETRAS_LEIDO:
        return False
    plano = normalize(texto)
    palabras = set(re.findall(r"[a-z0-9]{4,}", normalize(titulo)))
    return sum(p in plano for p in palabras) >= max(1, min(3, len(palabras) // 2))


def marcas(item, texto: str) -> dict:
    """Lo que el programa ve por su cuenta en el texto de un anuncio, sin la IA:
    `leido`, `pide` (hasta cuándo se puede pedir) y si es `calculada`, `espera`
    (el plazo aún no se ha abierto) y `cerrada` (lo dice su propia web)."""
    if not texto or not texto.strip():
        return {}
    out: dict = {}
    if se_ha_leido(item.titulo, texto):
        out["leido"] = True
    if _CERRADA_RE.search(normalize(texto)):
        out["cerrada"] = True
    # En una lista o una nota, un plazo suelto del texto no es el de apuntarse.
    if item.fase in (None, "convocatoria"):
        escrita = None if item.deadline_estimated else fecha_escrita(
            item.deadline_inscripcion, texto)
        contada = None if escrita else cierre_segun_texto(texto, item.source, item.fecha)
        espera = espera_segun_texto(texto, item.source)
        if escrita:
            out["pide"] = escrita
        elif contada:
            out.update(pide=contada.isoformat(), calculada=True)
        elif espera and not item.deadline_inscripcion:
            out["espera"] = espera
    return out


def marcas_de(item) -> dict:
    return (item.extra or {}).get("porque") or {}


def juntar_marcas(antes: dict, ahora: dict) -> dict:
    """Manda lo de ahora, pero lo que se leyó un día no deja de estar leído ni pierde
    su plazo porque hoy no se abra la página."""
    out = {**antes, **ahora}
    if antes.get("leido"):
        out["leido"] = True
    return out


def leido(item) -> bool:
    """¿Ha leído alguien el anuncio y ha contestado? Que haya resumen no basta: de las
    54 ofertas de TES sin fecha, la IA resumió las 54 sin haber leído ninguna."""
    if item.enriched_version is None and not item.fase:
        return False
    apuntado = marcas_de(item).get("leido")
    if apuntado is not None:
        return apuntado
    dicho = " ".join(filter(None, (item.summary, item.relevance_reason, item.next_action)))
    return not _A_MEDIAS_RE.search(normalize(dicho))


def es_interna(item) -> bool:
    """Solo para quien ya trabaja allí. «Turno libre y promoción interna», no."""
    return bool(marcas_de(item).get("interna")
                or _INTERNA_RE.match(normalize(item.summary or "")))


# ---------------------------------------------------------------------------
# El veredicto
# ---------------------------------------------------------------------------

@dataclass
class Hechos:
    """Lo que se sabe de un proceso. Las fechas, AAAA-MM-DD."""
    movido: str                     # su último movimiento
    vive: str                       # hasta cuándo se sigue
    visto: str = ""                 # cuándo se encontró
    publico: bool = True
    fase: Optional[str] = None      # la última; «otro» (no es una convocatoria), si no hay más
    pide: Optional[str] = None      # plazo para apuntarse
    calculada: bool = False         # ...contado, no escrito
    comprobada: bool = False        # ...visto por el programa en el anuncio
    tramite: Optional[str] = None   # plazo para quien ya está dentro
    tramite_calculado: bool = False
    leido: bool = True
    sin_leer: bool = False          # lo último que ha salido, nadie lo ha leído
    la_ia_dice_no: bool = False
    interna: bool = False
    ya_eres: str = ""               # ...según las bases, para quién: «funcionario de carrera»
    exige: tuple = ()               # lo que piden las bases y no todo el mundo tiene
    cerrada: bool = False           # su propia web dice que está cerrada
    siempre: bool = False           # el perfil la declara siempre abierta
    espera: Optional[str] = None    # clave de `_ESPERA`: aún no se ha abierto

    @property
    def reciente_hasta(self) -> str:
        """Sin fecha de cierre, hasta cuándo se da por abierta. Un portal de ofertas
        solo enseña las que siguen abiertas: cuenta el día en que se vio."""
        desde = self.movido if self.publico else max(self.movido, self.visto)
        return _mas(desde, DIAS_SIN_FECHA)


def _mas(dia: str, dias: int) -> str:
    return (date.fromisoformat(dia) + timedelta(days=dias)).isoformat()


def dia_y_mes(dia: str, con_anio: bool = False) -> str:
    d = date.fromisoformat(dia)
    return f"{d.day} de {MESES[d.month - 1]}" + (f" de {d.year}" if con_anio else "")


def _hasta(h: Hechos, fin: str, calculada: bool, dia: str) -> str:
    # El año, solo si puede confundirse: «hasta el 11 de enero» en diciembre, no.
    fecha = dia_y_mes(fin, fin > _mas(h.movido, 300))
    if fin == dia:
        texto = f"hasta hoy, {fecha}"
    elif fin == _mas(dia, 1):
        texto = f"hasta mañana, {fecha}"
    else:
        texto = f"hasta el {fecha}"
    return texto + (" (calculado)" if calculada else "")


def _puedes(h: Hechos) -> str:
    """«Puedes apuntarte, si tienes euskera C1 y carné de conducir B»: dos cosas como
    mucho, que es la primera línea; todas están en la ficha."""
    if not h.exige:
        return "Puedes apuntarte"
    *otras, ultima = h.exige if len(h.exige) < 3 else (*h.exige[:2], "algo más")
    return "Puedes apuntarte, si tienes " + " y ".join(filter(None, (", ".join(otras), ultima)))


def _dice(h: Hechos, dia: str) -> dict:
    """Qué se dice ese día. Manda la primera que se cumple (plan, §2).

    `e` = estado en el panel; `k` = clase: si, no, nolose, todavia, interna, dentro
    o info; `d` = la frase, en negrita y seguido; `f` = la fecha que cuenta atrás;
    `a` = para quién es lo que haya que hacer («» = para cualquiera; si no está,
    no se manda hacer nada)."""
    vivo, reciente = dia <= h.vive, dia <= h.reciente_hasta
    sigue = "marcha" if h.publico and vivo else "cerrada"
    por_que, quien, si = _FASES.get(h.fase, (None, "quien ya está en el proceso",
                                             "Si ya estás en el proceso:"))
    puedes, coma = _puedes(h), "," * bool(h.exige)

    def di(estado, clase, negrita, resto, fecha=None, para=None):
        out = {"e": estado, "k": clase, "d": [negrita, resto]}
        if fecha:
            out["f"] = fecha
        if para is not None:
            out["a"] = para
        return out

    if h.siempre:
        return di("sinfecha", "si", puedes + coma, "cuando quieras.", para="")
    if h.cerrada and not h.publico:
        return di("cerrada", "no", "Ya no puedes apuntarte:", "la oferta está cerrada.")
    if h.espera and not h.pide and vivo:
        return di("venir", "todavia", "Todavía no puedes apuntarte:", _ESPERA[h.espera])
    if h.pide and h.pide >= dia:
        hasta = _hasta(h, h.pide, h.calculada, dia)
        if h.ya_eres:
            return di("marcha", "interna", f"Solo si ya eres {h.ya_eres},", f"{hasta}.",
                      h.pide, "Si lo eres:")
        if h.interna:
            return di("marcha", "interna", "Solo si ya trabajas allí:",
                      f"promoción interna, {hasta}.", h.pide, "Si ya trabajas allí:")
        if h.la_ia_dice_no and not h.comprobada:
            return di("marcha", "nolose", "No lo sé seguro:",
                      f"pone {hasta}, pero puede que no sea para apuntarse.", h.pide)
        return di("abierta", "si", puedes + coma, f"{hasta}.", h.pide, "")
    if h.tramite and h.tramite >= dia:
        hasta = _hasta(h, h.tramite, h.tramite_calculado, dia)
        if not por_que and not h.la_ia_dice_no:
            return di("marcha", "nolose", "No lo sé seguro:",
                      f"pone {hasta}, pero no deja claro para quién.", h.tramite)
        return di("marcha", "dentro", f"Solo para {quien},", f"{hasta}.", h.tramite, si)

    if h.pide and h.calculada and not (por_que or h.interna or h.ya_eres) and dia <= _mas(
            h.pide, DIAS_FESTIVOS):
        return di("nolose", "nolose", "No lo sé seguro:",
                  f"acabó el {dia_y_mes(h.pide, False)} (calculado), "
                  "pero un festivo puede haberlo alargado.")
    if h.pide:
        no = di(sigue, "no", "Ya no puedes apuntarte:",
                f"acabó {'hacia ' if h.calculada else ''}el {dia_y_mes(h.pide, True)}.",
                para=si if por_que else None)
    elif por_que:
        no = di(sigue, "no", "Ya no puedes apuntarte:", por_que, para=si)
    elif not h.leido and reciente:  # después, la edad ya es una respuesta
        return di("nolose", "nolose", *_NO_LEIDO)
    elif h.leido and h.publico and h.fase == "otro":
        no = di(sigue, "info", "Solo es información:", "no hay nada que pedir.",
                para="Si te afecta:")
    elif not reciente:
        no = di(sigue, "no", "Seguramente ya no puedes apuntarte:",
                f"es del {dia_y_mes(h.movido, True)}.")
    elif h.la_ia_dice_no or (h.publico and not h.fase):
        return di("nolose", "nolose", "No lo sé seguro:", "el anuncio no lo deja claro.")
    elif h.ya_eres:
        return di("marcha", "interna", f"Solo si ya eres {h.ya_eres}:",
                  "no dice hasta cuándo.", para="Si lo eres:")
    elif h.interna:
        return di("marcha", "interna", "Solo si ya trabajas allí:",
                  "promoción interna, no dice hasta cuándo.", para="Si ya trabajas allí:")
    else:
        return di("sinfecha", "si", puedes + ":", "no dice hasta cuándo.", para="")
    # Un «no» de antes no vale si después ha salido algo que nadie ha leído.
    if h.sin_leer and reciente:
        return di("nolose", "nolose", "No lo sé seguro:",
                  "hay un anuncio nuevo y no he podido leerlo.")
    return no


def calendario(h: Hechos) -> list:
    """Qué se dice desde su último movimiento. Cada tramo vale hasta su `h`; el
    último no la lleva. Solo se miran los días en que algo puede cambiar."""
    cortes = {h.movido, _mas(h.reciente_hasta, 1), _mas(h.vive, 1)}
    for fin in filter(None, (h.pide, h.tramite)):
        cortes |= {_mas(fin, -1), fin, _mas(fin, 1), _mas(fin, DIAS_FESTIVOS + 1)}
    tramos, previo = [], None
    for dia in sorted(c for c in cortes if c >= h.movido):
        dicho = _dice(h, dia)
        if dicho == previo:
            continue
        if tramos:
            tramos[-1]["h"] = _mas(dia, -1)
        tramos.append(dict(dicho))
        previo = dicho
    return tramos


def tramo(dice: list, hoy: date) -> dict:
    """Lo que toca hoy. Es lo único que repite `panel.js`."""
    dia = hoy.isoformat()
    return next((t for t in dice if t.get("h", "9999") >= dia), dice[-1])


def cuadra(accion: str, fechas: set, dia: str) -> bool:
    """¿Puede ir lo que hay que hacer debajo de la primera línea? No, si manda hacer
    algo que ya no se puede («elegir plaza entre el 15 y el 28 de octubre», el 29) o
    da otra fecha («hasta aprox. 25/12», y arriba el 28)."""
    fines = []
    for d, mes, a, d2, m2, a2 in _FIN_RE.findall(accion.lower()):
        try:
            fines.append(date(int(a or a2), int(m2) if m2 else MESES.index(mes) + 1,
                              int(d or d2)).isoformat())
        except ValueError:  # 31 de febrero
            continue
    return not fines or (max(fines) in fechas if fechas else max(fines) >= dia)


def donde_se_pide(leido: dict, clase: str) -> Optional[str]:
    """Lo que hay que hacer, según las bases y no según la IA. Solo si se puede."""
    if clase in ("si", "interna") and "t" in leido.get("donde", {}):
        return f"Se pide {leido['donde']['t']}."
    return None


def sin_las_bases(accion: Optional[str]) -> Optional[str]:
    """Lo que hay que hacer, sin «Consultar bases en BOCCE nº 6623»: si se han leído, sobra,
    y si no, ya se dice dónde están."""
    quedan = [x for x in re.split(r"(?<=[.;])\s+", accion or "") if "solicitud" in normalize(x)
              or not re.match(r"(?:consult|revis|lee)\w* (?:las )?bases\b", normalize(x))]
    return re.sub(r";$", ".", " ".join(quedan)) or None


def para_quien(prefijo: str, accion: str) -> str:
    """«Presentar documentación» → «Si estás entre los aprobados: presentar…»."""
    if not prefijo or accion.startswith("Si "):
        return accion
    if accion[1:2].islower():  # «IPS» o «DNI» se quedan como están
        accion = accion[0].lower() + accion[1:]
    return f"{prefijo} {accion}"
