"""
Las bases, por apartados, y qué frases están de verdad en ellas (spec 006, fase 2).

La IA señala cada dato con la frase de donde sale y aquí se comprueba: si la frase
no está tal cual, el dato no se dice. Un requisito, además, tiene que estar en el
apartado de requisitos: las bases de Donostia piden el C1 de euskera, pero el de
inglés solo da puntos.

Aquí no se abre ninguna página ni se llama a la IA: entra texto y sale texto.
"""
from __future__ import annotations

import re
from typing import NamedTuple, Optional

from vigia.config import normalize

# Lo que se le da a leer a la IA. Las de la Escala de Gestión de Organismos Autónomos,
# sin tribunal, temario ni protección de datos, ocupan 36.800 letras.
TOPE_LETRAS = 40_000


class Apartado(NamedTuple):
    tipo: str    # "requisitos", "sirve", "no" o "" (el título no dice nada conocido)
    titulo: str
    texto: str


# ---------------------------------------------------------------------------
# Separar los apartados
# ---------------------------------------------------------------------------

_UNIDADES = {"primer": 1, "segund": 2, "tercer": 3, "cuart": 4, "quint": 5, "sext": 6,
             "septim": 7, "octav": 8, "noven": 9}
_ORDINAL = (r"(?:(?:d[eé]cim[oa]|vig[eé]sim[oa])[\s-]?)?(?:primer|segund|tercer|cuart|quint|"
            r"sext|s[eé]ptim|octav|noven)[oa]|(?:und[eé]|duod[eé]|d[eé]|vig[eé]s?)c?im[oa]")
# «1ª OBJETO», «Primera.    Objeto», «2.- Proceso», «BASE TERCERA:» y «Primera» sola en
# su línea. «1.1» no: es un punto de dentro.
_CABECERA_RE = re.compile(
    r"\s*(?:(?:base|cl[aá]usula|norma|art[ií]culo)\s+)?"
    rf"(?:(?P<num>\d{{1,2}})(?:\s?\.?(?P<ord>[ªºa°])(?!\w)|(?=\s?[.)\-–—])(?!\s?\.\s?\d))"
    rf"|(?P<letra>{_ORDINAL})\b)(?P<marca>[\s.:)\-–—]*)(?P<titulo>.*)", re.I)

# «1 DESCRIPCIÓN DEL PUESTO DE TRABAJO», sin punto: las del Banco de España. Se prueba solo
# si las demás no dan nada: así empieza también la fila de una tabla.
_SIN_PUNTO_RE = re.compile(
    r"\s*(?P<num>\d{1,2})\s+(?P<titulo>[A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ ,;:()/\-–\"«»]{5,})$")

# Se reconocen por el título. Hay títulos que nombran algo que interesa y son de otra
# cosa («Documentación acreditativa de los requisitos»): manda lo que se diga antes.
_SIRVE_RE = re.compile(
    r"requisit|condiciones (?:de|que|general|para|exigi)|participantes|aspirantes|"
    r"solicitud|instancia|tasas?\b|derechos de examen|plazo|inscripcion|admi(?:sion|tid)|"
    r"proceso|procedimiento|sistema|ejercicio|prueba|oposicion|concurso|seleccion|fase|"
    r"merito|calificacion|puntuacion|valoracion|baremo|publicidad|publicacion|anuncio|"
    r"notificacion|comunicacion|informacion|objeto|normas? general|caracteristica|"
    r"descripcion|ambito|plazas?\b|puestos?\b|convocatoria")
_NO_SIRVE_RE = re.compile(
    r"tribunal|organo|comision|proteccion|datos (?:de caracter )?personal|recurso|"
    r"nombramiento|contrat|incompatib|temario|programa|bolsa|listas? (?!de admi)|impugna|"
    r"norma final|incidencia|posesion|practicas|documenta|documento|aprobados|"
    r"finalizacion|superacion|resolucion|renuncia|destino|embarazo|discapacidad|legislacion")
# «Plazo de presentación de solicitudes y de la documentación de los requisitos» no es.
_REQUISITOS_RE = re.compile(
    r"(?:(?!solicitud|instancia|plazo|tasa).)*?(?:requisit|condiciones (?:de|que|general|para|exigi))"
    r"|participantes")
_ANEXO_RE = re.compile(r"\s*ANEXO[\sIVXLC\d.:ºª\-–—]*")


def _numero(m) -> int:
    if m["num"]:
        return int(m["num"])
    palabra = re.sub(r"\s", "", normalize(m["letra"]))
    for raiz, vale in (("undecim", 11), ("duodecim", 12)):
        if palabra.startswith(raiz):
            return vale
    decena = 0
    for raiz, vale in (("decim", 10), ("vigesim", 20)):
        if palabra.startswith(raiz):  # «decimotercera», «décima tercera», «décima»
            decena, palabra = vale, palabra[len(raiz) + 1:]
    return decena + next((n for raiz, n in _UNIDADES.items() if palabra.startswith(raiz)), 0)


def _tipo(titulo: str) -> str:
    plano = normalize(titulo)
    si, no = _SIRVE_RE.search(plano), _NO_SIRVE_RE.search(plano)
    if no and (not si or no.start() < si.start()) and "publicidad" not in plano:
        return "no"
    if _REQUISITOS_RE.match(plano):
        return "requisitos"
    return "sirve" if si else ""


def _serie(lista: list) -> tuple:
    """`(puntos, cabeceras)` de la mejor serie 1, 2, 3… Cuentan los títulos conocidos,
    así que los números de una lista de dentro se quedan fuera."""
    puntos, previos = [], []
    for k, (_, n, _, tipo) in enumerate(lista):
        antes, j = max(((puntos[j], j) for j in range(k) if 0 < n - lista[j][1] <= 2),
                       default=(0, None))
        propio = {"": 0, "no": 2}.get(tipo, 3)
        puntos.append(antes + propio if j is not None or n <= 2 else -99)
        previos.append(j)
    mejor = max(puntos)
    # De dos iguales, la última: la primera es el índice.
    k = len(puntos) - 1 - puntos[::-1].index(mejor)
    serie = []
    while k is not None:
        serie.append(lista[k])
        k = previos[k]
    return mejor, serie[::-1]


def apartados(texto: str) -> list:
    """Los apartados de unas bases, en su orden. [] si no los tiene."""
    lineas, series = texto.split("\n"), {}
    for i, linea in enumerate(lineas):
        m = _CABECERA_RE.match(linea)
        n = _numero(m) if m else 0
        if not n:
            continue
        titulo = m["titulo"].strip() or next(
            (s.strip() for s in lineas[i + 1:i + 4] if s.strip()), "")
        # «Objeto de la convocatoria. Es objeto de…»: el título acaba en el punto.
        titulo = re.split(r"[.:](?:\s|$)|\.?[–—]", titulo, maxsplit=1)[0].strip()
        if not titulo:
            continue
        # Cada documento numera de una forma, y las listas de dentro, de otra.
        forma = (m["letra"].strip()[-1].lower() if m["letra"]
                 else "ª" if m["ord"] else re.sub(r"\s", "", m["marca"])[:2])
        tipo = _tipo(titulo) if len(titulo) <= 200 else ""
        series.setdefault(forma, []).append((i, n, titulo, tipo))
    puntos, serie = max((_serie(s) for s in series.values()), default=(0, []),
                        key=lambda x: x[0])
    if puntos < 6:  # dos títulos conocidos, como poco
        sueltas = [(i, int(m["num"]), m["titulo"], _tipo(m["titulo"]))
                   for i, m in enumerate(map(_SIN_PUNTO_RE.match, lineas)) if m]
        puntos, serie = _serie(sueltas) if sueltas else (0, [])
    if puntos < 6:
        return []
    out = []
    for (i, _, titulo, tipo), sig in zip(serie, serie[1:] + [None]):
        fin = sig[0] if sig else len(lineas)
        fin = next((j for j in range(i + 1, fin) if _ANEXO_RE.fullmatch(lineas[j])), fin)
        out.append(Apartado(tipo, titulo, "\n".join(lineas[i:fin]).strip()))
    return out


def son_bases(partes: list) -> bool:
    """¿Son las bases, o un anuncio que las resume? El de Getafe salió en el BOCM con
    dos apartados y sin decir qué piden."""
    return (any(a.tipo == "requisitos" for a in partes)
            and sum(a.tipo == "sirve" for a in partes) >= 2)


def objeto(partes: list) -> str:
    """El apartado que dice qué plaza es: el primero que lo nombre o, si no, el primero."""
    return next((a.texto for a in partes if re.search(
        r"\bobjeto\b|\bplazas?\b|\bpuestos?\b", normalize(a.titulo))), partes[0].texto)


_LIBRE_RE = re.compile(
    r"\b(?:turno|acceso|sistema|ingreso|oposicion)(?: \w+){0,4} libre\b(?! designacion)")


def hay_turno_libre(partes: list) -> bool:
    """¿Se puede presentar cualquiera? Al hablar de las listas, «turno libre» puede ser
    solo lo contrario del cupo de discapacidad (catedráticos de Madrid, 18/6/2026)."""
    return any(_LIBRE_RE.search(_plano(a.texto)) for a in partes if a.tipo == "requisitos" or (
        a.tipo == "sirve" and not re.search(r"admi(?:tid|sion)", normalize(a.titulo))))


_PRIMERO = [re.compile(r) for r in (
    r"requisit|condiciones", r"solicitud|instancia|tasa|derechos",
    r"ejercicio|prueba|proceso|seleccion|oposicion", r"publicidad|publicacion|anuncio|informacion",
)]


def para_leer(partes: list) -> str:
    """Los apartados que interesan, en su orden. Si no caben todos, los que más deciden."""
    utiles = [a for a in partes if a.tipo in ("requisitos", "sirve")]

    def orden(a):
        plano = normalize(a.titulo)
        return next((k for k, r in enumerate(_PRIMERO) if r.search(plano)), len(_PRIMERO))

    caben, queda = {}, TOPE_LETRAS
    for a in sorted(utiles, key=orden):
        caben[id(a)] = a.texto[:queda]
        queda -= len(caben[id(a)])
    return "\n\n".join(t for t in (caben[id(a)] for a in utiles) if t)


# ---------------------------------------------------------------------------
# Comprobar las frases
# ---------------------------------------------------------------------------

# Una letra por otra: las posiciones no se mueven.
_IGUALES = str.maketrans("“”«»„’‘´`–—‑", "\"\"\"\"\"''''---")


def _en_una_linea(texto: str) -> str:
    return " ".join(texto.split())


def _plano(texto: str) -> str:
    return re.sub(r"\bun (?=ano\b|mes\b)", "uno ", f" {_en_una_linea(normalize(texto))} ")


def _llano(texto: str) -> str:
    return texto.translate(_IGUALES).lower()


# Donde acaba una frase: un punto y otra detrás, o lo siguiente de la lista («b)», «3.»,
# «4ª»). «Según el art. 5 de la Ley» sigue.
_PUNTO = r"(?:[a-zñ]\)|\d{1,2}(?:\.\d{1,2})*[ªº.)]+(?=\s)|[•·▪●])"
# Entre medias puede haber caído el número de la página del PDF.
_FIN_RE = re.compile(rf"\.(?=\s*$|\s+(?:[\"«(]?[A-ZÁÉÍÓÚÑ–—-]|(?:\d{{1,3}}\s+)?{_PUNTO}))"
                     rf"|;(?!\s+[ou]\b(?!\)))|(?=\s{_PUNTO})")

_LIBRA = r"\b(?:excepci|except[uú]|exen[tc]|exim|dispensad)"
_ABRE_RE = re.compile(_LIBRA + r"[^.:;]{0,150}:$", re.I)
_MARCA_RE = re.compile(r"(?:([ivx]+|[a-zñ]|\d{1,2})(\s?[ªº]?[.)]|[ªº])|([•·▪●–—-]))\s")
_SE_EXIGE_RE = re.compile(r"\b(?:debera|deben?\b|exig|requier|obligatori|necesari|imprescindible)")


def _libra_de_otro(texto: str, donde: int) -> bool:
    """¿Está en una lista de excepciones? «…el máster de profesorado, con las excepciones
    siguientes: i. … vi. Para China, quienes tengan el de español»: ese no se exige."""
    una, fin, lista = _en_una_linea(texto), -1, None
    for linea in filter(None, map(_en_una_linea, texto.split("\n"))):
        empieza, fin = fin + 1, fin + 1 + len(linea)
        if empieza > donde:
            break
        m = _MARCA_RE.match(linea)
        if m and lista == "":  # la primera dice cómo son las demás: «i.», «a)», «1º»
            n = m[1] or m[3]
            lista = ("[ivx]+" if n == "i" else "[a-zñ]" if n.isalpha() else r"\d+" if n.isdigit()
                     else re.escape(n)) + re.escape(m[2] or "") + r"\s"
        elif m and lista and not re.match(lista, linea):
            lista = None  # ya es otra vez la lista de fuera
        if _ABRE_RE.search(una, max(0, fin - 200), fin):
            lista = ""
    return bool(lista)


def cita(frase: object, texto: str, entera: bool = False, habla_de: str = "",
         tope: int = 700) -> Optional[str]:
    """La frase tal como está en el texto, o None si no está. `entera`: hasta su final,
    aunque la IA la haya cortado justo antes de «o, en su defecto, …»; y None si lo que
    hace es librar de un requisito. `habla_de`: lo que tiene que nombrar, aunque sea en la
    parte que la IA no ha copiado. `tope`: las letras que puede tener, como mucho."""
    if not isinstance(frase, str):
        return None
    buscada = _llano(_en_una_linea(frase)).strip(" \"'-.…")
    if not 12 <= len(buscada) <= tope:
        return None
    # Se devuelve la del texto, no la de la IA: con sus comillas y su punto final.
    una = _en_una_linea(texto)
    donde = _llano(una).find(buscada)
    if donde < 0:
        return None
    fin = donde + len(buscada)
    acaba = _FIN_RE.search(una, fin)
    acaba = acaba.start() if acaba and acaba.start() - fin <= 300 else fin
    desde = max(0, donde - 600)
    empieza = max((m.end() for m in _FIN_RE.finditer(una, desde, donde)), default=desde)
    oracion = normalize(una[empieza:acaba])
    if not re.search(habla_de, oracion):
        return None
    if entera:
        if not _SE_EXIGE_RE.search(oracion) and _libra_de_otro(texto, donde):
            return None
        fin = acaba
    if una[fin:fin + 1] == "»" and una.count("«", donde, fin) > una.count("»", donde, fin):
        fin += 1
    return una[donde:fin + (una[fin:fin + 1] == ".")]


_LETRA = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce "
          "quince dieciseis diecisiete dieciocho diecinueve veinte").split()
_DECENAS = "treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()


def _en_letra(n: int) -> str:
    if n <= 20:
        return _LETRA[n]
    if n < 30:
        return "veinti" + _LETRA[n - 20]
    if n < 100:
        return _DECENAS[n // 10 - 3] + (f" y {_LETRA[n % 10]}" if n % 10 else "")
    if n < 200:
        return "ciento " + _en_letra(n - 100) if n > 100 else "cien"
    return str(n)


# Lo mismo con otras palabras: en las bases, «permiso de conducir», «de forma telemática»
# y «respuestas alternativas».
_OTRA_FORMA = {"carne": "permiso de conduc", "inter": r"telematic|electronic|https?\b|\bwww\b",
               "telem": "electronic", "elect": "telematic", "opcio": "alternativ",
               "menos": r"\bmenor"}
_SIGLAS = {"BOE": "boletin oficial del estado", "BOCM": "boletin oficial de la comunidad de madrid"}
_ENLAZAN = set("sobre segun hasta mediante durante traves forma medios".split())
_DIRECCION_RE = re.compile(r"(?:[\w-]+\.)+[a-z]{2,}\b[^\s,;()«»\"]*", re.I)


def cuadra(dato: str, citas: list) -> bool:
    """¿Dice el dato lo mismo que sus frases? Cada número tiene que estar en ellas, con
    cifras o con letras; cada dirección, clase, nivel o sigla («B», «C1», «BOE»), igual;
    y cada palabra larga, aunque cambie el final."""
    texto, palabras = " ".join(citas), _plano(dato).split()
    plano = _plano(texto)
    numeros = re.findall(r"(?<![A-Za-z\d.,])\d+(?:[.,]\d+)*", dato)
    for n in numeros + [str(_LETRA.index(p)) for p in palabras if p in _LETRA]:
        escrito = re.search(rf"(?<![\d.,]){re.escape(n)}(?!\d|[.,]\d)", texto)
        if not escrito and not (n.isdigit() and f" {_en_letra(int(n))} " in plano):
            return False
    if not all(d.rstrip("./").lower() in texto.lower() for d in _DIRECCION_RE.findall(dato)):
        return False
    for c in re.findall(r"\b[A-Z][A-Z\d]*\b(?!/)", dato):
        if not re.search(rf"(?<![a-zA-Z]){c}(?![a-z])", texto) and not (
                c in _SIGLAS and _SIGLAS[c] in plano):
            return False
    return all(p[:5] in plano or (p[:5] in _OTRA_FORMA and re.search(_OTRA_FORMA[p[:5]], plano))
               for p in palabras if len(p) >= 5 and p.isalpha() and p not in _ENLAZAN
               and p not in _LETRA)


# Una «o» que no da otra opción: «B1 o superior», «o equivalente», «dos o más», «o en
# condiciones de obtenerlo», «funcionario o funcionaria», «y/o».
_NO_ES_OPCION_RE = re.compile(
    r"\by o\b|\b[ou] (?:superior|mas|vari[oa]s|(?:su |titulo |certificado )?equivalente|homologad\w*"
    r"|(?:estar |reunir |cumplir )?(?:en |las )?condiciones)\b|\b(\w{4})\w* [ou] (?:\w{2,3} )?\1")
# A partir de aquí ya no se dice qué piden, sino cómo se demuestra o para qué.
_COMO_RE = re.compile(
    r"\b(?:bien|mediante|conforme|segun|siempre|salvo|excepto|cuando|expedid\w*|a traves|de acuerdo"
    r"|de conformidad|al cierre|a la fecha|antes de|para (?:el|la|los|las))\b.*")


def _opciones(plano: str) -> int:
    return len(re.findall(r"(?<= )[ou] ", _NO_ES_OPCION_RE.sub(" ", plano)))


_YA_LO_ES_RE = re.compile(
    r"\bcomo ((?:personal )?funcionari[oa]s?(?: [ou] funcionari[oa]s?)? de carrera)\b", re.I)


def ya_lo_es(frase: str) -> Optional[str]:
    """«Ocho años como funcionario de carrera» → «funcionario de carrera»: es solo para quien
    ya lo es, aunque la IA lo cuente como experiencia. No, si vale otra cosa o si pone que
    no se sea."""
    m = _YA_LO_ES_RE.search(frase)
    if not m or re.search(r"\bn[oi]\b", frase, re.I) or deja_fuera(m[1], [frase]):
        return None
    return m[1].lower()


def deja_fuera(dato: str, citas: list) -> bool:
    """¿Da alguna frase otra opción que el dato calla? «Del Cuerpo de Profesores» no vale
    si pone «de Catedráticos o de Profesores»: echaría a quien sí puede. Tampoco si habla
    de quién queda exento. Ante la duda, sí: entonces no se dice en corto y se enseña la
    frase."""
    if re.search(_LIBRA, normalize(" ".join(citas))):
        return True
    suyas = {p[:5] for p in _plano(dato).split() if len(p) > 3 or re.fullmatch(r"[a-d]\d?", p)}
    for c in citas:
        palabras = _plano(re.sub(r"(?:^|\s)[a-zñ]\)\s", " ", c)).split()
        n = max((i for i, p in enumerate(palabras) if p[:5] in suyas), default=-1) + 1
        cola = _COMO_RE.sub("", " ".join(palabras[n:]))
        # «…en enseñanza reglada o en otras equivalentes»: opciones de dentro del dato.
        if palabras[n:] and palabras[n] in ("en", "de", "del", "con", "por", "para"):
            cola = re.sub(rf"\b[ou] {palabras[n]}\b", palabras[n], cola)
        if _opciones(f" {' '.join(palabras[:n])} {cola} ") > _opciones(_plano(dato)):
            return True
    return False
