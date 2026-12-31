# Mantenimiento de vigia-core

Procedimientos paso a paso. Las reglas (el porqué) están en `CLAUDE.md`; aquí, el cómo.

## 1. Pasar la suite

```
PYTHONIOENCODING=utf-8 python -m pytest tests -q --capture=no
```

- Resultado esperado a v0.27.3: **1360 passed, 3 skipped**, y 22 más si están las del panel (abajo); sin ellas, un `skipped` más.
- **Las del panel** (`tests/test_panel_en_navegador.py`) lo abren en un navegador de verdad: cinco anchos, tres días tipo, «reducir movimiento», sin dejar guardar nada, los enlaces de Telegram y sin datos. Hace falta `pip install -e ".[test,navegador]"` y `playwright install chromium`; sin eso se saltan. Tardan minuto y medio.
- **En cada PR las pasa el CI** (`tests.yml`): la suite en Python 3.9 y, aparte, el panel, que ahí no puede saltarse (D154).
- En las sesiones en la nube de Claude, el script de arranque del entorno deja un `python3.9` con el núcleo y pytest instalados (D65): `python3.9 -m pytest tests -q`.
- Sin `PYTHONIOENCODING=utf-8`, en Windows falla `test_probe.py::test_exit_code_1_si_alguna_fuente_falla`: la consola cp1252 no sabe escribir el `→`. Lo mismo les pasa a `--probe` y `--dry-run`.
- En Windows falla también `test_reglas_sin_ia.py::test_se_corrige_lo_guardado_solo_en_su_ultima_version`: su reloj da la misma hora a dos cosas guardadas seguidas. En GitHub pasa.
- `--capture=no` hace falta en las consolas que rompen la captura de pytest.
- Si faltan dependencias (`No module named 'requests'`), instala el núcleo en un entorno aparte: `python -m venv <dir>` y `<dir>/Scripts/python -m pip install -e .`.
- El código tiene que funcionar en **Python 3.9**: nada de `X | Y` en tiempo de ejecución; `from __future__ import annotations`.

## 2. Ver el estado real de producción

El `seen.db` local casi nunca coincide con producción. Cada bot guarda su base de datos en su rama `state` y el dashboard en su rama `gh-pages`.

```
git fetch origin state
git show FETCH_HEAD:state/seen.db > <scratch>/prod.db
git show origin/gh-pages:data/items.json
```

(Estos comandos se lanzan en el repo del **bot**, no en el del núcleo.)

- No subas `state/` local a la rama `state` ni edites la base de datos local sin restaurarla antes.
- Para saber si un aviso de los logs hizo daño de verdad: busca el `id_hash` del item en `data/items.json`. Si no está, era solo ruido en el log.

## 3. Leer el log de un run

El `conclusion: success` no basta, y el «probe 200 OK» del dashboard tampoco: puede haber items perdidos por timeouts sueltos.

```
gh run list -R tragabytes/<bot> --workflow daily.yml -L 10
gh run view <id> -R tragabytes/<bot> --log | grep -E "WARNING|errores|DetailWatcher"
```

Síntoma típico de pérdida silenciosa: `<fuente> 2 raw items, 1 errores` con el probe en verde. En el BOE y el BOCM ya no es silenciosa: el boletín que falta sale en el panel («¿Se ha leído todo?»), se vuelve a pedir en cada lectura hasta diez días y, al tercero, abre la issue (D141, tabla `boletines`). Si a los diez días sigue sin leerse, se da por perdido: hay que hacer un backfill de ese día (§4).

`sueldo: <título> → <lo que dice>`, solo en enfermería: lo que dirá la línea 💶 de ese aviso. Sale una vez por convocatoria que se puede pedir; si hoy no hay ninguna nueva, no sale. `sin mirar` es que falló la IA o la web, y se repite.

**Issue de averías** («🔴 ISCIII lleva 3 días sin leerse»; su título es el asunto del correo, `_titulo` en `health_alert.py`): se abre cuando una fuente lleva 3 días seguidos fallando y se cierra sola cuando no queda ninguna así. Un fallo suelto solo se ve en el panel (D99).

`bloqueada por el anti-robots de Cloudflare (HTTP 429)` (o 403), en el log, en el probe o en la issue de salud: la web contesta con su comprobación anti-robots en vez de con el contenido. No es un límite de peticiones ni un parser roto, así que esperar o reintentar no lo arregla. No se fuerza (nada de cambiar el User-Agent, proxies ni navegadores): se mira desde cuándo pasa y Laureano decide si se desactiva la fuente, como Colejobs y Workday en docencia (D63). Desde otro sitio puede responder bien: Cloudflare decide por cliente y por origen, no por la URL.

Run en rojo con `Telegram no respondió: N mensajes guardados para el próximo run`: no se ha perdido nada. Cada envío se reintenta 3 veces; lo que no sale queda en la tabla `pending_messages` de la base de datos y el siguiente daily lo reenvía con la marca «Con retraso» (D48).

## 4. Backfill (recuperar un periodo pasado)

- Con `since` de más de 30 días, el run de Actions se pasa de tiempo y se aborta (boletines con paginación completa × 100+ días = miles de PDF; el BOE = miles de items con anexos).
- `dry_run=true` **no acorta** el run: sigue descargándolo todo; solo evita guardar y avisar por Telegram.
- Hazlo por meses (`since=2025-12-01`, luego `2026-01-01`, …) o en local.

## 5. Publicar una versión nueva del núcleo

El núcleo se publica **por etiqueta** (sin script de sincronización).

1. Cambios **aditivos** y con la suite en verde sin tocar los tests existentes.
2. En el mismo commit, subir `version` en `pyproject.toml` (va a la par de la etiqueta; aditivo = minor, arreglo = patch).
3. PR y fusionar. La etiqueta `vX.Y.Z` la crea sola el workflow `tag-version` sobre el commit de merge, si aún no existe (D68). Comprobar que salió: `git ls-remote --tags origin vX.Y.Z`. Si no sale (mirar el run de `tag-version` en Actions), se crea a mano: `git tag vX.Y.Z <sha> && git push origin vX.Y.Z`. Las sesiones de Claude en la nube no pueden crear etiquetas: solo suben a su rama.
4. En **cada bot**: cambiar la línea `vigia-core @ git+https://github.com/tragabytes/vigia-core@vX.Y.Z` de `requirements.txt`, PR y esperar su CI (instala la etiqueta, tests y un dry-run).
5. Comprobar en el primer daily real de cada bot lo que el arreglo prometía (apartado 3). El dry-run del CI arranca con la base de datos vacía, así que no prueba nada que dependa del estado.

**Si algo se resumió mal porque a la IA le faltaba un dato**, y ese dato lo tiene la fuente: que la fuente lo ponga en `text` y añada `extra={"volver_a_resumir": "<fecha y hora UTC>"}`. El siguiente daily lo resume otra vez y no avisa (D122).

**Si el prompt descartó algo que valía**, corregirlo no basta: ya está en la base como descartado. Añadir su enlace y la fecha de hoy a `volver_a_preguntar` en el perfil y el siguiente daily lo juzga otra vez (D102).

**Si cambia un prompt o el modelo**, probarlo antes de fusionar con la IA real: workflow `eval-enricher` del núcleo, lanzado sobre la rama. No guarda nada ni avisa. Con `perfiles` = `enfermeria` y `modelos` = `claude-sonnet-4-6:-:2048` cuesta unos 0,60 $ y tarda 6 minutos; `solo` limita a los casos cuyo id empiece así. Los casos están en `evals/enricher/casos.json`: añadir uno por cada cosa nueva que el prompt deba distinguir.

## 6. Crear un bot nuevo

El núcleo no sabe de perfiles. Un bot nuevo es un repo fino que instala `vigia-core` por pip, define su `Profile` y aporta solo sus fuentes propias. Referencia viva: `vigia-docencia`.

### El `Profile`

`@dataclass(frozen=True)` en `vigia/profile.py`. El núcleo lo lee con `get_active_profile()`. Ejemplo completo: `vigia/_default_profile.py` (Enfermería del Trabajo, el que se carga si nadie fija otro).

| Grupo | Campos |
|---|---|
| Identidad | `slug`, `display_name`, `dashboard_url`, `test_message` |
| Matching (extractor) | `strong_patterns`, `weak_context_patterns`, `false_positive_patterns`, `fast_keywords`, `category_hints` |
| Watchlist (dashboard) | `watchlist_orgs`, `watchlist_recency_days` |
| Enricher / diff (LLM) | `enricher_system_prompt`, `enricher_snippet_keywords_high/low`, `enricher_allowed_fetch_hosts`, `diff_system_prompt` |
| Fuentes | `sources_enabled`, `extra_sources`, `source_params` |
| Panel | `panel` (nombre, tipos, pregunta, portales…; las claves, en el comentario de `profile.py`) |
| Calendario | `calendario`: avisos de una vez al año, para lo que ninguna fuente trae ([spec 009](specs/009-calendario/spec.md)). Lo que no encaja con quien los recibe va en la variable `VIGIA_NO_ENCAJA` del `daily.yml` de cada bot (o en un secreto, si ha de ser privado) ([spec 010](specs/010-lo-que-no-encaja/spec.md)) |
| Reglas sin IA | `descartes` (lo que siempre es que no, según el título y quién lo publica en el BOE) y `fecha_en_ficha` (el plazo, de un campo de la web) ([spec 011](specs/011-arquitectura/spec.md)) |
| Saneado LLM | `valid_process_types` (6 genéricos por defecto; cada bot puede ampliarlos) |

Se quedan en el núcleo: `normalize()`, esquema SQLite, credenciales de Telegram, `USER_AGENT`, fases de proceso.

### El arranque (un proceso = un bot = un perfil)

El extractor y el enricher compilan sus patrones **al importarse**, leyendo el perfil activo. Por eso el perfil se fija **antes** de importar el pipeline:

```python
from vigia.profile import set_active_profile
from vigia_<bot>.profile import PERFIL_<BOT>

set_active_profile(PERFIL_<BOT>)        # 1) ANTES de tocar el pipeline

def main() -> None:
    from vigia.main import main as _core_main   # 2) import diferido
    _core_main()
```

### Estructura del repo

```
vigia_<bot>/
  profile.py      PERFIL_<BOT> = Profile(...)
  __main__.py     arranque de arriba
  sources/        fuentes propias (registradas en extra_sources)
requirements.txt  vigia-core @ git+https://github.com/tragabytes/vigia-core.git@vX.Y.Z
.github/workflows/daily.yml   cron + VIGIA_STATE_DIR + `python -m vigia_<bot>`
web/              opcional: el panel lo pone el núcleo (apartado 9)
tests/            solo tests del bot
```

- **Fuente propia**: clase `Source` en `vigia_<bot>/sources/`, registrada en `Profile.extra_sources={"<id>": MiFuente}`. Si el id coincide con una del núcleo (p. ej. `bocm`), la **sustituye** para ese bot. Si se lee boletín a boletín, `por_dias = True`, los días de `dias_de_boletin(...)` y cada error empezando por su día (D141).
- **Si es un portal que lista lo que está abierto** (D169): `listados()` da su nombre, `self.desde(nombre, since_date)` dice desde cuándo mirar, y `self.leidos_hoy.add(nombre)` se pone solo si se leyó entero y traía algo. **Al encenderlo llega de una vez todo lo que tenga abierto**: antes, ensayarlo con una copia de la base. Y el bot ya tiene que haber corrido un día con la v0.29.0 o posterior, porque ese primer día da por leídos todos los portales (D171). No vale para listados que mezclan lo cerrado de otros años.
- **Ajustar una fuente del núcleo** sin reescribirla: `Profile.source_params={"boe": {...}}`. Los valores por defecto son los de enfermería.
- **¿Al núcleo o al bot?** Genérica (un boletín autonómico, un portal que sirve a varios perfiles) → núcleo (`vigia/sources/` + `CORE_SOURCES` en `registry.py`). De un nicho concreto → bot.
- **Estado aislado**: cada bot fija `VIGIA_STATE_DIR`; nunca comparten `seen.db`.
- **Tests del bot**: solo su perfil y sus fuentes, por comportamiento (`extract()` → match / None / categoría), más un `conftest.py` que fija el perfil. **Nunca copiar tests del núcleo** (regla 6 de `CLAUDE.md`).
- **Secrets (3)**: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `ANTHROPIC_API_KEY` (sin esta, el bot funciona sin enriquecer).

## 7. Sustituir un bot ya desplegado (cutover)

Para no volver a avisar de lo ya visto:

1. Copia el `seen.db` del bot viejo a la rama `state` del nuevo.
2. Primer run real esperando **0 avisos repetidos**.
3. Comprueba Telegram con `send_test` (workflow de ping manual).
4. Apaga el cron del bot viejo y archiva su repo.

## 8. Lanzador externo del daily

GitHub arranca el horario de los dailies con horas de retraso (D60), así que cada mañana un servicio externo, cron-job.org, pulsa el botón «Run workflow» de cada bot. El horario de GitHub se queda de respaldo. Montado el 19/12/2026 con la cuenta de Laureano en cron-job.org; estos pasos sirven para rehacerlo o para cambiar la clave.

**1. La clave de GitHub** (en github.com, con la cuenta `tragabytes`): *Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token*.
- Nombre: `lanzador-dailies-vigia`. Caducidad: un año (*Custom*). **La actual caduca el 19/12/2027.**
- *Repository access → Only select repositories*: `vigia-enfermeria` y `vigia-docencia`, nada más.
- *Permissions → Repository permissions → Actions: Read and write*. Nada más (GitHub añade *Metadata: Read* solo).
- Copia la clave al generarla: GitHub no la vuelve a enseñar. No la pegues en ningún chat ni repositorio.

**2. Las dos tareas en cron-job.org** (una por bot), con la cuenta que crees allí:
- URL: `https://api.github.com/repos/tragabytes/<bot>/actions/workflows/daily.yml/dispatches` (`<bot>` = `vigia-enfermeria` o `vigia-docencia`).
- Horario: lunes a viernes, 09:00, zona horaria `Europe/Madrid` (así no hay que tocarlo con el cambio de hora). Mejor separadas unos minutos: 09:00 enfermería y 09:05 docencia.
- En las opciones avanzadas: método `POST`; cuerpo `{"ref":"main"}`; cabeceras `Authorization: Bearer <la clave>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28` y `Content-Type: application/json`. Al pegar la clave, que no se borre el `Bearer ` de delante: sin él GitHub contesta 401 (pasó al montarlo).
- La segunda tarea sale más rápido con *Acciones → Clonar* sobre la primera (se crea desactivada): cambiar título, URL y hora, y activarla. Así la clave solo se pega una vez.
- Activa el aviso por correo si la tarea falla.
- Al probarla, GitHub contesta **204** y lanza un daily de verdad: puede mandar avisos a Telegram si hay novedades. 401 = clave mal copiada o caducada; 404 = falta el permiso de Actions o el repositorio en la clave; 422 = la rama no se llama `main`.

**3. Comprobarlo**: `gh run list -R tragabytes/<bot> --workflow daily.yml -L 5` debe enseñar cada mañana un run `workflow_dispatch` hacia las 08:00 UTC (07:00 UTC en verano).

**Cuando caduque la clave**, cron-job.org empezará a recibir 401 y los dailies volverán a salir tarde, por el respaldo. Genera una nueva con los mismos pasos y cámbiala en las dos tareas. De paso, revisa `X-GitHub-Api-Version`: la respuesta de GitHub del 19/12/2026 anunciaba la retirada de la 2022-11-28 para el 10/3/2028 (cabecera `Sunset`).

## 9. El panel

Un solo panel para todos los bots, en `vigia/panel/` (página, estilos, código y letra; sin dependencias ni compilación). El `daily.yml` de cada bot lo copia con `python -m vigia.publicar_panel` justo antes de publicar.

| Qué | Dónde |
|---|---|
| Qué avisos son la misma convocatoria | `vigia/procesos.py` |
| Si puede apuntarse: la primera línea del aviso, del recordatorio y de la ficha | `vigia/porque.py` |
| Qué piden las bases, tasa, examen y dónde se pide | `vigia/bases.py` (dónde están y cómo se abren), `vigia/clausulas.py` (qué apartados se leen y si cada frase está) y `vigia/leer_bases.py` (qué se le pregunta a la IA). Tabla `bases` de la base |
| Qué tipo de plaza es y cuánto se cobra | `vigia/sueldo.py` (qué se le pregunta a la IA, qué frase vale y con qué palabras se dice) y `cuanto`, en `vigia/leer_bases.py` (de dónde se lee). Tabla `sueldos` de la base. La tabla oficial, en `sueldos` del perfil: `None` lo apaga entero, como en docencia |
| Por qué llega cada cosa, y la frase del anuncio que lo prueba | `vigia/motivos.py`, sin IA; las excepciones de cada bot, en `motivos` y `titulos_propios` de su perfil. Tabla `citas` de la base. En Telegram lo coloca `_cita`, en `vigia/mensaje_claro.py` |
| Título, nombre corto y pasos en una línea, con IA | `vigia/fichas.py` (tabla `fichas` de la base) |
| Lo propio de cada bot | `panel`, `mismo_proceso` y `se_da_por_hecho` (lo que no se dice como condición) en su perfil |
| Datos que lee | `data/procesos.json` (lo vivo), `data/cerrados.json` (solo al buscarlo), `data/panel.json` |

- **Publicarlo sin buscar ni avisar**: en el bot, Actions → daily → *Run workflow* → «Solo republicar el panel». Escribe también las fichas que falten y pone enteros los enlaces que se guardaron recortados (D151).
- **Verlo en local**: `python -m vigia_<bot> --panel` con una copia de la base de producción (apartado 2) exporta los datos a `docs/data/`; `python -m vigia.publicar_panel <carpeta>`, copiar esos datos a `<carpeta>/data/` y servirla con `python -m http.server`.
- **Dos convocatorias mezcladas, o una repetida**: la regla está en `_claves` de `procesos.py`; para un caso concreto, `mismo_proceso` del perfil (vale también para Telegram). Ante la duda no se junta.
- **Un texto malo**: es la ficha. Se vuelve a escribir sola cuando cambia algo del proceso; para rehacerlas todas, subir `VERSION` en `fichas.py`. Antes de cambiar su prompt, verlo con la IA real: workflow `eval-enricher` con `perfiles` = `fichas`; no guarda ni publica nada.
- **Una frase o una regla de «puede apuntarse» se cambia solo en `porque.py`.** Cada proceso viaja con su calendario (`dice`: qué se dice hasta cada día) y el teléfono solo elige el tramo de hoy. Un test ejecuta el `panel.js` y comprueba que no decide nada por su cuenta.
- **Un «No lo sé seguro» que no debería serlo**: mirar en la tabla `porques` de la base qué se leyó (`leido`, `pide`). Si la página se abre bien desde aquí y pone el plazo, falta esa forma de escribirlo en `plazos.py`: primero su texto en `tests/datos/` y el test.
- **Una respuesta de «¿Por qué me llega?» no explica nada**: mirar `porque` de ese proceso en `data/procesos.json` (`p`, `h` y las citas, `c`). Si las palabras no bastan, un `Motivo` en el perfil: por unas palabras (`patron`) o por el portal (`fuente`). Las frases se rehacen en cada publicación; las citas se guardan una vez, al leer el anuncio.
- **Un mensaje de Telegram se parte en más trozos de la cuenta, o Telegram lo rechaza**: `_cabe`, en `notifier.py`. Telegram cuenta solo lo que se ve (4.096 letras) y admite 100 formatos por mensaje, entre negritas, enlaces y citas.
- **Mandar una prueba de Telegram solo a Laureano**: en una rama de usar y tirar del bot de enfermería, un workflow que mire los destinatarios con `getChat` y mande solo al chat privado con su nombre; si hay duda, nada. Sin escribir nombres ni números de chat, que el registro es público. El `test-telegram.yml` de docencia no sirve para esto: le llega a quien recibe los avisos.
- **Verla sin buscarla**: `<panel>#p/<id>/porque`, con los diez primeros signos de su `id_hash`.
- **Un dato de las bases está mal, o falta**: mirar en la tabla `bases` qué frase se guardó. Si la frase es buena y el dato no, la regla es `cuadra` o `deja_fuera`; si la frase habla de otra cosa, `_HABLA_DE`; si no ha encontrado las bases, `bases.py`. Primero el test, con su texto. Lo ya guardado no se vuelve a leer hasta que salga otro anuncio de ese proceso.
- **Cambiar la tabla oficial de sueldos, una vez al año**: la de 2026 salió en el BOCM del 9 de febrero (orden sobre las nóminas del personal de la Comunidad). En `vigia/_default_profile.py`, en las dos filas de `sueldos`, se cambian `euros`, `anio`, `fila` y `url`; `clave`, nunca. SERMAS: anexo V, «Enfermero/a Especialista del Trabajo», total del año. Personal laboral: anexo IV, grupo II, nivel 8, y se calcula 14 × el salario mensual + la paga adicional. No se relee nada: sale con el siguiente daily. Mientras tanto, el aviso da la anterior con su año.
- **Un sueldo o un tipo de plaza está mal, o falta**: mirar en la tabla `sueldos` qué frases se guardaron y de dónde (`que`). Primero, el test con su texto en `tests/test_sueldo.py`. Una cifra pide dos lectores: el programa la reconoce como sueldo y la IA señala su frase; si no coinciden, «No he podido averiguar el sueldo». Lo guardado no se relee solo: hay que borrar su fila de la rama `state`.
- **Quitar solo las cifras** (es la marcha atrás acordada si una sale mal): en `cobra`, de `sueldo.py`, no usar `t` del sueldo si lleva «€». El tipo de plaza y el enlace se quedan.
- **Leer las bases con la IA real, sin guardar ni avisar**: workflow `eval-enricher` sobre la rama, con `perfiles` = `bases` y, si se quiere, `solo` con el principio de sus `id_hash`. Todas las de los dos bots: 0,21 $ y 6 minutos. De enfermería enseña también el sueldo y el tipo de plaza.
- **Quitar el nuevo y volver al de antes**: en el `web/` del bot, `clasico.html` pasa a `index.html`, y se quita del `daily.yml` el paso «Añadir el panel del núcleo».
- **`credit balance is too low` en el log**: se acabó el saldo de la API de Claude. El panel sigue saliendo, con los títulos oficiales recortados; los avisos nuevos llegan sin resumir ni filtrar por la IA. Al recargar, lo pendiente se resume solo.
