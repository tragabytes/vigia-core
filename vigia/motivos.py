"""
¿Por qué me llega? Las tres frases de cada convocatoria y su prueba (spec 006, fase 3).

«Porque…», «Hoy…» y «Ahora…» salen de plantillas y de datos comprobados: la IA no escribe
ninguna (R-006). Lo que va entre comillas está tal cual en el anuncio o en sus bases, y es
de esa convocatoria: la página de Las Rozas tiene 56 a la vez (R4).

Aquí no se abre ninguna página: entran datos, salen datos.
"""
from __future__ import annotations

import re
from datetime import date
from functools import lru_cache
from typing import Optional

from vigia import porque
from vigia.config import normalize
from vigia.plazos import MESES, donde_pone_el_plazo, donde_pone_la_fecha
from vigia.profile import get_active_profile

LETRAS = 75          # lo que cabe de cada cita en un teléfono: dos o tres líneas
LETRAS_DICHO = 80    # y entre comillas, dentro de una frase
_SUELTOS = " .,;–—-•·"  # lo que no se enseña al empezar una cita
BOLETINES = {"boe": "BOE", "bocm": "BOCM"}
# Lo que el bot añade a un título: la versión de la página y la fecha de una novedad.
_AÑADIDO_RE = re.compile(r"\s*(?:\[snapshot [0-9a-f]+\]|\(\d\d/\d\d/\d{4}\))$")
_COMO_SE_LLAMA = {"oposicion": "esta oposición", "bolsa": "esta bolsa", "interinaje": "esta bolsa",
                  "ele": "esta oferta", "privada": "esta oferta", "temporal": "esta oferta"}
_LISTA = r"\b(?:lista|relacion)\w* (?:\w+ ){0,4}admitid[oa]s"
_PARA_QUIEN_RE = {
    "interna": r"promocion interna",
    "propuesta_nombramiento": r"\baspirantes (?:aprobad|seleccionad)[oa]s"
                              r"|\brelacion (?:\w+ )?de aprobad[oa]s",
    "admitidos_provisional": _LISTA, "admitidos_definitivo": _LISTA,
}


# ---------------------------------------------------------------------------
# Citar: buscar como buscan los patrones y enseñar lo que está escrito
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _letra(c: str) -> str:
    return normalize(c)


def _plano(texto: str) -> tuple:
    """El texto como lo ven los patrones del perfil, y de dónde sale cada letra."""
    plano, de = [], []
    for i, c in enumerate(texto):
        for x in _letra(c):
            plano.append(x)
            de.append(i)
    return "".join(plano), de


def _tramo(texto: str, de: list, ini: int, fin: int) -> tuple:
    """Lo encontrado, en el original y con las palabras enteras: «Enfermero/a»."""
    ini, fin = de[ini], de[fin - 1] + 1
    while ini and texto[ini - 1].isalnum():
        ini -= 1
    while fin < len(texto) and texto[fin].isalnum():
        fin += 1
    cola = re.match(r"/\w{1,3}\b|\(\w{1,3}\)", texto[fin:fin + 5])
    return ini, fin + (cola.end() if cola else 0)


def _busca(patron: str, texto: str) -> Optional[tuple]:
    plano, de = _plano(texto)
    m = re.search(patron, plano)
    return _tramo(texto, de, *m.span()) if m and m.group() else None


def palabras(*textos: str) -> Optional[tuple]:
    """`(texto, dónde empiezan, dónde acaban)` las palabras por las que el perfil busca
    este anuncio. Los patrones van de lo más propio a lo menos: manda su orden. Los que
    necesitan otra palabra al lado, no: ahí manda el título."""
    perfil, planos = get_active_profile(), [(t, *_plano(t)) for t in textos if t]
    for patron in perfil.strong_patterns:
        for texto, plano, de in planos:
            m = re.search(patron, plano)
            if m:
                return (texto, *_tramo(texto, de, *m.span()))
    for texto, plano, de in planos:
        for contexto, confirma in perfil.weak_context_patterns:
            for m in re.finditer(contexto, plano):
                desde = max(0, m.start() - 100)
                c = re.search(confirma, plano[desde:m.end() + 100])
                if c:
                    a, b = desde + c.start(), desde + c.end()
                    ini, fin = min(a, m.start()), max(b, m.end())
                    # Las dos juntas, si son de la misma frase: «plazas de profesores».
                    if fin - ini <= 60 and not re.search(r"[.:;()\n]", texto[de[ini]:de[fin - 1]]):
                        a, b = ini, fin
                    return (texto, *_tramo(texto, de, a, b))
    return None


def _junta(texto: str) -> str:
    return re.sub(r"\s+", " ", texto)


def trozo(texto: str, ini: int, fin: int, suelto: bool = False) -> dict:
    """`{t, m}`: su párrafo, o lo que quepa alrededor, y dónde está dentro lo que cuenta.
    `suelto`: si está solo en su casilla, con lo de encima: «Fecha límite 30/12/2026»."""
    a = texto.rfind("\n", 0, ini) + 1
    b = texto.find("\n", fin)
    b = len(texto) if b < 0 else b
    while suelto and a and b - a < 45:
        a = texto.rfind("\n", 0, a - 1) + 1
    antes, dentro = _junta(texto[a:ini]).lstrip(_SUELTOS), _junta(texto[ini:fin])
    despues = _junta(texto[fin:b]).rstrip()
    sitio = max(0, LETRAS - len(dentro))
    izda = min(len(antes), max(sitio // 2, sitio - len(despues)))
    if izda < len(antes):  # por palabras enteras
        antes = "… " + antes[len(antes) - izda:].partition(" ")[2]
    dcha = sitio - izda
    if dcha < len(despues):
        despues = despues[:dcha].rpartition(" ")[0].rstrip(" ,;:(") + "…"
    return {"t": antes + dentro + despues, "m": [len(antes), len(antes) + len(dentro)]}


# La fecha de cierre puede salir también como la de otra cosa: «publicada el 26 de noviembre».
_ES_EL_PLAZO_RE = re.compile(
    r"\b(?:plazo|hasta|finaliz|termina|acaba|cierr|limite|solicitud|inscri|deadline|closing|apply)"
    r"|\bdel? \d{1,2}(?: de \w+)? al $")
# `<listado>#<sha1[:12]>`: una página para muchos anuncios.
_COMPARTIDA_RE = re.compile(r"#[0-9a-f]{12}$")
_ES_DE_OTRA_COSA_RE = re.compile(
    r"\b(?:publicad[oa]s?|resolucion|orden|acuerdo|fecha|actuacion)(?: del?| el)?\s*$")


def _titulo(item) -> str:
    """El suyo, o "" si lo ha escrito el bot con datos sueltos: ahí no hay qué citar."""
    if item.source in get_active_profile().panel.get("titulos_propios", ()):
        return ""
    return _AÑADIDO_RE.sub("", item.titulo).strip()


def _plazo(item, texto: str, fechas: tuple) -> tuple:
    """`(la fecha que prueba, dónde lo pone)`."""
    escrita = None if item.deadline_estimated else item.deadline_inscripcion
    for fecha in (escrita, *fechas):
        for donde in donde_pone_la_fecha(fecha, texto):
            antes = normalize(texto[max(0, donde[0] - 160):donde[0]])
            if _ES_EL_PLAZO_RE.search(antes) and not _ES_DE_OTRA_COSA_RE.search(antes):
                return fecha, donde
    return donde_pone_el_plazo(texto, item.source, item.fecha)


def citas(item, texto: str = "", fechas: tuple = ()) -> list:
    """Lo que se puede enseñar de un anuncio. `k`: 0, por qué lo busca el perfil; 1, su
    plazo, con la fecha que prueba (`f`); 2, para quién es (`de`)."""
    out, titulo = [], _titulo(item)
    # Los datos abiertos del Ayuntamiento: «A2 · F · Enfermero/a del Trabajo · E».
    hallado = palabras(*titulo.split(" · "), texto)
    if hallado:
        out.append({"k": 0, **trozo(*hallado)})
    motivo = _motivo(item, out[0] if out else None)
    dicho = motivo and hallado and re.search("«(.+?)»", motivo.frase)
    en = hallado[0].find(dicho.group(1), *hallado[1:]) if dicho else -1
    if en >= 0:  # de todo el nombre, solo lo que dice la frase: «Sanidad y Consumo»
        out[0].update(trozo(hallado[0], en, en + len(dicho.group(1))))
    for t in (titulo, texto) if motivo and motivo.prueba else ():
        donde = _busca(motivo.prueba, t)
        if donde and (t, *donde) != hallado:
            out.append({"k": 0, **trozo(t, *donde)})
            break
    fecha, donde = _plazo(item, texto, fechas)
    if donde:
        out.append({"k": 1, "f": fecha, **trozo(texto, *donde, suelto=True)})
    de = "interna" if porque.es_interna(item) else item.fase
    for t in (texto, titulo) if de in _PARA_QUIEN_RE else ():
        donde = _busca(_PARA_QUIEN_RE[de], t)
        if donde:
            out.append({"k": 2, "de": de, **trozo(t, *donde)})
            break
    return out


def _suyas(item, fechas: tuple) -> list:
    """Las que se guardaron al leerlo; si no, las de su título y, si es una página
    vigilada, las del texto que se guardó, salvo que sea de muchos anuncios (R4)."""
    out = (item.extra or {}).get("citas")
    if out is None:
        texto = "" if _COMPARTIDA_RE.search(item.url) else item.raw_text or ""
        return citas(item, texto, fechas)
    return out if any(c["k"] == 0 for c in out) else citas(item) + out


# ---------------------------------------------------------------------------
# Las tres frases
# ---------------------------------------------------------------------------

def _dicho(cita: dict) -> str:
    dicho = cita["t"][slice(*cita["m"])]
    if len(dicho) > LETRAS_DICHO:
        dicho = dicho[:LETRAS_DICHO].rpartition(" ")[0] + "…"
    return dicho


def _motivo(item, cita: Optional[dict], nueva: bool = False):
    """El que declara el perfil: para esas palabras o, si no las hay, para su fuente. Con
    `nueva`, el de una regla más nueva que el anuncio y que ya estaba cuando se vio."""
    dice = _dicho(cita) if cita else ""
    es_de = min(item.fecha.isoformat(), porque.marcas_de(item).get("pide") or "9999")
    for m in get_active_profile().motivos:
        if bool(m.desde) == nueva and (
                not nueva or es_de < m.desde <= item.first_seen_at.date().isoformat()) and (
                re.search(m.patron, normalize(dice)) if m.patron
                else m.fuente == item.source and not (dice and palabras(dice))):
            return m
    return None


def _desde(primero: date, hoy: date) -> str:
    mes = MESES[primero.month - 1]
    return mes if (hoy - primero).days < 330 else f"{mes} de {primero.year}"


def _por_que(item, cita: Optional[dict], tipo: str, primero: Optional[date], dia: date) -> str:
    """`primero`: desde cuándo se sigue, si ya se había avisado de otro paso."""
    dice, motivo = _dicho(cita) if cita else "", _motivo(item, cita)
    if primero:
        es = (motivo.frase if motivo else "" if not dice
              else f"dice «{dice}»" if re.match("plaza|puesto|bolsa", dice.lower())
              else f"es de «{dice}»")
        return (f"Porque sigo {_COMO_SE_LLAMA.get(tipo, 'esta convocatoria')} "
                f"desde {_desde(primero, dia)}" + (f": {es}." if es else "."))
    if motivo:
        return f"Porque {motivo.frase}."
    if not dice:
        return ("Porque en el anuncio salía algo de lo que busco, pero no guardé el texto "
                "y no te lo puedo enseñar.")
    nueva = _motivo(item, cita, nueva=True)
    if nueva:
        return f"Porque dice «{dice}»: {nueva.frase}."
    madrid = item.source == "bocm" or "(madrid)" in item.titulo.lower()
    return f"Porque dice «{dice}»" + (" y es de la Comunidad de Madrid." if madrid else ".")


def _que_dia(item, dia: date, seguia: bool) -> dict:
    """`{f, t}`: el día y qué pasó, para decirlo ese mismo día y para decirlo después."""
    if item.source in BOLETINES:
        en = f"en el {BOLETINES[item.source]}."
        return {"f": item.fecha.isoformat(), "t": [f"ha salido {en}", f"salió {en}"]}
    if seguia and "[snapshot" in item.titulo:
        t = ["ha cambiado su web.", "cambió su web."]
    elif seguia:
        t = ["he visto algo nuevo.", "vi algo nuevo."]
    else:
        t = ["la he visto por primera vez.", "la vi por primera vez."]
    return {"f": dia.isoformat(), "t": t}


def que_dia(h: dict, hoy: date) -> str:
    """Para el chat, con su fecha: «ayer» dejaría de serlo antes de que se lea. El panel, que
    se mira cada día, lo escribe él (`queDia`)."""
    if h["f"] >= hoy.isoformat():
        return f"Hoy {h['t'][0]}"
    lejos = (hoy - date.fromisoformat(h["f"])).days > 300
    return f"El {porque.dia_y_mes(h['f'], lejos)} {h['t'][1]}"


_DESPUES = {"ha salido": "salió", "ha cambiado": "cambió", "he visto": "vi",
            "la he visto": "la vi"}


def ese_dia(mensaje: str) -> str:
    """Un mensaje que llega con retraso: lo de hoy fue ese día (R15)."""
    return re.sub(rf"^Hoy ({'|'.join(_DESPUES)})\b",
                  lambda m: f"Ese día {_DESPUES[m.group(1)]}", mensaje, flags=re.M)


def _marca(frase: str, dato: str) -> dict:
    """La frase de unas bases, con lo que cuenta marcado: de la primera a la última
    palabra del dato que estén en ella."""
    suyas = {normalize(p)[:5] for p in re.findall(r"\w{4,}", dato)}
    sitios = [(normalize(m.group())[:5], *m.span()) for m in re.finditer(r"\w+", frase)]
    sitios = [s for s in sitios if s[0] in suyas]
    todas = {s[0] for s in sitios}
    # El tramo más corto que las tenga todas: «cuerpo» puede salir otra vez al final.
    _, ini, fin = min(((b - a, a, b) for k, (_, a, _) in enumerate(sitios)
                       for j, (_, _, b) in enumerate(sitios)
                       if j >= k and {s[0] for s in sitios[k:j + 1]} == todas),
                      default=(0, 0, len(frase)))
    if sitios and fin - ini > LETRAS_DICHO:
        ini, fin = sitios[0][1:]
    # «…de la clase B», «inglés B2», «dos años»: lo corto también cuenta.
    cola = re.match(r"\s(?:[A-D]\d?|[+\w]{1,2}\d?)\b", frase[fin:])
    return trozo(frase, ini, fin + (cola.end() if cola and cola.group()[1].isupper() else 0))


_EUROS_RE = re.compile(r"\d[\d.]*(?:,\d{1,2})?\s*(?:euros?\b|€)", re.I)


def _de_las_bases(datos: dict) -> list:
    out = [{"k": 2, **_marca(x["f"][0], x.get("t", ""))}
           for x in datos.get("exige", ()) if "s" not in x][:1]
    tasa = datos.get("tasa")
    m = tasa and _EUROS_RE.search(tasa["f"][0])
    if m:
        out.append({"k": 2, **trozo(tasa["f"][0], *m.span())})
    return out


def explica(grupo: list, avisados: list, tipo: str, fechas: set, datos: dict) -> dict:
    """`{p, h, c}`: por qué, qué día y la prueba. `avisados`: los que se mandaron, que «Hoy»
    habla del último; `fechas`: las del veredicto, que un plazo viejo no prueba nada."""
    ultimo = avisados[-1]
    dia, primero = (i.first_seen_at.date() for i in (ultimo, avisados[0]))
    seguia = primero < dia
    fechas = sorted(filter(None, fechas))
    todas = [(i, c) for i in reversed(grupo) for c in _suyas(i, tuple(fechas))]
    de, dice = next(((i, c) for i, c in todas if c["k"] == 0), (ultimo, None))
    nombre = _donde(de)
    c = [{"s": nombre, **dice}] if dice else []
    c += [{"s": "Dentro del anuncio", **x} for i, x in todas
          if i is de and x["k"] == 0 and x is not dice]
    plazo = next(((i, x) for i, x in todas if x["k"] == 1 and x["f"] in fechas), None)
    if plazo:
        c.append({"s": "El plazo" + (f" · {_donde(plazo[0])}" if plazo[0] is not de else ""),
                  **plazo[1]})
    bases = _de_las_bases(datos)
    quien = next(((i, x) for i, x in todas if x["k"] == 2), None)
    if bases:
        c += [{"s": "Las bases", **x} for x in bases]
    elif quien:
        c.append({"s": "Para quién es", **quien[1]})
    if not dice and _titulo(de):  # el título, sin nada marcado
        c.insert(0, {"s": nombre, "k": 0, "t": trozo(_titulo(de).lstrip(_SUELTOS), 0, 0)["t"]})
    for antes, x in zip(c[:], c[1:]):
        if x["s"] == antes["s"]:
            x["s"] = None
    return {"p": _por_que(de, dice, tipo, primero if seguia else None, dia),
            "h": _que_dia(ultimo, dia, seguia),
            "c": [{k: x[k] for k in ("s", "k", "t", "m") if x.get(k) is not None} for x in c]}


def _donde(item) -> str:
    if item.source in BOLETINES:
        return f"{BOLETINES[item.source]}, {porque.dia_y_mes(item.fecha.isoformat())}"
    return get_active_profile().nombres_fuente.get(item.source, "Su web")


def _euros(n: float) -> str:
    return f"{n:.2f}".replace(".00", "").replace(".", ",") + "\u00a0€"


def ahora(t: dict, publico: bool, datos: dict, sin_leer: str = "", solo: str = "") -> str:
    """Qué hacer en ese tramo del veredicto. `sin_leer`: por qué no se han leído las
    bases; `solo`: para quién era, si no era para cualquiera."""
    clase, resto = t["k"], t["d"][1]
    # «hasta mañana, 28 de diciembre (calculado)» → «hasta mañana»
    hasta = "f" in t and re.search(r"\bhasta [^.,(]*", resto)
    if clase == "si":
        if "cuando quieras" in resto:
            return "Ahora apúntate cuando quieras."
        if not publico:
            return "Ahora apúntate, si te encaja."
        if not datos:
            return "Ahora lee las bases antes de apuntarte" + (f": {sin_leer}." if sin_leer else ".")
        # La dirección entera la lleva el botón: aquí, solo la web.
        donde = re.sub(r"((?:[\w-]+\.)+\w+)/\S*", r"\1", datos.get("donde", {}).get("t", ""))
        tasa = datos.get("tasa", {}).get("e")
        return (f"Ahora pídela {donde}" if donde else "Ahora apúntate") + (
            f"{',' if ',' in donde else ''} y paga la tasa: {_euros(tasa)}." if tasa else ".")
    if clase == "nolose":
        return f"Ahora ábrelo y mira si {'es para ti' if hasta else 'hay plazo'}."
    if clase == "todavia":
        return f"Ahora nada: {resto}"
    if clase in ("interna", "dentro"):
        quien = (t["d"][0] if clase == "interna" else f"solo {t.get('a', '')}").strip(" ,:")
        return "Ahora, " + quien.replace("Solo", "solo").replace("Si ", "si ") + (
            f": tienes {hasta.group().strip()}." if hasta else ".")
    if clase == "info":
        return "Ahora nada: solo es información."
    if solo:
        return f"Ahora nada: era solo para {solo}."
    if t.get("a"):  # «Si te apuntaste:» → «si no te apuntaste»
        return f"Ahora nada, {t['a'].rstrip(':').replace('Si ', 'si no ', 1)}."
    return "Ahora nada: ya no se puede pedir."
