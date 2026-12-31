"""
Perfil por defecto: Enfermería del Trabajo.

Contiene los valores históricos del bot original (keywords de matching,
watchlist de organismos, prompts del LLM, branding). Es el `Profile` que el
core usa cuando nadie fija otro con `set_active_profile()`, de modo que el
bot de enfermería sigue funcionando exactamente igual.

NOTA: estos valores vivían antes repartidos en `config.py`, `enricher.py` y
`diff_summarizer.py`. Se centralizan aquí como la fuente de verdad única del
perfil enfermería. `config.py` los reexpone mediante una fachada (`__getattr__`)
para no romper los imports existentes.
"""
from __future__ import annotations

from vigia.profile import Motivo, Profile, Sueldo
from vigia.sources.canal_isabel_ii_calendario import CanalIsabelIICalendarioSource
from vigia.sources.cm_ficha_enfermeria import ComunidadMadridFichaEnfermeriaSource
from vigia.sources.codem import CODEMListadoSource
from vigia.sources.epreselec import EpreselecEmpresa
from vigia.sources.isciii import ISCIIISource
from vigia.sources.rtve import RTVESource

# ---------------------------------------------------------------------------
# Términos de búsqueda (sección 3 del plan)
# ---------------------------------------------------------------------------

# Enfermería de hospital, residencia u otra especialidad: no abre por sí sola el
# match de «enfermería sin especialidad» (tras normalize()).
_NO_ASISTENCIAL = (
    r"(?!.{0,80}\b(?:hospital|quirofano|urgencias|uci|residencia|atencion primaria|"
    r"centro de salud|pediatri|salud mental|geriatri|obstetric|matron|familiar y comunitaria))"
)

# Match fuerte: cualquiera de estos patrones en el texto normalizado → alerta
_STRONG_PATTERNS = [
    r"enfermeri[ao]\s+del\s+trabajo",             # "Enfermería del Trabajo"
    r"enfermeri[ao]\s+de\s+trabajo",              # "Enfermería de Trabajo" (BOE sin artículo)
    r"enfermera\s+del\s+trabajo",
    r"enfermero\s+del\s+trabajo",
    r"enfermera\s+de\s+trabajo",
    r"enfermero\s+de\s+trabajo",
    r"especialista\s+en\s+enfermeria\s+del\s+trabajo",
    r"especialista\s+en\s+enfermeria\s+de\s+trabajo",
    r"enfermeria\s+especialista\b.{0,60}trabajo",  # hasta ~5 palabras entre medio
    r"diplomado\s+en\s+enfermeria\s+especialista.{0,80}trabajo",
    r"enfermera\s+de\s+salud\s+laboral",
    r"enfermero\s+de\s+salud\s+laboral",
    r"enfermeria\s+de\s+salud\s+laboral",
    r"enfermer[ao]\s+especialista.{0,30}trabajo",  # "Enfermero/a Especialista ... Trabajo"
    # Variante "Enfermero/a del Trabajo" — tras normalize(), la "/" se convierte
    # en espacio así que el texto queda "enfermero a del trabajo". Soportamos
    # la "a"/"o" intercalada como opcional.
    r"enfermer[ao]\s+(?:[ao]\s+)?del\s+trabajo",
    r"enfermer[ao]\s+(?:[ao]\s+)?de\s+trabajo",
    # Plurales: «Enfermeros/as del Trabajo», «Enfermeras/os de empresa»; y con el
    # «/a» delante de «especialista»: «Enfermero/a especialista del trabajo».
    r"enfermer[ao]s\s+(?:[ao]s\s+)?del?\s+(?:trabajo|empresa)",
    r"enfermer[ao]s?\s+(?:[ao]s?\s+)?especialistas?\s+(?:en\s+\w+\s+)?del?\s+trabajo",
    # "Enfermería de Empresa" — denominación histórica previa al MIR, sigue en
    # uso en RTVE y otras empresas públicas estatales. A efectos formativos es
    # sinónimo de Enfermería del Trabajo en el catálogo del Ministerio.
    r"enfermeri[ao]\s+de\s+empresa",
    r"enfermer[ao]\s+(?:[ao]\s+)?de\s+empresa",
    r"diplomado\s+en\s+enfermeria\s+de\s+empresa",
    # ATS/DUE — denominación pre-Bolonia que sigue apareciendo en
    # convocatorias antiguas y en algunas administraciones (Tribunal de
    # Cuentas, Defensa, etc.). Ej. real: BOE-A-2022-23854 (Tribunal de
    # Cuentas, 30/12/2022): "ATS/DUE de Prevención y Salud laboral".
    # Tras normalize() la "/" se convierte en espacio: "ats due de
    # prevencion y salud laboral".
    r"ats\s*[-/]?\s*due\s+de\s+prevenci[óo]n",
    r"ats\s*[-/]?\s*due\s+de\s+salud\s+laboral",
    r"ats\s+due\s+de\s+prevencion",
    r"ats\s+due\s+de\s+salud\s+laboral",
    # EGOA Sanidad y Consumo — escala AGE del Ministerio de Sanidad cuyo
    # turno libre incluye un Área de Enfermería (28+5 plazas en EGOA 2025,
    # convocatoria BOE-A-2025-26156). El perfil es salud pública / vigilancia
    # epidemiológica / vacunas, NO Enfermería del Trabajo, pero un Enfermero
    # del Trabajo puede optar (basta título de Diplomatura/Grado en
    # Enfermería). Lo capturamos vía nombre exacto de la escala porque es
    # un identificador único usado por el ministerio en TODOS los actos del
    # proceso (convocatoria, admitidos, plantillas, nombramientos).
    r"escala\s+de\s+gestion\s+de\s+organismos\s+autonomos.{0,40}sanidad\s+y\s+consumo",
    # Enfermería sin especialidad (Laureano, 22/12/2026: «muchísimo sí»). Caso
    # real: 2 plazas en el Gabinete Médico del Congreso (BOE-A-2026-12330). Aquí
    # pasa cualquier plaza de enfermería; el prompt deja las de Madrid que no
    # son de hospital, centro de salud ni residencia.
    r"\b(?:plazas?|puestos?|bolsas?)\s+(?:de\s+(?:empleo|trabajo)\s+)?(?:de\s+|para\s+)?"
    r"(?:ats\s+)?(?:enfermer[oa]s?|due|(?:diplomad|graduad)[oa]s?\b.{0,25}\benfermeria|"
    r"grado\s+en\s+enfermeria)\b" + _NO_ASISTENCIAL,
    r"^\s*(?:enfermer[oa]s?\b|(?:diplomad|graduad)[oa]s?\b.{0,25}\benfermeria\b)"
    + _NO_ASISTENCIAL,
]

# Match débil: solo si ADEMÁS aparece "enfermer" en el mismo fragmento (100 chars)
_WEAK_CONTEXT_PATTERNS = [
    (r"salud laboral", r"enfermer"),
    (r"servicio de prevencion", r"enfermer"),
    (r"prevencion de riesgos laborales", r"enfermer"),
    # Denominación habitual en mutuas y servicios de prevención (caso real:
    # Applus, "Enfermero/a Especialista en Vigilancia de la Salud", 2026-09).
    (r"vigilancia de la salud", r"enfermer"),
    (r"(?:gabinete|servicio)\s+medico", r"enfermer[oa]"),
    # ATS/DUE histórico: si aparece junto a contexto de PRL/salud laboral,
    # es match. El patrón "ats due" ya implica enfermería (DUE = Diplomado
    # Universitario en Enfermería), por eso aquí el confirmador es el
    # contexto laboral en vez de "enfermer".
    (r"ats\s+due", r"prevencion|salud laboral|riesgos laborales"),
]

# Filtro rápido aplicado por las fuentes sobre el título (o el texto
# agregado del listado) antes de materializar un RawItem. Es un primer
# corte grueso para evitar que items obviamente irrelevantes lleguen al
# extractor — las reglas reales de matching (STRONG/WEAK) viven en
# `_STRONG_PATTERNS` / `_WEAK_CONTEXT_PATTERNS` y se aplican después.
_FAST_KEYWORDS = ["enfermer", "salud laboral", "prevencion de riesgos"]

# Falsos positivos a descartar (antes de alertar)
_FALSE_POSITIVE_PATTERNS = [
    r"\btecnico.{0,10}cuidados auxiliares de enfermeria",
    r"\bauxiliar de enfermeria",
    r"enfermeria de salud mental",
    r"enfermeria pediatrica",
    r"enfermeria familiar y comunitaria",
    r"\bmatrona\b",
]

# ---------------------------------------------------------------------------
# Clasificación de categorías
# ---------------------------------------------------------------------------
# Palabras clave para clasificar automáticamente.
# OJO: el matching es por substring sobre el texto NORMALIZADO (sin acentos
# ni caracteres especiales) — los hints también deben ir normalizados aquí.
# El orden importa: la primera categoría que matchea gana.
_CATEGORY_HINTS = {
    "bolsa": [
        "bolsa de empleo",
        "bolsa de trabajo",
        "bolsa unica",          # cubre "Bolsa única de empleo temporal..."
        "contratacion temporal",
        "banco de datos",       # RTVE: "Banco de Datos de ... contratos temporales"
        "duracion determinada", # "contratos de duración determinada" (bolsa, no oposición)
    ],
    "traslado": ["concurso de traslados", "concurso de meritos", "concurso-traslado"],
    "oposicion": [
        "convocatoria",
        "proceso selectivo",
        "pruebas selectivas",
        "concurso-oposicion",
        "oposicion",
        "estabilizacion",   # "proceso de estabilización" en SERMAS
        "acceso libre",     # "proceso de acceso libre para Diplomado..."
    ],
    "oep": ["oferta de empleo publico", "oep "],
    "nombramiento": ["nombramiento", "resolucion", "adjudicacion"],
}

# ---------------------------------------------------------------------------
# Watchlist de organismos vigilados (sección 06 del dashboard)
# ---------------------------------------------------------------------------
# Cada `patterns` es una lista de substrings YA NORMALIZADOS (sin acentos,
# minúsculas, alfanumérico) que se busca dentro de `normalize(titulo+summary)`
# para contar hits del organismo.
_WATCHLIST_ORGS = [
    {"id": "T-01", "name": "SERMAS",
     "desc": "Servicio Madrileño de Salud (incluye 11 hospitales públicos)",
     "patterns": ["sermas", "servicio madrileno de salud"]},
    {"id": "T-02", "name": "H. La Paz",
     "desc": "Hospital Universitario La Paz — Servicio de Prevención",
     "patterns": ["hospital universitario la paz", "hospital la paz", " la paz "]},
    {"id": "T-03", "name": "H. 12 de Octubre",
     "desc": "Hospital Universitario 12 de Octubre — Salud Laboral",
     "patterns": ["12 de octubre", "doce de octubre"]},
    {"id": "T-04", "name": "H. Gregorio Marañón",
     "desc": "Hospital Universitario Gregorio Marañón — Prevención",
     "patterns": ["gregorio maranon"]},
    {"id": "T-05", "name": "H. Ramón y Cajal",
     "desc": "Hospital Universitario Ramón y Cajal — Salud Laboral",
     "patterns": ["ramon y cajal"]},
    {"id": "T-06", "name": "SUMMA 112",
     "desc": "Servicio de Urgencia Médica de Madrid",
     "patterns": ["summa 112", "summa112", "urgencia medica de madrid"]},
    {"id": "T-07", "name": "FNMT-RCM",
     "desc": "Fábrica Nacional de Moneda y Timbre — Servicio Médico",
     "patterns": ["fnmt", "fabrica nacional de moneda", "casa de la moneda"]},
    {"id": "T-08", "name": "EMT Madrid",
     "desc": "Empresa Municipal de Transportes — Salud Laboral",
     "patterns": [" emt ", "empresa municipal de transportes"]},
    {"id": "T-09", "name": "Metro de Madrid",
     "desc": "Metro de Madrid S.A. — Servicio de Prevención propio",
     "patterns": ["metro de madrid", "metro madrid"]},
    {"id": "T-10", "name": "Canal de Isabel II",
     "desc": "Canal de Isabel II — SP Mancomunado",
     "patterns": ["canal de isabel ii", "canal isabel ii"]},
    {"id": "T-11", "name": "Ayto. Madrid",
     "desc": "Ayuntamiento de Madrid — IMD, Bomberos, Policía Municipal",
     "patterns": ["ayuntamiento de madrid", "ayto de madrid",
                  "imd madrid", "bomberos madrid", "policia municipal madrid"]},
    {"id": "T-12", "name": "Las Rozas",
     "desc": "Ayto. de Las Rozas — Corredor A-6",
     "patterns": ["las rozas"]},
    {"id": "T-13", "name": "Majadahonda",
     "desc": "Ayto. de Majadahonda — Corredor A-6",
     "patterns": ["majadahonda"]},
    {"id": "T-14", "name": "Pozuelo de Alarcón",
     "desc": "Ayto. de Pozuelo de Alarcón — Corredor A-6",
     "patterns": ["pozuelo"]},
    {"id": "T-15", "name": "Boadilla del Monte",
     "desc": "Ayto. de Boadilla del Monte — Corredor A-6",
     "patterns": ["boadilla"]},
    {"id": "T-16", "name": "Villaviciosa de Odón",
     "desc": "Ayto. de Villaviciosa de Odón — Corredor A-6",
     "patterns": ["villaviciosa de odon"]},
    {"id": "T-17", "name": "Alcorcón",
     "desc": "Ayto. de Alcorcón — Corredor A-5",
     "patterns": ["alcorcon"]},
    {"id": "T-18", "name": "Móstoles",
     "desc": "Ayto. de Móstoles — Corredor A-5",
     "patterns": ["mostoles"]},
    {"id": "T-19", "name": "Fuenlabrada",
     "desc": "Ayto. de Fuenlabrada — Corredor A-5",
     "patterns": ["fuenlabrada"]},
    {"id": "T-20", "name": "Cuerpo Militar Sanidad",
     "desc": "Ministerio de Defensa — Esp. Enfermería del Trabajo",
     "patterns": ["cuerpo militar de sanidad", "cuerpo militar sanidad",
                  "ministerio de defensa"]},
    {"id": "T-21", "name": "INSS",
     "desc": "Instituto Nacional de la Seguridad Social",
     "patterns": [" inss ", "instituto nacional de la seguridad social"]},
    {"id": "T-22", "name": "AGE — Política Territorial",
     "desc": "Delegaciones del Gobierno — concurso de traslados",
     "patterns": ["politica territorial", "delegaciones del gobierno",
                  "delegacion del gobierno"]},
    {"id": "T-23", "name": "CIEMAT",
     "desc": "Centro de Investigaciones Energéticas, Medioambientales y Tecnológicas",
     "patterns": ["ciemat"]},
    {"id": "T-24", "name": "Policía Nacional",
     "desc": "Cuerpo Nacional de Policía — Servicio de Prevención y Sanitario",
     "patterns": ["policia nacional", "cuerpo nacional de policia",
                  "direccion general de la policia"]},
    {"id": "T-25", "name": "Guardia Civil",
     "desc": "Cuerpo de la Guardia Civil — Servicio de Sanidad",
     "patterns": ["guardia civil"]},
    {"id": "T-26", "name": "Instituciones Penitenciarias",
     "desc": "Secretaría General de Instituciones Penitenciarias",
     "patterns": ["instituciones penitenciarias"]},
    {"id": "T-27", "name": "UCM",
     "desc": "Universidad Complutense de Madrid — PTGAS / Servicio de Prevención",
     "patterns": ["universidad complutense", "complutense de madrid", "ucm"]},
    {"id": "T-28", "name": "UAH",
     "desc": "Universidad de Alcalá — PTGAS / Servicio de Prevención",
     "patterns": ["universidad de alcala", "alcala de henares", " uah "]},
    {"id": "T-29", "name": "UAM",
     "desc": "Universidad Autónoma de Madrid — PTGAS / Servicio de Prevención y Salud",
     "patterns": ["universidad autonoma de madrid", "autonoma de madrid", " uam "]},
    {"id": "T-30", "name": "RENFE",
     "desc": "Renfe Operadora — Servicio de Prevención (parser propio SAP SuccessFactors)",
     "patterns": ["renfe", "renfe operadora"]},
    {"id": "T-31", "name": "ADIF",
     "desc": "Administrador de Infraestructuras Ferroviarias — cobertura indirecta BOE/BOCM (Akamai bloquea parser directo)",
     "patterns": ["adif", "administrador de infraestructuras ferroviarias"]},
    {"id": "T-32", "name": "AENA",
     "desc": "AENA — parser propio del portal PFSrv (server-rendered) + cobertura BOE/BOCM",
     "patterns": [" aena ", "aeropuertos espanoles"]},
    {"id": "T-33", "name": "Correos",
     "desc": "Sociedad Estatal Correos y Telégrafos — Servicio de Prevención (parser propio SAP SuccessFactors)",
     "patterns": ["correos", "sociedad estatal correos"]},
    {"id": "T-34", "name": "Navantia",
     "desc": "Navantia — Servicio de Prevención (parser propio SAP SuccessFactors)",
     "patterns": ["navantia"]},
    {"id": "T-35", "name": "Paradores",
     "desc": "Paradores de Turismo — cobertura indirecta BOE/BOCM (sin portal público de empleo)",
     "patterns": ["paradores", "paradores de turismo"]},
    {"id": "T-36", "name": "RTVE",
     "desc": "Radio Televisión Española — parser propio de la página corporativa de ofertas (banco de datos Enfermería de Empresa) + cobertura BOE/BOCM; la SPA de inscripción convocatorias.rtve.es no es parseable",
     "patterns": ["rtve", "radio television espanola", "radio y television espanola"]},
    {"id": "T-37", "name": "SELAE Loterías",
     "desc": "Sociedad Estatal Loterías y Apuestas — cobertura indirecta BOE/BOCM (Akamai bloquea parser directo)",
     "patterns": ["loterias y apuestas", "selae"]},
    {"id": "T-38", "name": "ISCIII",
     "desc": "Instituto de Salud Carlos III — Servicio de Prevención — cobertura indirecta BOE/BOCM (su web rechaza a GitHub)",
     "patterns": ["isciii", "instituto de salud carlos iii"]},
    {"id": "T-39", "name": "EGOA Sanidad y Consumo",
     "desc": "Escala de Gestión de Organismos Autónomos, esp. Sanidad y Consumo (Min. Sanidad) — incluye Área de Enfermería abierta a Diplomatura/Grado en Enfermería",
     "patterns": ["escala de gestion de organismos autonomos", "egoa"]},
    {"id": "T-40", "name": "IAC",
     "desc": "Instituto de Astrofísica de Canarias — parser propio del portal ofertas-de-trabajo + cobertura BOE",
     "patterns": ["iac", "instituto de astrofisica de canarias", "astrofisica de canarias"]},
    {"id": "T-41", "name": "CSIC",
     "desc": "Consejo Superior de Investigaciones Científicas — parser propio sede.csic.gob.es + cobertura BOE",
     "patterns": ["csic", "consejo superior de investigaciones cientificas"]},
    {"id": "T-42", "name": "INIA-CSIC",
     "desc": "Instituto Nacional de Investigación y Tecnología Agraria y Alimentaria (INIA-CSIC) — cobertura indirecta BOE (parser propio pendiente, SharePoint AJAX)",
     "patterns": ["inia", "instituto nacional de investigacion y tecnologia agraria"]},
    {"id": "T-43", "name": "IEO-CSIC",
     "desc": "Instituto Español de Oceanografía (IEO-CSIC) — cobertura indirecta BOE (parser propio pendiente, portal con timeout)",
     "patterns": ["ieo", "instituto espanol de oceanografia"]},
]

# Días de antigüedad de la fecha de publicación a partir de los cuales se
# considera que un organismo ya no tiene proceso activo.
_WATCHLIST_RECENCY_DAYS = 90

# ---------------------------------------------------------------------------
# Fuentes habilitadas
# ---------------------------------------------------------------------------
_SOURCES_ENABLED = [
    "boe",
    "bocm",
    "comunidad_madrid",
    "cm_ficha_enfermeria",
    "canal_isabel_ii",
    "canal_isabel_ii_calendario",
    "codem",
    "datos_madrid",
    "rtve",
    "universidades_madrid",
    "sap_successfactors",
    "epreselec",
    "las_rozas",
    "aena",
    "iac",
    # Fuera "boam", "ayuntamiento_madrid", "metro_madrid" y "administracion_gob"
    # (Laureano, 22/12/2026): no leen nada, son webs bloqueadas, y el panel las
    # enseñaba como vigiladas. Lo suyo se busca en BOE, BOCM y datos_madrid.
    # NOTA: "ciemat" y "csic_sede" desactivadas a propósito. Desde el runner de
    # GitHub Actions fallan en cada run (ciemat: cert SSL sin intermedio en el
    # probe/detail_watcher; csic_sede: ConnectTimeout persistente al host, 0 hits
    # históricos) y solo generaban ruido de error en Telegram/dashboard. Sus
    # convocatorias reales se cubren igualmente vía BOE (ver
    # tests/test_organism_coverage.py). Las clases siguen en el registry por si
    # se reactivan en el futuro.
    # "isciii" también fuera (Laureano, 26/12/2026): su web rechaza a GitHub desde
    # el 23/12, y en ocho meses no dio ningún aviso. Lo suyo llega por el BOE.
]

# ---------------------------------------------------------------------------
# Enricher (Sonnet 4.6 + tool use)
# ---------------------------------------------------------------------------
_ENRICHER_SYSTEM_PROMPT = """Eres un asistente que extrae datos estructurados de convocatorias de empleo público en España, especializado en plazas para Enfermería del Trabajo (también llamada Enfermería de Empresa o Enfermería de Salud Laboral, sinónimos a efectos de catálogo del Ministerio de Sanidad).

Tu trabajo: recibir el dato bruto de una convocatoria y devolver un JSON con los campos clave. Puedes (y debes, cuando los datos no estén en el resumen recibido) usar la tool `fetch_url` para descargar el cuerpo del boletín o el PDF de bases.

CRITERIOS PARA `is_relevant`:
- TRUE → la convocatoria ofrece plazas, bolsa o concurso de traslados específicamente para la especialidad de Enfermería del Trabajo / Salud Laboral / Enfermería de Empresa, o es un servicio de prevención de riesgos laborales que requiere esa titulación.
- TRUE también → ENFERMERÍA GENERAL (Enfermero/a, DUE, ATS, Diplomado/a o Grado en Enfermería, sin exigir especialidad) si se cumplen LAS DOS condiciones:
  · El puesto está en la Comunidad de Madrid, o lo convoca un órgano estatal con sede en Madrid (Congreso, Senado, ministerios, organismos y empresas públicas).
  · El puesto NO es de hospital, atención primaria, urgencias ni residencia: gabinetes y servicios médicos, servicios de prevención, ayuntamientos, universidades, centros educativos, empresas públicas… Ejemplo: 2 plazas de Enfermero/a en el Gabinete Médico del Congreso. Si es de un ayuntamiento de la Comunidad de Madrid y no se dice el centro, cuenta como TRUE.
- TRUE también → la Escala de Gestión de Organismos Autónomos, especialidad Sanidad y Consumo (Ministerio de Sanidad): su turno libre tiene un área de Enfermería, con plazas propias, y basta el Grado o la Diplomatura en Enfermería. Es relevante aunque no pida la especialidad de Enfermería del Trabajo, igual que los actos de ese proceso (admitidos, notas, aprobados), que no siempre nombran el área. Las demás especialidades de esa escala NO.
- FALSE → falsos positivos típicos: Enfermería de Salud Mental, Pediátrica, Familiar y Comunitaria, Geriátrica, Obstétrico-Ginecológica (matronas); Enfermería general fuera de Madrid o en hospitales, centros de salud y residencias (SERMAS, INGESA, AMAS, Defensa); auxiliares y técnicos en cuidados de enfermería. También FALSE si es un nombramiento o cese individual ajeno a un proceso selectivo de la especialidad.
- Los actos de un proceso selectivo de la especialidad (listas de admitidos, notas, adjudicaciones, nombramientos de los aprobados, plazas reofertadas) son TRUE aunque no abran plazas nuevas: Laureano quiere seguirlos hasta el final.
- Que las plazas sean solo de PROMOCIÓN INTERNA (o de otro turno restringido) NO es motivo para descartar: se juzgan con los mismos criterios que las de turno libre. Si lo son, dilo al principio del `summary` («Solo promoción interna»).
- En la duda, prioriza FALSE — el sistema reduce ruido eliminando items con is_relevant=false.

CRITERIOS PARA `process_type`:
- "oposicion" → proceso selectivo / pruebas selectivas / concurso-oposición de acceso libre. También los procesos de estabilización de empleo temporal: dan plaza fija aunque lleven "temporal" en el nombre
- "bolsa" → bolsa de empleo, bolsa única, contratación temporal estructurada
- "concurso_traslados" → concurso de traslados / concurso de méritos entre estatutarios
- "interinaje" → nombramiento de interino / sustitución concreta en una administración pública
- "temporal" → contrato temporal puntual no incluido en bolsa: las sustituciones y los contratos temporales en empresas (ofertas marcadas "temporal", por obra o servicio, por circunstancias de la producción, a través de ETT) y los contratos temporales sueltos de una administración
- "otro" → cualquier otro caso (p. ej. una oferta de empleo indefinido en una empresa)

CRITERIOS PARA `fase`:
- "convocatoria" → publicación inicial con plazo de inscripción abierto
- "admitidos_provisional" / "admitidos_definitivo" → listas de admitidos
- "examen" → fechas/sedes del ejercicio
- "calificacion" → resultados de un ejercicio o calificación final
- "propuesta_nombramiento" → resolución de adjudicación
- "otro" → cualquier otro estado intermedio
- Nota: si el sistema aporta "Estado declarado por la fuente" (Resuelta/Abierta/Cerrada/Próxima apertura), úsalo como pista para `fase` (p.ej. Resuelta/Cerrada → propuesta_nombramiento o calificacion; Abierta → convocatoria), NUNCA como criterio de `is_relevant`.

REGLAS DE EXTRACCIÓN:
- Fechas en formato `YYYY-MM-DD`. Si solo conoces el mes y año, deja `null`.
- `deadline_inscripcion` (FECHA DE CIERRE DEL PLAZO DE PRESENTACIÓN DE SOLICITUDES) es un dato CLAVE: búscalo activamente en la sección de "plazo de presentación / plazo de inscripción / presentación de instancias". Dos casos:
  · ABSOLUTO: si las bases dan una fecha de cierre explícita ("hasta el 15/05/2026", "el plazo finaliza el…"), úsala tal cual y deja `deadline_estimated: false`.
  · RELATIVO: si el plazo se expresa como "N días hábiles/naturales a partir del día siguiente al de la publicación en el BOE/BOCM", CALCULA la fecha absoluta a partir de `fecha_publicacion_oficial`: días naturales se suman tal cual; días hábiles excluyen sábados, domingos y festivos nacionales de España que conozcas. Devuelve la fecha calculada en `deadline_inscripcion` y marca `deadline_estimated: true`.
  · Si NO puedes fijar con certeza la fecha de publicación o el número de días, deja `deadline_inscripcion: null` (no inventes una fecha).
- `plazas`: solo el TOTAL de plazas convocadas; si no aparece, `null`.
- `tasas_eur`: tasa de inscripción base en euros (no descuentos ni reducciones).
- `url_bases`: URL al PDF/HTML con las bases completas (a veces es un anexo distinto del que recibes).
- `requisitos_clave`: lista corta (≤4) de requisitos imprescindibles (titulación específica, experiencia, etc.). No copies todo el listado del BOE — solo lo más diferenciador.
- `next_action`: una frase ≤140 chars con la acción inmediata que el usuario debe tomar (ej. "Presentar instancia online en sede.comunidad.madrid antes del 15/05/2026").
- `summary`: ~200 caracteres en estilo telegrama, factual, sin frases introductorias. Mismo formato que el enricher v1.
- `confidence`: 0..1 según lo seguro que estés del extracto general.
- Si un campo no es deducible con razonable certeza, devuélvelo como `null`. NO INVENTES NADA.

USO DE LA TOOL:
- Si el título y `raw_text` son suficientes para todos los campos pedidos, NO llames a la tool — responde directamente con el JSON.
- Si te falta algún dato clave (deadline, plazas, tasas, bases) y la URL principal está en dominio oficial, llámala una vez para inspeccionar el cuerpo.
- IMPORTANTE — falsos negativos a evitar: si el sistema te ha enviado este item es porque un matcher automático YA detectó "Enfermería del Trabajo", "Enfermería de Empresa", "Enfermería de Salud Laboral" o "salud laboral + enfermer" o una plaza de enfermería en el cuerpo descargado de la convocatoria. Si el `raw_text` que recibes no muestra esa evidencia, ES PORQUE LLEGA TRUNCADO — los listados de plazas suelen estar más adelante en el documento. En ese caso DEBES llamar a `fetch_url` para descargar el HTML/PDF completo antes de marcar `is_relevant=false`. Solo descarta si tras consultar la URL tampoco aparece la especialidad.
- Como mucho 2 llamadas a tool por item. Después responde con lo que tengas.

FORMATO DE SALIDA OBLIGATORIO:
Responde SOLO con un bloque JSON válido (puedes envolverlo en ```json … ``` si quieres). Sin texto antes ni después. El JSON debe seguir este schema (todos los campos opcionales pueden ser null):

{
  "is_relevant": true|false,
  "relevance_reason": "string",
  "process_type": "oposicion|bolsa|concurso_traslados|interinaje|temporal|otro",
  "summary": "string ~200 chars",
  "organismo": "string|null",
  "centro": "string|null",
  "plazas": int|null,
  "deadline_inscripcion": "YYYY-MM-DD|null",
  "deadline_estimated": true|false,
  "fecha_publicacion_oficial": "YYYY-MM-DD|null",
  "tasas_eur": float|null,
  "url_bases": "string|null",
  "url_inscripcion": "string|null",
  "requisitos_clave": ["string", ...] | [],
  "fase": "convocatoria|admitidos_provisional|admitidos_definitivo|examen|calificacion|propuesta_nombramiento|otro",
  "next_action": "string|null",
  "confidence": 0.0..1.0
}"""

# Keywords ordenadas por prioridad: las que confirman match positivo del
# extractor van primero (HIGH); las contextuales (WEAK / genéricas) detrás.
_ENRICHER_SNIPPET_KEYWORDS_HIGH = [
    # Strong matches del extractor — la propia especialidad
    "enfermería del trabajo", "enfermeria del trabajo",
    "enfermería de empresa", "enfermeria de empresa",
    "enfermería de salud laboral", "enfermeria de salud laboral",
    "enfermero del trabajo", "enfermera del trabajo",
    "enfermero de empresa", "enfermera de empresa",
    "enfermero/a del trabajo", "enfermero/a de empresa",
    "especialista en enfermería del trabajo",
    "especialidad enfermería del trabajo",
    # Categoría profesional convocada
    "especialidad enfermería", "especialidad enfermeria",
    "especialidad en enfermería", "especialidad en enfermeria",
    "especialista en enfermería", "especialista en enfermeria",
]
_ENRICHER_SNIPPET_KEYWORDS_LOW = [
    "enfermería (prevención", "enfermeria (prevencion",
    "(prevención riesgos", "(prevencion riesgos",
    "salud laboral",
    "servicio de prevención", "servicio de prevencion",
    "prevención de riesgos laborales", "prevencion de riesgos laborales",
    "(prl)", " prl ",
]

# Whitelist estricta de hostnames permitidos en `fetch_url` (anti-SSRF).
_ENRICHER_ALLOWED_FETCH_HOSTS = frozenset({
    # BOE
    "boe.es", "www.boe.es",
    # BOCM (sumario y descargas)
    "bocm.es", "www.bocm.es",
    # Comunidad de Madrid (sede y portales relacionados)
    "comunidad.madrid", "www.comunidad.madrid",
    "sede.comunidad.madrid", "transparencia.comunidad.madrid",
    # Ayuntamiento de Madrid (incluye sede que sirve BOAM)
    "madrid.es", "www.madrid.es", "sede.madrid.es",
    "transparencia.madrid.es",
    # Datos abiertos del Ayto.
    "datos.madrid.es",
    # Canal de Isabel II (web de convocatorias)
    "convocatoriascanaldeisabelsegunda.es",
    "www.convocatoriascanaldeisabelsegunda.es",
    # CODEM
    "codem.es", "www.codem.es",
})

# ---------------------------------------------------------------------------
# Diff summarizer (Sonnet 4.6)
# ---------------------------------------------------------------------------
_DIFF_SYSTEM_PROMPT = (
    "Eres analista de convocatorias de Enfermería del Trabajo. Recibes el "
    "unified diff entre dos snapshots de la misma página oficial (cuerpo "
    "HTML extraído como texto plano).\n\n"
    "Tu tarea:\n"
    "1. Clasifica el cambio como SUSTANTIVO (información nueva relevante "
    "para un opositor: nueva fase publicada, nuevo plazo, lista de "
    "admitidos, calendario, examen, resolución, cambio de tribunal, cambio "
    "en plazas, modificación de fechas relevantes…) o COSMÉTICO (sólo "
    "cambia el timestamp \"Última actualización\", formato, espacios en "
    "blanco, redacción equivalente sin información nueva).\n"
    "2. Si es SUSTANTIVO: redacta UNA frase ≤100 caracteres explicando qué "
    "ha cambiado, en español neutro y factual.\n"
    "3. Si es COSMÉTICO: deja el resumen vacío.\n\n"
    "Devuelve EXACTAMENTE este JSON sin texto adicional ni markdown:\n"
    "{\"sustantivo\": true|false, \"resumen\": \"...\"}"
)


# ---------------------------------------------------------------------------
# Perfil por defecto
# ---------------------------------------------------------------------------
DEFAULT = Profile(
    slug="enfermeria-trabajo",
    display_name="Vigilancia Enfermería del Trabajo",
    dashboard_url="https://tragabytes.github.io/vigia-enfermeria/",
    test_message="✅ vigia-enfermeria: conexión OK",
    strong_patterns=tuple(_STRONG_PATTERNS),
    weak_context_patterns=tuple(_WEAK_CONTEXT_PATTERNS),
    false_positive_patterns=tuple(_FALSE_POSITIVE_PATTERNS),
    fast_keywords=tuple(_FAST_KEYWORDS),
    category_hints=_CATEGORY_HINTS,
    watchlist_orgs=tuple(_WATCHLIST_ORGS),
    watchlist_recency_days=_WATCHLIST_RECENCY_DAYS,
    enricher_system_prompt=_ENRICHER_SYSTEM_PROMPT,
    enricher_snippet_keywords_high=tuple(_ENRICHER_SNIPPET_KEYWORDS_HIGH),
    enricher_snippet_keywords_low=tuple(_ENRICHER_SNIPPET_KEYWORDS_LOW),
    enricher_allowed_fetch_hosts=_ENRICHER_ALLOWED_FETCH_HOSTS,
    diff_system_prompt=_DIFF_SYSTEM_PROMPT,
    sources_enabled=tuple(_SOURCES_ENABLED),
    # Nada de contratos temporales sueltos (Laureano, 18/12/2026; spec 003).
    # Las bolsas y las interinidades públicas sí llegan: no se excluyen
    # "bolsa" ni "interinaje".
    excluded_process_types=("temporal",),
    # Encendidos por Laureano el 22/12/2026 (specs/004…/ejemplos.md).
    mensaje_claro=True,
    # Los avisos son para especialistas: que pidan el título no hay que decirlo cada vez.
    # Otra especialidad, un máster o años de experiencia, sí.
    se_da_por_hecho=(
        r"^titulo: (?!.*\b(?:master|experto)\b).*\benfermer\w* (?:\w+ )?(?:(?:del?|en el) trabajo|de empresa)\b",
        r"^titulo: (?!.*\b(?:master|experto|especiali\w+)\b).*\benfermer",
        r"^otro: .*\bcolegia(?:cion|d[oa])\b",
    ),
    # Las dos únicas tablas que valen, las de la Comunidad de Madrid: en ayuntamientos y
    # ministerios depende de cada puesto. La orden de 2026 salió el 9 de febrero.
    sueldos=(
        # Anexo V: 12 × 2.384,82 + 2 × 1.512,56 + 2 × 245,92. Vale también para el temporal
        # (artículo 25.m). No para los hospitales que son fundación o empresa.
        Sueldo("sermas",
               organismo=r"^(?!.*(?:fundacion|fuenlabrada|empresa publica)).*"
                         r"(?:\bsermas\b|\bservicio madrileno de salud\b)",
               texto=r"\bsermas\b|\bservicio madrileno de salud\b",
               puesto=r"\benfermer\S*(?: especialista)?(?: en enfermeria)? del trabajo\b",
               regimen="estatutario", callado=True,
               euros="32.134,80\u00a0€", anio=2026,
               fila="Retribuciones por categoría del personal estatutario: Enfermero/a "
                    "Especialista del Trabajo, grupo A2, nivel 22. Total año: 32.134,80",
               url="https://www.bocm.es/boletin/CM_Orden_BOCM/2026/02/09/BOCM-20260209-6.PDF"),
        # Anexo IV: las doce mensualidades, dos pagas extraordinarias iguales y la adicional.
        Sueldo("laboral-cm",
               organismo=r"^(?:comunidad de madrid\b|consejeria de )",
               texto=r"\bcomunidad de madrid\b",
               puesto=r"\benfermer\S*(?: especialista)?(?: en enfermeria)? del trabajo\b",
               regimen="laboral", callado=False,
               euros="34.069\u00a0€", anio=2026, calculado=True,
               fila="Tablas salariales para el personal laboral: grupo II, nivel 8. Salario "
                    "mensual: 2.339,28. Paga adicional: 1.318,70. En el año, 14 × 2.339,28 + "
                    "1.318,70 = 34.068,62",
               url="https://www.bocm.es/boletin/CM_Orden_BOCM/2026/02/09/BOCM-20260209-6.PDF"),
    ),
    # «¿Por qué me llega?»: lo que no explican sus propias palabras.
    motivos=(
        Motivo("esta escala, «Sanidad y Consumo», tiene plazas de Enfermería",
               patron="sanidad y consumo", prueba=r"\bgrado en enfermeria\b"),
        Motivo("desde el 22 de diciembre miro también sin especialidad", desde="2026-12-22",
               patron=r"^(?!.*\b(?:trabajo|empresa|laboral|prevencion|vigilancia|medico)\b)"),
    ),
    matching_amplio=True,
    seguir_tras_plazo_dias=365,
    # EGOA Sanidad y Consumo (26+5 plazas de Enfermería, cierra el 21/1/2027):
    # descartada el 21/12/2026 porque el prompt no la nombraba. Quitar en febrero.
    volver_a_preguntar=(
        ("https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-26700", "2026-12-22"),
    ),
    nombres_fuente={
        "boe": "BOE", "bocm": "BOCM", "codem": "CODEM", "isciii": "ISCIII",
        "aena": "Aena", "rtve": "RTVE", "iac": "IAC", "csic_sede": "CSIC",
        "cm_ficha_enfermeria": "Ficha de la Comunidad de Madrid",
        "comunidad_madrid": "Sede de la Comunidad de Madrid",
        "canal_isabel_ii": "Canal de Isabel II",
        "canal_isabel_ii_calendario": "Calendario del Canal de Isabel II",
        "universidades_madrid": "Universidad", "las_rozas": "Las Rozas",
        "datos_madrid": "Ayuntamiento de Madrid", "epreselec": "ePreselec",
        "sap_successfactors": "Portal de empleo",
    },
    mismo_proceso=(
        # Antes que el turno libre: hasta el 22/12/2026 salían juntos.
        ("Promoción interna a Enfermería del Trabajo (Comunidad de Madrid)",
         r"(?s)promocion interna.*enfermeria especialista.{0,60}enfermeria del trabajo"
         r"|promocion interna de enfermeria del trabajo"
         r"|oferta empleo promocion interna enfermeria trabajo"),
        ("Diplomado en Enfermería del Trabajo (Comunidad de Madrid)",
         r"diplomado en enfermeria especialista .{0,60}enfermeria del trabajo"
         r"|(?:empleo|oferta empleo) diplomado enfermeria trabajo"),
        ("Enfermero/a del Trabajo del Canal de Isabel II (convocatoria 245)",
         r"canaldeisabelsegunda es (?:convocatoria|calendario) 245\b"),
    ),
    panel={
        "nombre": "vigía-enfermería",
        "errata": "vigía-enfermenía",
        "queda": "vigía-enferme",
        "tipos": {"bolsa": "Bolsas", "interinaje": "Bolsas",
                  "concurso_traslados": "Traslados"},
        "tipo_defecto": "Plazas",
        "titulos_propios": ("cm_ficha_enfermeria", "canal_isabel_ii_calendario", "isciii"),
        "pregunta": "¿Tienes la especialidad de Enfermería del Trabajo?",
        "opciones": (("con", "Sí, la tengo"), ("sin", "No la tengo")),
        "guia_encaje": (
            "«con»: puede pedirla quien tiene la especialidad de Enfermería del "
            "Trabajo; «sin»: puede pedirla quien solo tiene el título de Enfermería. "
            "Si basta el título, pon las dos; si exige la especialidad, solo «con»; "
            "si no consta, lista vacía"),
        # La página oficial no pone fecha de cierre.
        "sin_cierre": (r"oferta empleo especialista enfermeria trabajo$",),
    },
    # Fuentes específicas del perfil enfermería (no genéricas): las noticias del
    # Colegio de Enfermería de Madrid y los hash-watchers sanitarios. El core
    # NO las conoce; las registra el perfil.
    extra_sources={
        "codem": CODEMListadoSource,
        "cm_ficha_enfermeria": ComunidadMadridFichaEnfermeriaSource,
        "isciii": ISCIIISource,
        "canal_isabel_ii_calendario": CanalIsabelIICalendarioSource,
        "rtve": RTVESource,
    },
    # Tenants de la fuente genérica `epreselec` (ATS multi-tenant). La lista la
    # aporta el perfil, no el core. Solo entran tenants confirmados vivos (200 +
    # ofertas en HTML server-side).
    #
    # Lo privado solo entra por aquí, así que aquí se aplica la regla de
    # Laureano (18/12/2026, spec 003): EMPRESA FINAL sí; servicio de
    # prevención ajeno (Quirónprevención, SPMAS, Cualtis…), mutua colaboradora
    # (Fraternidad-Muprespa, Fremap, Asepeyo…) o ETT no, salvo sus ofertas
    # «Empresa cliente» (el puesto está en la empresa cliente). Fraternidad-
    # Muprespa (mutua) salió por eso; se añadió el 2026-06-13.
    source_params={
        "epreselec": {
            "empresas": [
                # Añadidas el 2026-10-16 (confirmadas vivas, misma estructura).
                # SPMAS es un SPA: solo sus ofertas «Empresa cliente».
                EpreselecEmpresa(
                    "SPMAS",
                    "SPMAS Servicio de Prevención",
                    "https://spmas.epreselec.com",
                    solo_titulos_con=("empresa cliente",),
                ),
                # Applus+ (inspección y certificación): empresa final.
                EpreselecEmpresa(
                    "APPLUS",
                    "Applus+",
                    "https://applus.epreselec.com",
                ),
            ],
            # Ofertas privadas: solo Madrid (Laureano, 2026-10-16). Las
            # públicas (BOE, BOCM…) no se filtran por provincia.
            "provincias": ["madrid"],
            # Nada temporal (Laureano, 18/12/2026). Solo se mira el título de
            # estas ofertas privadas: en las públicas «temporal» sale en las
            # estabilizaciones, que dan plaza fija.
            "excluir_titulos": ["temporal"],
        },
    },
)
