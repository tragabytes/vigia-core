"""
Perfil profesional de un bot vigia.

Un `Profile` encapsula TODO lo específico de un perfil: keywords de
matching, prompts del LLM, watchlist de organismos, fuentes propias y
branding. El núcleo (`vigia`) es agnóstico y lee el perfil activo en
tiempo de llamada mediante `get_active_profile()`.

Modelo de uso: **un proceso = un bot = un perfil**, fijado al arranque con
`set_active_profile(...)` antes de importar el resto del pipeline. Si nadie
lo fija, se usa el perfil por defecto (Enfermería del Trabajo) de
`vigia._default_profile`, de modo que el bot histórico sigue funcionando
exactamente igual sin cambios.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple


class Motivo(NamedTuple):
    """Por qué llega algo, cuando no basta con enseñar sus palabras (spec 006)."""
    frase: str          # detrás de «Porque»; con `desde`, detrás de «dice «…»:»
    patron: str = ""    # sobre el título y la dirección, ya normalizados
    fuente: str = ""
    desde: str = ""     # AAAA-MM-DD en que se empezó a buscar: solo para lo de antes
    prueba: str = ""    # patrón de lo que hay que enseñar además, dentro del anuncio


class Descarte(NamedTuple):
    """Lo que siempre es que no, sin preguntar a la IA (spec 011)."""
    motivo: str         # lo que queda guardado como razón
    titulo: str         # patrón sobre el título, ya normalizado
    departamento: str   # y este otro sobre quién lo publica, según el sumario del BOE
    tipo: str = "otro"  # su `process_type`


class Cita(NamedTuple):
    """Algo que sale cada año y ninguna fuente trae (spec 009)."""
    clave: str          # no cambiarla: con ella se apunta que ya se avisó
    dia: str            # MM-DD en que avisar (el 29/2 no vale)
    titulo: str
    ultima_vez: str     # «En 2026 abrió el … y cerró el ….»
    url: str


class Sueldo(NamedTuple):
    """Lo que cobra un puesto según una tabla oficial (spec 006, historia 5). Cada año se
    cambian `euros`, `anio`, `fila` y `url` (`MANTENIMIENTO.md` §9). Los patrones, sin tildes
    ni mayúsculas."""
    clave: str          # no cambiarla: es lo que se guarda con cada convocatoria
    organismo: str      # quién convoca
    texto: str          # lo que además tiene que decir el anuncio, y de qué puesto habla
    puesto: str
    regimen: str        # «laboral», «estatutario»…
    callado: bool       # allí todo el personal lo es, aunque el anuncio no lo diga
    euros: str
    anio: int
    fila: str           # la de la tabla: se enseña al lado del dato
    url: str
    calculado: bool = False   # sumando las pagas, porque la tabla da el mes


@dataclass(frozen=True)
class Profile:
    # --- Identidad / branding ---
    slug: str
    display_name: str
    dashboard_url: str
    test_message: str

    # --- Matching (extractor) ---
    strong_patterns: tuple[str, ...]
    weak_context_patterns: tuple[tuple[str, str], ...]
    false_positive_patterns: tuple[str, ...]
    fast_keywords: tuple[str, ...]
    category_hints: dict

    # --- Watchlist (dashboard) ---
    watchlist_orgs: tuple[dict, ...]
    watchlist_recency_days: int

    # --- Enricher / diff (LLM) ---
    enricher_system_prompt: str
    enricher_snippet_keywords_high: tuple[str, ...]
    enricher_snippet_keywords_low: tuple[str, ...]
    enricher_allowed_fetch_hosts: frozenset
    diff_system_prompt: str

    # --- Fuentes ---
    sources_enabled: tuple[str, ...]
    extra_sources: dict = field(default_factory=dict)
    source_params: dict = field(default_factory=dict)

    # --- Enricher: enums de process_type válidos (sanitización del LLM) ---
    # Cada bot puede ampliarlos (p.ej. docencia añade lectorado/auxiliar/privada/
    # ele); el default genérico cubre el perfil enfermería sin cambios.
    valid_process_types: tuple[str, ...] = (
        "oposicion", "bolsa", "concurso_traslados", "interinaje", "temporal", "otro",
    )

    # --- Enricher: process_type que el perfil no quiere recibir ---
    # Un item que el enricher clasifica con uno de estos tipos se guarda como
    # no relevante (no llega a Telegram ni da recordatorios; en el dashboard
    # sale como descartado, con el motivo). Vacío = no se excluye nada.
    # Enfermería excluye "temporal" (spec 003).
    excluded_process_types: tuple[str, ...] = ()

    # --- Mensaje de Telegram más claro (spec 004, a prueba) ---
    # False = el formato de siempre. True = `vigia/mensaje_claro.py`, que usa
    # los otros dos: cómo llamar a cada fuente, y qué avisos son del mismo
    # proceso para juntarlos ((nombre, patrón sobre título + enlace, ya
    # normalizados)).
    mensaje_claro: bool = False
    nombres_fuente: dict = field(default_factory=dict)
    mismo_proceso: tuple[tuple[str, str], ...] = ()

    # --- Panel (spec 005) ---
    # Lo que cambia de un bot a otro en el panel; el resto es el mismo código
    # (`vigia/panel/`). Claves, todas opcionales:
    #   nombre, errata, queda: el nombre, cómo se teclea mal y hasta dónde borra;
    #   tipos {process_type: etiqueta}, tipo_defecto: filtro de la lista;
    #   pregunta, opciones ((clave, texto), …): «¿Cuál me encaja?»;
    #   guia_encaje: cómo decide la IA esas claves; modelo: con cuál;
    #   portales: fuentes que repiten la misma oferta; juntar_pagina: fuentes
    #   donde toda una página es un proceso; sin_cierre: patrones (título y
    #   dirección ya normalizados) de lo que no tiene fecha de cierre.
    panel: dict = field(default_factory=dict)

    # --- Lo que piden las bases y no hace falta decir (spec 006) ---
    # Patrones sobre «tipo: dato», con el dato normalizado («titulo: especialidad en
    # enfermeria del trabajo»). Lo que casa no va en la primera línea del aviso; en la
    # ficha del panel sí. Vacío = se dice todo lo que piden.
    se_da_por_hecho: tuple[str, ...] = ()

    # --- Qué tipo de plaza es y cuánto se cobra (spec 006, historia 5) ---
    # Las filas de la tabla oficial. None = no se dice nada de esto; () = se dice, sin tabla.
    sueldos: Optional[tuple[Sueldo, ...]] = None

    # --- «¿Por qué me llega?» (spec 006) ---
    # Casi siempre basta con «dice «…»»: aquí, solo las excepciones.
    motivos: tuple[Motivo, ...] = ()

    # --- Matching: criterio amplio (spec 004, a prueba) ---
    # False = como siempre. True = (1) un falso positivo que solo sale en el
    # CUERPO no tumba un anuncio con una coincidencia fuerte: las convocatorias
    # grandes nombran todas las especialidades; (2) la coincidencia débil se
    # busca en todas las apariciones, no solo en la primera. Avisa de más cosas.
    matching_amplio: bool = False

    # --- DetailWatcher: seguir el proceso después del cierre (spec 004) ---
    # Días tras el fin de plazo en los que se sigue mirando la página de una
    # convocatoria relevante: ahí salen las listas de admitidos, las fechas de
    # examen y las notas. 0 = como siempre, se deja de mirar al cerrar el plazo.
    seguir_tras_plazo_dias: int = 0

    # --- Volver a preguntar a la IA por algo que descartó mal ---
    # (enlace, YYYY-MM-DD en que se corrigió el prompt). El siguiente daily la
    # juzga otra vez y, si ahora es que sí, avisa. Una sola vez por fecha: lo
    # juzgado desde ese día no se toca. Hasta 30 días después de verla.
    volver_a_preguntar: tuple[tuple[str, str], ...] = ()

    # --- Recordatorios de cierre de plazo ---
    # Días antes del cierre en los que se re-avisa de una convocatoria abierta
    # (un único aviso por umbral). Vacío = desactiva los recordatorios.
    deadline_reminder_days: tuple[int, ...] = (7, 3, 1)
    # Tipos de proceso (`process_type` del enricher) que NO reciben
    # recordatorios: se avisan una vez, al salir. Un item sin clasificar sí
    # los recibe. Vacío = todos los reciben. Docencia excluye las ofertas de
    # trabajo ("privada", "ele"): solo se recuerdan los plazos públicos (D70).
    deadline_reminder_excluded_types: tuple[str, ...] = ()

    # --- Lo que decide una regla y no la IA (spec 011) ---
    # `descartes`: lo que siempre es que no. Vacío = decide la IA.
    # `fecha_en_ficha`: {fuente: patrón con el día, el mes y el año, sobre su texto},
    # para las webs que dan el cierre en un campo suyo: manda sobre lo que diga la IA.
    descartes: tuple[Descarte, ...] = ()
    fecha_en_ficha: dict = field(default_factory=dict)

    # --- Calendario: lo que no se puede vigilar (spec 009) ---
    # Un aviso al año, el día apuntado. Vacío = nada.
    calendario: tuple[Cita, ...] = ()

    # --- Enricher: anclas de snippet para la sección de PLAZO ---
    # Términos genéricos de convocatoria pública española alrededor de los
    # cuales el enricher inyecta una ventana de texto, para que la fecha/plazo
    # de cierre llegue al prompt aunque viva lejos de las keywords de la
    # especialidad. Default genérico (sirve a cualquier perfil); un bot puede
    # sobrescribirlo si lo necesita.
    enricher_snippet_keywords_deadline: tuple[str, ...] = (
        "plazo de presentación", "plazo de presentacion",
        "plazo de inscripción", "plazo de inscripcion",
        "presentación de solicitudes", "presentacion de solicitudes",
        "presentación de instancias", "presentacion de instancias",
        "fecha límite", "fecha limite",
        "hasta el día", "hasta el dia",
        "días hábiles", "dias habiles",
        "días naturales", "dias naturales",
        "a partir del día siguiente", "a partir del dia siguiente",
        "siguiente al de la publicación", "siguiente al de la publicacion",
    )

    # --- Enricher: modelo (spec 002) ---
    # `enricher_model_testigo`: si se pone, cada item pasa también por ese
    # modelo y se avisa si CUALQUIERA de los dos lo ve relevante; las
    # discrepancias quedan en el log. Sirve para probar un modelo nuevo sin
    # perder avisos. Vacío = sin testigo.
    enricher_model: str = "claude-sonnet-4-6"
    enricher_model_testigo: str = ""


# ---------------------------------------------------------------------------
# Registro del perfil activo (un perfil por proceso)
# ---------------------------------------------------------------------------
_active_profile = None


def set_active_profile(profile):
    """Fija el perfil activo del proceso.

    Llamar al arranque del bot, ANTES de importar el pipeline: el extractor
    y las fuentes leen los símbolos del perfil (vía la fachada de
    `vigia.config`) en import-time.
    """
    global _active_profile
    _active_profile = profile


def get_active_profile():
    """Devuelve el perfil activo. Si no se ha fijado ninguno, carga de forma
    perezosa el perfil por defecto (Enfermería del Trabajo)."""
    global _active_profile
    if _active_profile is None:
        from vigia._default_profile import DEFAULT
        _active_profile = DEFAULT
    return _active_profile
