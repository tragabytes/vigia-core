# Decisiones de vigia

Lo que Claude decide mientras Laureano no está, para que lo revise. Cada entrada dice **qué** se decidió, **por qué** y **cómo se deshace**. Las marcadas con ❓ necesitan su respuesta.

## Para leer primero (noche del 21 al 22/12)

**Con fecha, y el bot no te lo dijo bien:**

| Cierra | Qué | Enlace |
|---|---|---|
| **28/12, 15:00** | **Docencia**: profesores visitantes en EE. UU., Canadá, Alemania y China, curso 2027-28. El bot ya la da con esta fecha (v0.24.2), sin la hora | [Ministerio](https://www.educacionfpydeportes.gob.es/servicios-al-ciudadano/catalogo/general/05/051070/ficha/051070-2027.html) |
| **28/12** | **Enfermería**: elección de destino de Enfermería del Trabajo, Comunidad de Madrid. El aviso decía 25/12 | [BOCM](https://www.bocm.es/bocm-20261211-11) |
| **29/12** | **Docencia**: oposición de Secundaria de la Generalitat Valenciana | ya avisada |
| **Hacia el 30/12** | **Enfermería, sin especialidad**: 1 plaza en el Ayuntamiento de Alcobendas, concurso-oposición libre. El bot no la avisará: es del 30/11, anterior al cambio. Te la dije el 22/12 | [BOE](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-25140) |
| **31/12** | **Enfermería**: 1 plaza de Enfermería del Trabajo en el Hospital Gómez Ulla, **solo promoción interna** de Defensa. Nunca avisada. Puede ser algún día más por festivos locales: cuenta con el 31 | [BOE](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-25212) |
| **3/1** | **Docencia**: profesor de español en Dubái. Nunca avisada | [TodoELE](https://todoele.net/ofertas-trabajo/teacher-spanish-advantage-also-offer-french) |
| **21/1** | **Enfermería**: oposición EGOA Sanidad y Consumo, 31 plazas del área de Enfermería. Nunca avisada: la IA la descartó | [BOE](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-26700) |

Sin fecha: la oferta de empleo de 2025 del Ayuntamiento de Madrid trae 6 plazas de Enfermero/a del Trabajo. No he podido confirmar si ya salieron las bases.

**¿Miramos en el sitio correcto?** Sí en general. Fallaba qué se abría y qué se descartaba: en 2026 no se abrió **ninguno** de los 5.051 anuncios de ayuntamientos del BOCM, y así llegó 20 días tarde la plaza fija de Getafe.

**Cómo está:** publicado el 22/12. Lo que contestaste por la mañana va en la v0.20.0 (D94-D98). La noche fue en el núcleo v0.19.0 ([#78](https://github.com/tragabytes/vigia-core/pull/78)) y los dos bots ([enfermería #61](https://github.com/tragabytes/vigia-enfermeria/pull/61), [docencia #63](https://github.com/tragabytes/vigia-docencia/pull/63)). Los primeros dailies salieron en verde (D92).

**Lo que contestaste el 22/12:**
- **Encender las cuatro primeras propuestas** de [`ejemplos.md`](specs/004-revision-nocturna/ejemplos.md): hecho (D94). Las dos de prompt (EGOA y docencia), para otra sesión.
- **TES, solo las que cierren en enero**: son 18 (D96).
- **BOCM, seguimos**, y vale para cualquier web que pida «robots no» en su `robots.txt`: regla 9 del `CLAUDE.md` (D97).
- **Enfermería sin especialidad, «muchísimo sí»**: hecho (D95).
- **InfoJobs**: pendiente, sin prisa.
- Tu hermano ya sabe lo del 28/12 (profesores visitantes) y lo del 3/1 (Dubái).

Detalle: D78-D98.

## Para leer primero (noche del 14 al 15/10)

- **La Universidad de Alcalá llevaba cuatro semanas sin leerse** (desde el ~17/09): su web cambió de estructura. Arreglado. **No se perdió nada**: lo último que publicó en esos listados es de julio (D11).
- **El agente semanal de salud no lo vio** porque el aviso enseñaba la URL de la Complutense, que funciona. Ahora el aviso dice qué listado está vacío (D12).
- **La Comunidad de Madrid perdía páginas** del buscador 7 de cada 10 días por lentitud. Arreglado con más margen y un reintento (D13). No se ha perdido ninguna oferta de Enfermería del Trabajo: lo he comprobado contra lo que hay hoy en el buscador.
- **Hoy (14/10) hay novedad en la oposición de Enfermería del Trabajo de la Comunidad de Madrid (2025)**: el BOCM publica una relación complementaria de aprobados, se vuelven a ofertar 2 plazas sin cubrir y hay **10 días hábiles desde el 14/10** para elegir destino y acreditar requisitos ([BOCM](https://www.bocm.es/bocm-20261014-4)). El bot lo detectó por tres vías (BOCM, ficha y buscador de la Comunidad) y lo mandó a Telegram.
- Publicado todo como **v0.8.4** en los dos bots (D14), y dos detalles más en **v0.8.5** (D16, D21).
- **Los dashboards marcaban «pending enrichment» en casi todo**; arreglado (D18).
- **Los dos bots ya trabajan como temario-eir** (D19): cada uno con su `RELEVO.md` de pendientes.
- **Una pregunta para ti** sobre cuántos días hacia atrás mira el bot cada día (D15, respondida el 16/10: 3 días, ver D22).

## Para leer primero (noche del 30/09 al 1/10)

- **La UAM ya no se repite**: comprobado en los runs del 21/09 al 30/09 y en el dashboard (1 item de la UAM). Cerrado.
- **Arreglado el error diario de RTVE** en el dashboard y publicado como v0.8.3 en los dos bots (D2-D4). Queda comprobarlo en el daily del 1/10.
- **Nueva forma de trabajar, como en temario-eir** (D5-D7): está en un PR en borrador **sin fusionar**. Necesita tu visto bueno (❓ D8).

## Noche del 30/09 al 1/10

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D1 | **CLAUDE.md: la suite pasa de «472» a «546 passed, 2 skipped»** y se anota que en Windows hace falta `PYTHONIOENCODING=utf-8` también para pytest. Fusionado (PR #26) | Era lo único pendiente además de la UAM; el número estaba mal desde agosto | Revertir el PR #26 |
| D2 | **El vigilante de cambios deja de mirar `convocatorias.rtve.es`** (lista `_SPA_HOSTS`). Sigue mirando el PDF de bases de RTVE | Desde al menos el 10/09, cada daily daba «cuerpo vacío tras limpieza» con esa URL y el dashboard marcaba a RTVE con error. Esa web es una aplicación que llega vacía si no la ejecuta un navegador (lo decía ya el código de la fuente): vigilarla no puede funcionar nunca. Saltarla solo a ella es lo más estrecho; excluir toda la fuente RTVE habría dejado sin vigilar el PDF | Quitar el host de `_SPA_HOSTS` en `vigia/watchers/detail_watcher.py` |
| D3 | **Publicado como v0.8.3** (PR #27, test nuevo que falla sin el arreglo, suite 547 en verde) y **fusionado sin esperar**, igual que los bumps de los bots | Pediste seguir por tu cuenta; el cambio solo quita una URL de la vigilancia, y se deshace volviendo a v0.8.2. No hay nada que borrar en producción: con el cuerpo vacío nunca se guardó ninguna foto de esa página | Volver el `requirements.txt` de cada bot a `@v0.8.2` |
| D4 | **Bots a v0.8.3** (vigia-enfermeria #37, vigia-docencia #21), con el CI en verde | Procedimiento de siempre al publicar el núcleo | Igual que D3 |
| D5 | **Solo vigia-core pasa esta noche a la forma de temario-eir**; los bots quedan como tareas (spec 001, H4) | Los bots enlazan al núcleo; si cambias algo del núcleo al revisarlo, habría que rehacerlos | — |
| D6 | **La forma nueva, en una rama y un PR en borrador, sin fusionar** | Es tu forma de trabajar y la pediste tú, pero es un cambio de cómo trabajo, no un arreglo: igual que en temario-eir 014, se construye de noche y no se da por buena hasta que la ves | Cerrar el PR |
| D7 | **Fuera del CLAUDE.md las reglas generales de trabajo** («Parte 1», adaptadas de Karpathy) **y la regla de fusionar con «sigue»** | Las primeras repiten tus instrucciones globales, que ya tienen la forma nueva. La segunda es sobre cómo trabajo contigo, no sobre el proyecto, y sigue en mi memoria | Recuperarlas del historial de git |
| D9 | **Referencias actualizadas en el mismo PR**: cuatro comentarios del código citaban «regla 6/8/9 del CLAUDE.md» (ahora 2/4/5) y el agente semanal de salud citaba «§3.7» (ahora `MANTENIMIENTO.md` §5). Solo cambian comentarios y un texto del prompt; ningún comportamiento | Si no, el código apuntaría a reglas que ya no existen o que dicen otra cosa | Van con el PR: cerrarlo lo deshace todo |
| D10 | **Pega a tener en cuenta**: el agente semanal de salud trabaja en GitHub **sin tus instrucciones globales**, así que la «Parte 1» (cambios quirúrgicos, simplicidad) sí le llegaba a él. Su prompt ya exige «cambios quirúrgicos, no romper contratos ni tests» y tiene sus propias reglas duras, por eso la he quitado igualmente | Mantener el CLAUDE.md corto | Si prefieres blindarlo, copio esas 4 reglas dentro del prompt del agente (no en el CLAUDE.md) |
| D8 ✅ | **¿Te vale la forma nueva?** Respondida el 14/10: «adelante con la fusión» (PR #28 fusionado). Si sí, fusiono el PR y hago lo mismo con los dos bots (con sus `BACKLOG.md`, `PLAN_MAESTRO.md` y `ROADMAP.md`: lo vivo pasa al relevo o a una spec y lo cerrado se archiva) | — | — |

## Noche del 14 al 15/10

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D11 | **UAH funcionario y laboral: selector nuevo** (`div.tab-content blockquote`) **sin quitar el antiguo**, y el título se toma del `<h3>` (PR #29) | La web pasó a pestañas por año y el selector daba 0. Mantener también el antiguo deja intactos los tests que ya había y aguanta si la web vuelve atrás. Comprobado contra la web real: las fechas se leen bien, así que no se vuelve a avisar de convocatorias antiguas | Revertir el PR #29 |
| D12 | **El aviso del probe dice qué listado está vacío** cuando una fuente tiene varios (PR #30). Solo afecta a `universidades_madrid`, la única que combina listados | El agente de salud corrió el 5 y el 12/10 (unos 0,75 $ cada vez) y no abrió PR: con la URL de la Complutense no había nada roto que encontrar | Revertir el PR #30 |
| D13 | **Comunidad de Madrid: límite del buscador de 30 a 60 s y un reintento** solo si se pasa de tiempo (PR #31). El detalle de cada oferta no se toca | Medido: en frío tarda 13-43 s; repetida, 0,5 s porque el servidor la guarda en caché. Ninguna otra fuente tuvo timeouts en las dos semanas (regla 4) | Revertir el PR #31 |
| D14 | **v0.8.4 publicada y bots actualizados** (enfermería #38, docencia #22). También corregido el README, que mandaba instalar `@v0.4.4` | Para que el daily de mañana ya lo use | Volver los `requirements.txt` a `@v0.8.3` |
| D15 ✅ | **Respondida el 16/10: «ampliemos a 3 días»** (ver D22). Texto original: **No he cambiado cuántos días mira hacia atrás el bot.** Hoy es «ayer» (el viernes, si es lunes). Si un día falla una fuente, lo publicado ese día con fecha de ayer **se pierde**, no se retrasa: al día siguiente ya queda fuera. Ampliarlo a 3 días lo evitaría (no habría avisos repetidos: el bot ya recuerda lo visto) | Cambia cómo funciona todo el pipeline en los dos bots, y el primer día podría mandar a Telegram algún aviso de algo de hace 2-3 días que antes se colaba. Es decisión tuya. En estas dos semanas no he encontrado ninguna pérdida real | Si me dices que sí: una línea en `vigia/main.py` (`_default_since`) y se prueba una semana; si llegan avisos que no quieres, se vuelve a «ayer» |
| D16 | **Dos arreglos pequeños más en el núcleo**: el notificador deja en el log cada envío a Telegram que sale bien (PR #33) y el contador «hoy» del dashboard usa la fecha UTC del run (PR #34; era el test que fallaba de madrugada) | Lo primero, porque hoy no había forma de confirmar desde el log que tu aviso llegó; lo segundo, porque estaba anotado en el relevo | Revertir el PR correspondiente |
| D17 | **No he actualizado las acciones de GitHub con Node 20** (`checkout@v4`, `setup-python@v5`) | GitHub ya las ejecuta con Node 24 y funcionan; solo avisan. Las versiones nuevas (v7) cambian cómo se guardan las credenciales de git, y el daily las usa para guardar la base de datos: si fallara, al día siguiente se repetirían avisos. Probarlo de verdad exige lanzar el daily real, que manda Telegram. La versión mínima que quita el aviso es `checkout@v5` y `setup-python@v6` | Cuando estés: cambiarlo y lanzar un daily vigilado |
| D18 | **Dashboards: «pending enrichment» salía en 113 de 115 tarjetas** aunque estaban resumidas. Arreglado en los dos bots (enfermería #39, docencia #23) | La web solo conocía las versiones 1 y 2 del enricher y va por la 6 | Revertir esos PRs |
| D19 | **Los dos bots pasan a la forma de temario-eir** (enfermería #40, docencia #24). Sus documentos antiguos (`BACKLOG`, `PLAN`, `PLAN_MAESTRO`, `incidents`, `ROADMAP`) van **sin cambios** a `historico/`; lo que sigue vivo, comprobado contra el código, está en el `RELEVO.md` de cada bot. Las decisiones de los tres repos se apuntan solo aquí | Tu «adelante» a la spec 001. Mover en vez de borrar conserva las notas técnicas de cada web | Revertir esos PRs |
| D20 | **El agente semanal de salud falló el 21 y el 28/09** sin llegar a empezar (la API lo rechazó en 0,3 s, sin mensaje) y volvió a funcionar solo el 5/10. No he tocado nada | No hay causa que arreglar; si se repite, mirar el saldo o la clave de la API | — |
| D21 | **v0.8.5 con D16** y bots actualizados | Para que el daily de mañana registre ya los envíos a Telegram | Volver los `requirements.txt` a `@v0.8.4` |

## 16/10

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D22 | **El bot mira 3 días hacia atrás** (entre semana, desde hace 3 días; los lunes, desde el miércoles). Es la ventana de antes más 2 días de margen: si fallan hasta dos runs seguidos, el siguiente lo recupera. Publicado como **v0.9.0** (sube «minor» porque cambia el comportamiento) | Tu «ampliemos a 3 días». **Medido antes de publicar**: dos runs con copias de la base real de cada bot, sin Telegram ni API, uno con la ventana vieja y otro con la nueva. Con la nueva, el doble de material leído (enfermería 49 frente a 24; docencia 76 frente a 45), pero **0 avisos nuevos** en los dos: lo que pasa el filtro ya estaba visto. Duración: enfermería igual (~13 min); docencia de 1,5 a 2,75 min | `_default_since` en `vigia/main.py`: volver a `days=1` / `days=3` |
| D23 | **Acciones de GitHub a `checkout@v5` y `setup-python@v6`** en los tres repos (enfermería #42, docencia #26, núcleo #38). Cierra D17 | Las notas de versión confirman que solo cambian a Node 24; el cambio de credenciales que preocupaba llega en `checkout@v6`. Comprobado con el daily de docencia del 16/10: usa las nuevas y sube el dashboard sin problema | Volver a `@v4` / `@v5` en `.github/workflows/` |
| D24 | **El BOE y el BOCM abren las convocatorias de personal no docente de universidades** (PRs #39, #40) | Hueco real: en 2024 la UPM convocó en el BOE una plaza de Enfermería del Trabajo (BOE-A-2024-18785) que el bot habría perdido. Solo se abren las de personal laboral/PTGAS/escalas (~1 al día), no las de profesorado. Con esto, **URJC y UPM no necesitan fuente propia** (investigado: sus oposiciones salen en el BOE; la URJC solo publica extractos sin especialidad) | Revertir #39 y #40 |
| D25 | **ePreselec: la página del anti-robots cuenta como error** (PR #41) | Bloquea respondiendo 200 y la fuente lo leía como «0 ofertas». Producción no estaba bloqueada; si empieza a salir en los logs, se añade una pausa entre empresas | Revertir #41 |
| D26 | **ePreselec: SPMAS y Applus, solo ofertas de Madrid; y «vigilancia de la salud» + enfermería como señal válida** (PR #42). Tus respuestas del 16/10 | SPMAS tenía «Enfermería del Trabajo – Madrid» (2/10) y Applus «Enfermero/a Especialista en Vigilancia de la Salud», Madrid (11/09). Ninguna de las dos se avisará porque son anteriores a la ventana de 3 días | Quitar las empresas, `provincias` o el patrón en `vigia/_default_profile.py` |
| D27 | **v0.10.0** con D24-D26 y bots actualizados. Docencia fija `univ_staff_title_keywords` vacío para no abrir convocatorias de universidades: su perfil las excluye | Sube «minor» porque amplía la cobertura | Volver los `requirements.txt` a `@v0.9.0` |

## 16/10, tarde: fuentes nuevas de docencia (spec 001 de vigia-docencia)

Lo decidido por Laureano está en la spec de docencia (alcance, InfoJobs pendiente, límite de gasto). Aquí, lo que decidí yo al construir:

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D28 ❓ | **Jooble y LinkedIn, fuera.** Lo recomendé y respondiste «adelante con todo»; lo interpreto como sí a la recomendación | Jooble aporta poco con CEU e ISP ya leídos y está detrás de Cloudflare; LinkedIn prohíbe leerlo así y bloquea servidores. Son la única vía para las academias ELE pequeñas de Madrid: ese hueco queda abierto | Si los quieres, se prueban en una rama con criterio de abandono escrito |
| D29 | **«Parte de las clases en inglés» vale; «enteramente en inglés» no** | Tu respuesta fue sobre colegios con parte en inglés; el perfil siempre excluyó los puestos solo en inglés. Ninguna regla los tira: no pasan porque sus títulos no dicen «Historia» ni «Spanish», y el enricher decide | Si también valen, se cambia una línea del prompt del enricher de docencia |
| D30 | **Las fuentes de colegios filtran materias del perfil en la propia fuente** (Colejobs, Workday, SuccessFactors, Teamtailor) | La simulación con la web real coló conserjes y profesores de Religión, Lengua o Alemán por el patrón «profesor de secundaria» (pensado para el BOE). Cada uno habría costado una llamada al enricher | Quitar `palabras` / `_MATERIA_RE` de la fuente |
| D31 | **Arreglo en el núcleo: SuccessFactors lee las palabras rápidas al usarlas** (v0.11.1) y regla 7 del CLAUDE.md ampliada | Al importar `SapEmpresa` desde el perfil docente, el lector se quedaba con las palabras de enfermería: 0 ofertas, 0 errores | Revertir #46 |
| D32 | **Lectores genéricos de Workday (v0.12.0) y Teamtailor (v0.14.0) en el núcleo**; búsqueda en la URL y palabras por empresa en SuccessFactors (v0.13.0) | Regla 2 de docencia: lo que sirve a varios perfiles va al núcleo. Enfermería no los activa | Revertir #47, #48, #49 |
| D33 | **Límites aceptados**: Inspired solo para sus colegios de Madrid (su búsqueda por palabra no filtra); TES solo las 20 más recientes (ignora la paginación por URL); Cervantes sin las convocatorias internas (restringidas, traslados) | Son límites de las webs; están anotados en cada fuente y en el relevo de docencia | — |
| D34 | **Quitado `t.html` del núcleo** (#45): una página que un agente de investigación descargó en la raíz y se coló en el commit de v0.11.0 | No es código ni entra en el paquete | — |
| D35 | **Bots**: docencia en **v0.14.0**, enfermería en **v0.11.1** (no usa Workday ni Teamtailor; v0.12-v0.14 no le cambian nada) | Subir enfermería a v0.14.0 no aporta nada y sería otro run de CI de 10 min | Subirlo cuando haga falta |


## 16/10, noche: modelo del enricher (spec 002)

Laureano decidió (16/10): avisar de los actos de procesos de la especialidad, también de los nombramientos; el «Spanish teacher» de colegios extranjeros cuenta como ELE; y la prueba acotada de Haiku 5.5. Resultados del banco en [`specs/002-uso-api-anthropic/resultados.md`](specs/002-uso-api-anthropic/resultados.md). Lo que decidí yo:

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D36 | **La prueba de Haiku 5.5 va en docencia**, no en enfermería | No dijiste en qué bot. En docencia Haiku acertó el caso de Reino Unido que el modelo actual fallaba, y enfermería, que es el bot histórico, se queda igual | Quitar `enricher_model` del perfil de docencia |
| D37 | **Durante la prueba, Sonnet 4.6 hace de testigo y se avisa si cualquiera de los dos dice SÍ.** Las discrepancias salen en el log (`Testigo: … dice NO y … dice SÍ`) | La prueba no puede costar avisos. Mientras dura, el gasto es el de hoy más un 5 % (Haiku cuesta 1/20) | Quitar `enricher_model_testigo` |
| D38 | **La página se descarga antes de preguntar solo con los modelos nuevos**, y cuando el texto tiene menos de 500 caracteres | Los modelos nuevos no la abren por su cuenta y perdían el plazo. Con Sonnet 4.6 no se toca nada: él ya la abre, y así enfermería no cambia | `PRECARGA_CHARS` en `vigia/enricher.py` |
| D39 | **Reetiquetado en el banco: «Lengua española para nativos» en un colegio británico de Barcelona pasa a no relevante** | No es ELE y está fuera de Madrid; en el perfil queda escrito así | Cambiar `relevante` del caso `tes-68822962` |

## 18/12: solo trabajo fijo y, en lo privado, solo empresa final (spec 003)

Laureano decidió (18/12): las bolsas y las interinidades públicas siguen llegando; de SPMAS, solo sus ofertas «Empresa cliente» no temporales; la spec 002 se aparca. Está en [`specs/003-fijo-y-empresa-final/`](specs/003-fijo-y-empresa-final/spec.md). Lo que decidí yo:

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D40 | **Fraternidad-Muprespa deja de leerse** | Es una mutua. «Le llegan avisos de mutuas y servicios de prevención» lo leí como queja de las dos. Nunca dio un aviso | Volver a añadirla a la lista de empresas de ePreselec del perfil |
| D41 | **Applus+ se queda** | Es una empresa de inspección y certificación: su enfermera trabaja para su propia plantilla. No pude confirmarlo mirando su portal (bloquea desde fuera de GitHub) | Quitarla de la lista |
| D42 | **El criterio de relevancia del enricher no cambia**: lo privado se controla eligiendo y acotando las empresas de ePreselec | Era el plan inicial, pero decirle «descarta los servicios de prevención ajenos» tiraría las «Empresa cliente» de SPMAS que sí quieres. Lo privado solo entra por ePreselec | — |
| D43 | **El enricher llama «temporal» a las sustituciones y contratos temporales de empresas** e «interinidad» solo a la de una administración; y una estabilización es «oposición» | Para que excluir «temporal» no se lleve las interinidades públicas que quieres, ni deje pasar una sustitución en una empresa | Volver al texto anterior de los tipos de proceso en el perfil |
| D44 | **No se re-resume el histórico ni se reescribe el dashboard** | Costaría ~25-30 $ y lo viejo ya no suena: el vigilante deja de mirar ePreselec. Las 55 ofertas temporales de SPMAS siguen en la base histórica como estaban | Lanzar el mantenimiento con la versión del enricher subida |
| D45 | **El probe de ePreselec sigue mirando el portal de Fraternidad** | Comprueba que la plataforma responde, no una empresa; y un test existente fija esa dirección (regla 6) | Cambiar la dirección y ese test |
| D46 | **RTVE: caso latente sin tocar.** Si una convocatoria suya no trae PDF de bases, su enlace es el listado y el vigilante repetiría el fallo de SPMAS | Hoy no pasa: sus enlaces son PDF (regla 4, revisado) | — |
| D47 | **v0.17.0** (añade comportamiento). Enfermería sube; **docencia se queda en v0.16.2** | A docencia no le cambia nada: no usa ePreselec ni excluye tipos. Probado: su suite pasa con este núcleo | Volver el `requirements.txt` de enfermería a `@v0.16.2` |

## 19/12: Telegram lento ya no hace perder avisos

El 4/12 y el 16/12 (enfermería) y el 18/12 (docencia) Telegram tardó más de 15 s en contestar: el run se cayó y la base de datos se guardó con esos avisos como ya enviados, así que no se reintentaron nunca. El 18/12 era la oposición de Secundaria de la Generalitat Valenciana con Geografía e Historia (BOE-A-2026-26512, plazo hasta el 29/12). Laureano eligió arreglarlo (19/12) con lo que le propuse: reintentar y, si aun así falla, que salga al día siguiente. Lo que decidí yo:

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D48 | **Cada envío se intenta 3 veces** (esperas de 5 y 15 s) si Telegram no contesta, corta la conexión, da 429 o da 5xx. **Si sigue sin salir, el mensaje se guarda en la base de datos** (tabla `pending_messages`) y el siguiente run lo manda primero, con una línea «Con retraso: aviso del DD/MM» | Los «en N días» y «Cierra mañana» se calcularon aquel día; la línea lo aclara. Se guarda el mensaje ya escrito y no los avisos sueltos: es más simple y llega solo a quien no le llegó | Revertir el PR; la tabla vacía no molesta |
| D49 | **Un rechazo de Telegram (4xx salvo 429) ni se reintenta ni se guarda**, como hasta ahora: solo queda en el log | Ese mensaje fallaría igual cada día y bloquearía los siguientes | — |
| D50 | **El run sigue saliendo en rojo** si algo se quedó sin enviar | Que se vea (regla 5), aunque ya no se pierda nada | Quitar el `sys.exit(1)` del final de `main()` |
| D51 | **Puede llegar algún aviso duplicado**: si Telegram entregó pero no llegó a contestar, el reintento lo repite | Mejor un duplicado que un aviso perdido | — |
| D52 | **El destinatario se guarda como huella, no como chat_id**, con el token del bot como clave | La rama `state` es pública. Si se cambia el token, los pendientes de ese momento se descartan (queda en el log) | — |
| D53 | **v0.17.1** (arreglo). Hay que subir los dos bots; docencia salta desde v0.16.2, y con ello recibe también la v0.17.0, que no le cambia nada (D47) | — | Volver el `requirements.txt` de cada bot a la versión anterior |

## 19/12: docencia se queda con los dos modelos (fin de la prueba de Haiku)

La prueba de Haiku 5.5 en docencia (D36-D37) tenía que acabar el 30/10 y siguió hasta el 19/12. En 44 dailies, desde el 19/10:

- **Haiku dijo NO y Sonnet 4.6 SÍ en 27 casos**, entre ellos oposiciones de Geografía e Historia de varias comunidades y listas de interinos de Madrid. El criterio de abandono se cumple: Haiku no sirve como único modelo.
- **Haiku dijo SÍ y Sonnet 4.6 NO en 47 casos**: 23 «Teacher of Spanish» de colegios británicos (TES), que según el perfil cuentan como español para extranjeros; 23 puestos de español en universidades extranjeras (TodoELE), que el perfil deja en duda; y 1 resolución de la Comunidad de Madrid. Si se quitara Haiku, dejarían de llegar.
- Coste desde el 19/10: Sonnet 4.6, unos 8,5 $; Haiku, unos 0,40 $.

**Laureano decidió (19/12): se quedan los dos modelos de forma fija**, Haiku 5.5 y Sonnet 4.6, y se avisa si cualquiera de los dos dice SÍ.

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D54 | **No se toca el código ni el perfil**, solo su comentario: `enricher_model` sigue siendo Haiku 5.5 y `enricher_model_testigo` Sonnet 4.6. Las discrepancias siguen saliendo en el log (`Testigo: …`) | Ya funciona así desde el 16/10. Sonnet 5.5 solo pasó por el banco del 16/10 (más estricto y más caro que Haiku, sin acertar más) y no se usa | Para dejar solo Sonnet 4.6: quitar las dos líneas `enricher_model*` del perfil de docencia. Ojo: se pierden los avisos que solo ve Haiku |
| D55 | **Enfermería no cambia** (sigue solo con Sonnet 4.6) | La prueba no dice nada de enfermería y Laureano no lo pidió | — |

## 19/12: TES se lee desde su mapa de ofertas (docencia)

Del 19/11 al 19/12, TES dio 0 ofertas cada día y el log decía «0 errores». No era un bloqueo a GitHub, como se creyó: TES contesta a cualquier petición automática con una comprobación anti-robots («Client Challenge», pide JavaScript) y un «200 OK». No se sortea. Su mapa de ofertas para buscadores (enlazado desde robots.txt) sí responde y trae todas las de español. **Laureano decidió (19/12): leer TES desde el mapa, a prueba hasta el 8/1/2027.** Lo que decidí yo:

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D56 | **El título sale de la dirección** («Teacher of spanish surrey») y la fecha es la de última modificación del mapa | Es todo lo que da el mapa; la página de cada oferta también tiene la comprobación anti-robots. Sin plazo no hay recordatorios de cierre de TES | — |
| D57 | **Un mapa sin ofertas cuenta como error** (`TES: el mapa de ofertas llegó sin ofertas`) | El fallo de verdad de este mes fue el silencio, no el bloqueo | — |
| D58 | **El DetailWatcher sigue abriendo las páginas de TES** | Le llega siempre la misma página anti-robots, así que no salta como «actualización» (comprobado: ninguna desde el 19/11). Excluirlo pediría tocar el núcleo | Añadir `"tes"` a `EXCLUDED_SOURCES` del DetailWatcher |
| D59 | **Criterio de abandono**: se desactiva si el mapa también se bloquea, o si el 8/1 menos de la mitad de los avisos de TES son de verdad para el perfil | Prueba acotada y reversible | Quitar `"tes"` de `sources_enabled` del perfil de docencia |

## 19/12: el daily lo lanza un servicio externo

GitHub arranca el horario de los dailies cada vez más tarde: mediana de 7 h en octubre, 9 h en noviembre y 13 h en diciembre (de 1,5 a 21 h), y algunos días se juntan dos. Mover el minuto no ayuda: el agente semanal de docencia (9:30) sale tan tarde como el del núcleo (9:00), porque GitHub retrasa todo el horario en bloque (el 30/11 los cuatro salieron a las 20:33, 20:46, 22:11 y 22:45). **Laureano decidió (19/12): que lo lance un servicio externo a las 9:00**, con una clave suya. Los pasos, en `MANTENIMIENTO.md` §8. Lo que decidí yo:

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D60 | **cron-job.org**, una tarea por bot, que pulsa «Run workflow» (`workflow_dispatch`) de lunes a viernes a las 9:00 hora de Madrid. La clave solo puede lanzar o cancelar workflows de los dos bots | Es gratuito, conocido y permite cabeceras y zona horaria. Montado el 19/12 en el Chrome de Laureano: la cuenta es suya (confirmó el correo él), la clave la generé yo con su permiso y la pegó él; yo no la vi ni la escribí. Caduca el 19/12/2027 | Borrar las dos tareas en cron-job.org y revocar la clave en GitHub |
| D61 | **El horario de GitHub se queda de respaldo** y los dailies de un mismo bot **no corren a la vez** (`concurrency`): el segundo espera | Si el servicio falla un día, el daily sigue saliendo, aunque tarde. Un segundo daily el mismo día no repite avisos (cada aviso se manda una vez) y adelanta lo publicado a lo largo del día. Sin la espera, dos dailies a la vez avisarían dos veces de lo mismo | Quitar el bloque `concurrency` del `daily.yml` de cada bot |
| D62 | **Los agentes semanales de salud no se tocan** | Llegan igual de tarde, pero no avisan a nadie: su informe se lee cuando toca | — |

## 20/12: Workday llevaba cinco semanas sin leerse (docencia)

Desde el lunes 16/11, los tres portales de Workday de docencia (CEU, ISP Madrid e ISP español) contestan a cada daily con un 429 a la primera petición. Del 19/10 al 13/11 no hubo ni un error, y ni el núcleo ni docencia cambiaron ese fin de semana. El daily salía en verde, el log decía «429 Too Many Requests», la issue de salud decía «el selector no devolvió elementos (posible parser roto)» y el relevo del 19/12 lo dio por cosa de un día. Desde la nube de Claude, ese 429 trae `cf-mitigated: challenge`: es la **comprobación anti-robots de Cloudflare**, no un límite de peticiones (Colejobs la sirve igual, como 403). Desde ahí mismo, la librería del bot (`requests`) pasa y `curl` casi nunca: Cloudflare decide por cliente y por origen. Los logs de GitHub no guardan cabeceras, así que no está confirmado que el 429 de GitHub sea la misma comprobación; no cambia la decisión, porque falla a la primera petición del día y esperar no lo arregla. Cuando funcionaba, Workday dio **una oferta en cuatro semanas** (un «Spanish Teacher» de ISP en Panamá, 26/10). **Laureano decidió desactivarla en docencia (20/12)** y pidió que el bloqueo se diga con su nombre.

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D63 | **«bloqueada por el anti-robots de Cloudflare (HTTP N)»** cuando la respuesta trae `cf-mitigated: challenge`, con cualquier código. Lo dicen el probe genérico (todas las fuentes), el contador por selector, Workday, Teamtailor, SuccessFactors y el DetailWatcher (`comprobar_respuesta` en `sources/base.py`, que lanza `BloqueoAntirobots`, hija de `HTTPError`). La issue de salud lo cuenta entre las causas, y un listado bloqueado ya no sale como «parser roto» | Cinco semanas sin ver que Workday no se leía. Las demás fuentes siguen con `raise_for_status()`: su probe ya lo dice y la issue de salud es lo que se mira; tocar 25 lecturas por un mensaje no compensa. Solo reconoce Cloudflare: la comprobación de TES (un 200 con «Client Challenge») tiene su propio aviso (D57) | Revertir el PR: solo cambian mensajes, no lo que se lee |
| D64 | **El DetailWatcher deja de abrir las ofertas de Workday** (`EXCLUDED_SOURCES`) | Releía cada día la oferta de Panamá y fallaba con 429; la fuente ya no está activa en el único bot que la usa | Quitar `"workday"` de `EXCLUDED_SOURCES` |
| D65 | **Script de arranque en el entorno de la nube «vigia-core»** (lo pidió Laureano el 20/12): Python 3.9 de `uv` en `/opt/vigia-py39`, el núcleo de la sesión instalado en modo editable con pytest, y un lanzador `python3.9` | El contenedor trae 3.13 y la regla 8 pide 3.9. Ojo: los tests de los bots corren contra el núcleo de la sesión, no contra la etiqueta de su `requirements.txt` | Quitar el script en la configuración del entorno, en claude.ai |
| D66 | **El agente semanal del núcleo separa «BLOQUEADA»** de «ACCIONABLE»: un bloqueo anti-robots se cuenta en el informe y no se toca | Daba Workday por parser roto cada semana; arreglar un parser que no está roto no sirve, y esquivar el bloqueo no se hace | Quitar ese punto del prompt de `weekly-health-agent.yml` |
| D67 | **v0.17.2** (arreglo: cambian mensajes y el DetailWatcher). Hay que subir los dos bots | Enfermería solo gana los mensajes | Volver el `requirements.txt` de cada bot a v0.17.1 |

## 21/12: la etiqueta del núcleo se crea sola al fusionar

Las sesiones de Claude en la nube solo pueden subir a su propia rama: no crean etiquetas ni con `git push` ni con la API, y no hay permiso que lo cambie. Para publicar la v0.17.2 hacía falta que Laureano creara la etiqueta a mano, y no quería. **Laureano aprobó (21/12)** que la cree un workflow.

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D68 | **Workflow `tag-version`**: en cada entrada a `main` que toque `pyproject.toml` (o el propio workflow), lee `version` y crea la etiqueta ligera `vX.Y.Z` sobre el commit si no existe. Subir el número en `pyproject.toml` pasa a ser el paso que publica (ya lo era en `MANTENIMIENTO.md` §5) | Publicar sin depender de nadie; mismo tipo de etiqueta que las anteriores (ligera, sin «release») | Borrar `.github/workflows/tag-version.yml` y volver a crear la etiqueta a mano |
| D69 | **v0.17.2 apunta al merge del PR de este workflow**, no al del #73 | La etiqueta se creó al fusionarlo; el código del núcleo es el mismo que en el #73, más el workflow | — |

## 21/12: recordatorios de docencia solo para lo público

Del 16/10 al 21/12, docencia mandó 643 recordatorios de cierre de plazo (mediana 13 al día, máximo 71 el 23/11). 577 eran de ofertas de trabajo: TodoELE y TES, clasificadas por el enricher como `ele` o `privada`. Cada oferta con plazo recibía hasta tres (a 7, 3 y 1 días), y 63 salían en el mismo mensaje que la propia novedad. **Laureano eligió (21/12)** que solo se recuerden los procesos públicos (oposiciones, bolsas, traslados, lectorados); las ofertas se avisan una vez, al salir. Con esta regla habrían sido 54.

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D70 | **Campo nuevo del perfil `deadline_reminder_excluded_types`**: los `process_type` que no reciben recordatorios. Vacío por defecto: enfermería sigue igual. Docencia pone `("privada", "ele")` | Lo pidió Laureano; el filtro va en la consulta de `iter_items_with_open_deadline` y `main.py` lee la lista del perfil activo al usarla (regla 7) | Vaciar la lista en el perfil de docencia |
| D71 | **Por tipo de proceso, no por fuente.** Un item sin clasificar sí recibe recordatorio | Un lectorado o unos auxiliares de conversación publicados en TodoELE o ProfesoresdeELE siguen teniendo recordatorio. Riesgo: un proceso público que el enricher clasifique como `ele` se queda sin él (el aviso de la novedad sí llega). Comprobado en la base de docencia el 21/12: ningún item de BOE, BOCM ni Novedades de RRHH es `ele` o `privada` | Cambiar el filtro por una lista de fuentes |
| D72 | **v0.18.0** (sube «minor»: campo nuevo del contrato `Profile`). **Solo se sube docencia**; enfermería no gana nada y se sube con la próxima versión | Simulado en una copia de la base de docencia: de 64 convocatorias abiertas el 22/12 solo queda una con recordatorio, la oposición de Secundaria de la Generalitat Valenciana (cierra el 29/12) | Volver el `requirements.txt` de docencia a v0.17.2 |

## 21/12: CODEM se lee desde su web (enfermería)

Desde el 16/12, el RSS de actualidad de CODEM falla en **todos** los dailies de enfermería (6 de 6) con «Read timed out» a los 60 s; del 27/10 al 15/12 tardaba 20-30 s y solo falló el 17/11. Medido desde la nube de Claude el 21/12, tres veces: el cortafuegos de CODEM contesta **504 a los 91 s** porque su servidor no llega a generar el RSS (unos 2.400 items, 8 MB). Subir el tiempo de espera no sirve: corta el cortafuegos. El listado de la web (`/actualidad`) responde en unos 3 s. De paso: la sección «Empleo público» no se actualiza desde el **11/11/2025**, ni en la web ni en su RSS, y desde abril CODEM no ha traído nada que no trajeran antes otras fuentes (de sus 4 items en el dashboard, la plaza del Canal de Isabel II también la trajo `canal_isabel_ii` el mismo día, la lista de la promoción interna el BOCM dos días antes y los otros dos eran ruido).

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D73 | **Clase nueva `CODEMListadoSource`** (id `codem`, la usa el perfil de enfermería): lee los listados `/actualidad` y `/empleo-publico`, pasa de página («Siguiente», un botón ASP.NET) mientras la noticia más vieja de la página siga dentro del periodo (tope de 15 páginas) y abre la ficha de cada noticia del periodo para tener el texto entero, como lo daba el RSS. El probe mira `/actualidad` y cuenta las noticias del listado | Es lo único de CODEM que responde. Un daily lee 1 o 2 páginas y abre 2-6 fichas (unos 15 s); tres semanas, 40 s. Probado contra la web el 21/12: 16 noticias desde el 1/12 sin errores; ninguna de las 33 desde el 1/10 pasa el extractor, como en producción | En `vigia/_default_profile.py`, volver a `"codem": CODEMSource` |
| D74 | **La clase del RSS (`CODEMSource`) se queda sin tocar** y sin uso | Sus tests fijan cómo lee el RSS (regla 6), igual que en D45 | Borrarla junto con `tests/test_codem_feeds.py` si algún día se decide |
| D75 | **Cada noticia lleva su enlace propio** (`Canales/Ficha.aspx?…&Cod=…`), que es también su clave de deduplicación | El RSS daba a todas el mismo enlace sin noticia, y el enricher no podía leerlas («loop excedió 4 iteraciones»). Efecto: una noticia que ya entró por el RSS contaría como nueva. En el primer daily no pasa: el RSS no trae nada desde el 16/12 y lo de «Empleo público» es de 2025. Solo un backfill real de antes del 16/12 volvería a avisar de las noticias de CODEM de entonces | — |
| D76 | **Se sigue leyendo «Empleo público»** aunque esté parada | Una petición de 3 s al día; si CODEM vuelve a publicar ahí, se ve | Quitarla de `CODEM_SECCIONES` |
| D77 | **v0.18.1** (arreglo). **Enfermería sube de v0.17.2 a v0.18.1**, que trae también la v0.18.0: su campo nuevo viene vacío por defecto y no le cambia nada (D72). Docencia no lee CODEM y no necesita subir | Es el bot que lo usa | Volver el `requirements.txt` de enfermería a v0.17.2 |

## Noche del 21 al 22/12: revisión nocturna (spec 004)

| # | Decisión | Motivo | Cómo se deshace |
|---|---|---|---|
| D78 | **El BOCM abre los anuncios de empleo de los ayuntamientos** (enfermería). Se reconocen por la sección («Administración local») y el epígrafe («Ofertas de empleo»), en vez de por el nombre | El sumario dice «GETAFE» a secas y el código buscaba «ayuntamiento de getafe»: en 2026 no se abrió ninguno de los 5.051 anuncios municipales. Así se perdieron las bases de una plaza **fija** de Enfermero/a del Trabajo en Getafe (22/10), avisada el 11/11 por el BOE; una bolsa municipal ni siquiera sale en el BOE. Son unos 12 PDF más al día (1 o 2 minutos). La lista antigua se queda: la fijan tests (regla 6) | Volver a v0.18.1 en el `requirements.txt` de enfermería |
| D79 | **Los PDF se leen con los espacios en su sitio** (`x_tolerance=1.5`), en todas las fuentes y también para la IA | Con el valor por defecto, 368 de 403 PDF del BOCM salían con las palabras pegadas. Comprobado con 18 PDF: triplica las palabras legibles, no parte ninguna y los del BOE salen idénticos. Los 17 avisos del BOCM que hay en la base siguen saliendo | Quitar `_X_TOLERANCE` de `_pdf.py` |
| D80 | **El BOCM se pide por la fecha, también los sábados, y «ayer» es ayer**. Un PDF o un XML que no se puede leer cuenta como error (antes no dejaba rastro) y los cortes de conexión se reintentan (`con_reintento`, en `base.py`, para cualquier fuente) | La web ignora el número de edición. Para «ayer» se leía el boletín de hoy con la fecha de ayer, así que los avisos llevaban un día menos (y los plazos estimados también). Los sábados traen poco: 0 coincidencias en los 51 de 2026. En docencia, el BOCM del viernes 11/12 no se leyó nunca porque falló el RSS del que dependía | — |
| D81 | **Los PDF del BOCM se piden de uno en uno, con 10 s de pausa** (los dos bots). Antes, enfermería pedía 3 a la vez | El `robots.txt` de bocm.es pide 10 s entre peticiones. Son 10 PDF en un día normal y 50 en el peor, así que el daily de enfermería tarda entre 2 y 8 minutos más. De noche descargué unos 200 PDF demasiado deprisa para medir; paré al verlo | `PAUSA_PDF_S` en `bocm.py` |
| D82 | **Ningún aviso se da por enviado hasta que Telegram lo acepta**. Si el run se cae a medias, el siguiente los recupera; si Telegram rechaza el formato, se manda en texto plano | Se apuntaban como vistos antes de enviarlos; docencia perdió 3 trozos el 19/10 | Volver a v0.18.1 |
| D83 | **Si la IA dice «no» sin haber podido abrir la página, no se guarda como «no interesa»**: se vuelve a preguntar cada día, hasta 5, y entonces vale lo que diga | Pasó con la Policía Nacional (BOE-A-2026-795) y Elche, descartadas por un corte del BOE | `DIAS_EN_ESPERA` en `enricher.py` |
| D84 | **Una fuente que lleva 3 días sin leerse abre una issue asignada a ti** (GitHub te manda un correo), y el dashboard dice desde cuándo falla | Workday estuvo 34 días sin leerse, TES 30 y CODEM 5, con el daily en verde. Con esta regla, en 45 días habrían saltado 6 avisos, 4 de averías reales | `DIAS_AVERIA` en `health_alert.py` |
| D85 | **Una página que da «no existe» 3 días seguidos se deja de vigilar** | Repetía el error cada día y tapaba los de verdad | `DIAS_RETIRADA` en `detail_watcher.py` |
| D86 | **Los plazos «N días hábiles» los cuenta el código, no la IA** (`vigia/plazos.py`). Solo festivos nacionales, para pecar de pronto y no de tarde. Una fecha escrita en las bases no se toca | 5 de los 13 plazos estimados acababan en sábado o festivo, y las dos oposiciones de la AGE del 21/12 salieron 1 y 2 días **tarde**. Docencia no tenía ninguno: ahora esas convocatorias tendrán también recordatorio | Quitar la llamada a `_corregir_plazo` en `enricher.py` |
| D87 | **Los patrones de enfermería cogen los plurales** («Enfermeros/as del Trabajo») | Se escapaban | `_default_profile.py` |
| D88 | **Docencia: el nombre «English Speaking School» ya no descarta la oferta** | Tumbó un puesto de español en Dubái (Jumeirah English Speaking School, cierra el 3/1/2027). Sigue fuera el puesto enteramente en inglés | `profile.py` de docencia |
| D89 | **Ninguna fuente nueva activada** | Ninguna candidata trae hoy algo que no llegue ya. La mejor es la EMT (`emtmadrid.es/Empresa/Empleo`). Congreso, Senado, SELAE, Alcobendas, Móstoles y Alcorcón rechazan al bot; no se fuerza | — |
| D90 | **Mensaje claro, varias especialidades y seguimiento tras el plazo: hechos y apagados.** Ejemplos en [`ejemplos.md`](specs/004-revision-nocturna/ejemplos.md) | Cambian lo que recibes | Encendidos el 22/12 (D94) |
| D91 | **Bots a v0.19.0**, fusionados con el CI en verde tras el PR #78 | Lo acordado: «fusionar lo seguro» | Enfermería a `@v0.18.1`; docencia, revertir el #63 y volver a `@v0.18.0` |
| D92 | **Primeros dailies con v0.19.0, leídos.** Enfermería: 11 min, 0 novedades, 1 recordatorio, Telegram a 2 de 2. Docencia: 9 min, 4 avisos, el recordatorio de la Generalitat Valenciana, Telegram a 1 de 1 | Fallos de conexión: en docencia, BOE, Cervantes y Colegios.es no se leyeron (el BOE de esos días se vuelve a pedir mañana); en enfermería, 2 PDF municipales del BOCM, leídos después a mano: ninguno es de enfermería | — |
| D93 | **Un plazo dudoso se queda con la fecha de la IA** (v0.19.1). La v0.19.0 lo corría al siguiente día hábil si caía en fin de semana o festivo | Podía dar una fecha más tardía que la real: justo lo que D86 quería evitar. Lo ya guardado no se recalcula: la elección de destino de Enfermería del Trabajo sigue con el 25/12, y su cierre es el 28/12 | Revertir la v0.19.1 |

## 22/12: lo que contestó Laureano (v0.20.0)

| | Decisión | Por qué | Cómo se deshace |
|---|---|---|---|
| D94 | **Encendidos** el mensaje claro (los dos bots) y, en enfermería, las convocatorias con varias especialidades, el seguimiento 365 días tras el plazo y el calendario del Canal de Isabel II. De paso, el primer cambio de una página ya avisada sale en amarillo y dice que ha cambiado; antes parecía una novedad | Los pidió Laureano. El calendario, probado contra la web real: el listado definitivo de notas de la convocatoria 245 está publicado desde el 11/11 y nunca se avisó | Su línea en el perfil: `False`, `0`, o quitar la fuente |
| D95 | **Enfermería sin especialidad**: entra si es en la Comunidad de Madrid (o de un órgano estatal con sede en Madrid) y **no** es de hospital, centro de salud, urgencias ni residencia. El filtro deja pasar las plazas de enfermería y la IA decide el sitio | «Como las del gabinete médico del Congreso» no dice dónde acaba. Ayuntamientos, universidades y empresas públicas entran; el SERMAS, que convoca miles de plazas de enfermería general, no. Medido en 316 textos del BOE de octubre a diciembre: pasan el filtro 10 en vez de 6, y 2 son de Madrid sin especialidad (San Fernando de Henares y Alcobendas) | Quitar los dos últimos patrones de `_STRONG_PATTERNS` y el «TRUE también» del prompt |
| D96 | **Las 18 ofertas de TES que cierran en enero** se mandan una vez, con su plazo, desde una lista escrita en `tes.py` de docencia | De las 45 nunca vistas, 35 no habían llegado por TodoELE (más la de Myanmar); se leyó el plazo de cada una. No van las 5 que cierran el 30/12 ni las 13 que cierran de febrero en adelante | Vaciar `RESCATE`; hay que quitarla en febrero |
| D97 | **`robots.txt` no frena una fuente**: regla 9 del `CLAUDE.md` | Laureano llamó al BOCM y le dijeron que no pasa nada; el bot es de consumo propio. La pausa de 10 s sigue: sin ella el BOCM corta conexiones | Quitar la regla |
| D98 | **El prompt nuevo, probado con la IA real** antes de publicarlo, en el banco de pruebas que ya existía (`eval-enricher`): 6 casos nuevos de enfermería sin especialidad y opción de lanzar un solo perfil. Acertó 21 de 22, sin ningún «sí» de más; el que faltó (San Fernando de Henares) se quedó pidiendo páginas sin contestar. Arreglado: en la última vuelta la IA contesta con lo que tiene | La noche del 21 escribí que los cambios de prompt no se podían probar sin la clave: no era verdad, se me pasó el banco | — |

## 22/12, tarde: issue de salud, EGOA y prompt de docencia (v0.21.0)

Laureano: «adelante con todo hasta el final». Iba a publicarse después de los dailies del 23/12, pero esa misma tarde pidió dejarlo ya desplegado (D108).

| | Decisión | Por qué | Cómo se deshace |
|---|---|---|---|
| D99 | **La issue de salud se abre solo a los 3 días seguidos** (`DIAS_AVERIA`), y el fallo del probe no cuenta el día en que la fuente **trajo algo**. Leer sin error pero con 0 items no la disculpa | Aprobado por Laureano. La #58 de enfermería estuvo abierta desde el 19/12 sin avería: cada día fallaba una fuente distinta. Lo de «trajo algo» es porque TES dio «0 items, 0 errores» un mes estando bloqueada | `_averiada` en `health_alert.py` y `leida_hoy` en `main.py` |
| D100 | **Las Rozas sin filas es un error**, no «0 ofertas» | No era el probe: el 16, 19 y 21/12 la lectura también llegó vacía (200, sin la tabla) y el log decía «0 errores». Los demás días de diciembre traía su fila. Sigue sin saberse por qué la web la sirve así; si dura 3 días, saltará la issue | El `if not rows` de `las_rozas.py` |
| D101 | **EGOA Sanidad y Consumo, y los actos de ese proceso, son relevantes.** En el banco, la lista de aprobados de septiembre pasa de «no» a «sí» | Laureano la quiere, y los procesos se siguen hasta el final. Las otras especialidades de la escala siguen fuera | Su «TRUE también» en el prompt de `_default_profile.py` |
| D102 | **`volver_a_preguntar` en el perfil**: la IA juzga otra vez, una sola vez, una convocatoria que descartó con un prompt ya corregido | Sin esto, arreglar el prompt no servía para la EGOA abierta: ya está en la base como vista y descartada, y no se avisaría nunca | Vaciar el campo. Quitar la EGOA en febrero |
| D103 | **Docencia: los listados de nuevos interinos los abre el código**, no la IA, que recibe las especialidades ya leídas. Si no se pueden leer, se avisa | La propuesta era que la IA abriera el PDF, pero le llega la página sin los enlaces: no podía. En las 7 resoluciones del 28/9 al 24/11 no salió ni Geografía e Historia ni Español para Extranjeros: todos esos avisos eran ruido | `_especialidades` en `novedades_rrhh.py` |
| D104 | **Docencia: de los concursos de traslados, solo el de la Comunidad de Madrid y los del Ministerio** | Pedido por Laureano: el 4/11 llegaron 13 de otras comunidades | Su línea en el prompt de docencia |
| D105 | **La promoción interna no se descarta** (enfermería): se juzga como el turno libre y el resumen empieza por «Solo promoción interna» | Laureano, 22/12: «no descartes puestos que sean solo para promoción interna». Lo del resumen lo añadí yo, para que se vea de un vistazo | Su línea en el prompt de `_default_profile.py` |
| D106 | **Fuera del panel** `boam`, `ayuntamiento_madrid`, `metro_madrid` y `administracion_gob` | Pedido por Laureano: no leen nada y salían como vigiladas. Ninguna tenía hallazgos en la base | Volver a ponerlas en `_SOURCES_ENABLED` |
| D107 | **El primer cambio de una página dice qué ha cambiado**, y si solo cambia la fecha de «Última actualización» no se avisa | Pedido por Laureano. El texto anterior ya estaba en `detail_snapshots`; `main.py` lo buscaba en `items`, que en el primer cambio está vacío | `previous_body` en `detail_watcher.py` y `main.py` |
| D108 | **La v0.21.0 se publica el 22/12**, sin esperar al primer daily de la v0.20.0 | Laureano: «¿por qué no lo dejamos ya todo desplegado y cerramos?». El coste: si el 23/12 algo sale raro, puede venir de cualquiera de las dos versiones | En los bots, `requirements.txt` a v0.20.0 (en docencia, además, revertir el prompt y `novedades_rrhh.py`) |

**Prueba con la IA real** (`eval-enricher`, 22/12). Enfermería, 26 casos: los 26 bien, incluidos dos de solo promoción interna (Las Rozas y el Hospital Gómez Ulla), y la EGOA con sus 31 plazas y su cierre el 21/1/2027. Docencia, 37 casos con los dos modelos: los 14 nuevos bien en ambos. Fallan 4 de los viejos, todos por avisar de más: auxiliares extranjeros, un nombramiento, el acceso a catedráticos y un colegio británico de Barcelona. Los tres primeros ya estaban apuntados como fallos en el banco. En la primera pasada la regla de los listados tumbaba también las bajas de interinos; se acotó y se repitió la prueba.

## Panel para el móvil (22/12, noche)

Laureano: «Te doy el visto bueno a todo, adelante, construye el panel hasta el final […] avanza hasta tenerlo desplegado y productivo». Spec 005, núcleo v0.22.0.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D109 | **El panel nuevo va directo a la portada**, sin la fase intermedia en `nuevo.html` ni esperar a los dailies del 23/12. El de antes queda en `clasico.html` | Lo pidió desplegado hoy. El coste: la semana de uso real viene después de publicar, no antes | `clasico.html` pasa a `index.html` en el `web/` del bot y se quita del `daily.yml` el paso «Añadir el panel del núcleo» |
| D110 | **En el radar el ángulo no significa nada**; solo la distancia al centro | El plan daba un sector a cada tipo, pero con los datos reales se amontonaban casi todos en uno | Reparto de ángulos en `panel.js` |
| D111 | **El radar pinta solo el grupo elegido** (abiertas, en marcha o por venir). En «En marcha», cuanto más cerca, más reciente el último cambio | Mezclados, un plazo que cierra hoy y un trámite de hace un mes caían en el mismo sitio | `panel.js` |
| D112 | **Si hay duda, no se juntan dos avisos.** Queda un caso: la noticia de CODEM sobre la plaza del Canal y la convocatoria 245 salen como dos | Es peor mezclar dos procesos que ver uno repetido. No consta que sean la misma | Una línea en `mismo_proceso` del perfil |
| D113 | **La ficha de la IA nunca abre un plazo ni borra un proceso público.** Puede quitar el verde, no ponerlo; y solo una oferta de empresa o colegio desaparece por caducada | En la prueba, la IA llamó «caducado» a tener el plazo cerrado: 6 procesos de enfermería que siguen vivos (Canal, Cádiz, Ceuta…) se habrían borrado del panel | `montar` en `procesos.py` |
| D114 | **Fichas: Sonnet 4.6 en enfermería y Haiku 5.5 en docencia**, los mismos modelos que ya usa cada bot | Leídas 55 fichas reales: sin datos inventados. Haiku dejó vacías 64 de 106 porque piensa antes de contestar y agotaba el límite; corregido con el mismo ajuste del enricher; comprobado después en producción, 108 de 108 | `modelo` en `panel` del perfil |
| D115 | **No he escrito a mano las fichas que faltan** | Habría que meterlas en la base de producción como si fueran de la IA. Sin ficha, el panel usa el título oficial recortado, y se escriben solas cuando haya saldo | — |
| D116 | **El panel vive en el núcleo** y cada bot lo copia al publicar | Es el mismo en los dos: un arreglo, una vez | Ver D109 |
| D117 | **Botón «Solo republicar el panel»** en el `daily.yml` de los bots | Publicar un arreglo del panel sin buscar ni mandar avisos | Quitar la entrada `panel` del `daily.yml` |
| D118 | **Las pruebas de navegador no están en el CI** (desde el 26/12 sí: D154) | El núcleo no tiene CI de tests; montarlo es otra tarea. Se pasaron a mano: cinco anchos, dos bots, días sin plazos y sin nada, sin conexión y «reducir movimiento» | — |
| D119 | **Telegram**: cada aviso enlaza a su convocatoria en el panel, y la promoción interna de la Comunidad ya no se junta con el turno libre | Lo primero estaba en la spec. Lo segundo: son dos procesos con plazos distintos | `EN_PANEL` en `mensaje_claro.py`; `mismo_proceso` en `_default_profile.py` |
| D120 | **Una fecha de cierre escrita en un aviso manda sobre la calculada**, sin pasar por la IA (v0.22.2) | Sin saldo no había fichas, y el panel decía que la elección de destino de la Comunidad cerraba el 25/12 (calculada) cuando el propio aviso escribe «del 14 al 28 de diciembre de 2026». Solo si trae el año. Con los datos de hoy cambia ese proceso y ningún otro | `_hasta_escrito` en `procesos.py`. En la v0.22.3, además, no cuenta como escrita la fecha de la ficha que solo repite la calculada: al volver el saldo, la IA copió el 25/12 y el error reapareció |

## 23/12: el plazo de las ofertas de TES (v0.23.0)

Las 18 ofertas de TES rescatadas (D96) llegaron el 22/12 con la API sin saldo, sin resumen ni plazo. El plazo iba en el texto de la fuente, que no se guardaba, así que el 23/12 la IA las resumió «sin plazo». Laureano aprobó los dos arreglos y publicarlos.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D121 | **El texto de la fuente se guarda hasta que la IA resume el item** (tabla `textos_sin_resumir`) | Si la API falla ese día, no se pierde lo que no está en la página. Solo textos de hasta 20.000 caracteres (los largos son la propia página, que se vuelve a descargar) y 30 días como mucho | Quitar `guardar_textos` de `main.py` |
| D122 | **Una fuente puede pedir que algo se resuma otra vez**, sin avisar (`extra["volver_a_resumir"]`, con la fecha hasta la que valen los resúmenes viejos). Lo usa `tes.py` con las 18 | Pasa por la IA para que el resumen y la ficha del panel cuadren con el plazo. Laureano ya tiene los plazos en el chat, y Telegram no repite | Quitar `RESUMIR_OTRA_VEZ` de `tes.py` (en febrero, con `RESCATE`) |

**Probado** con la IA real (`eval-enricher`, 3 ofertas y los dos modelos de docencia): 6 de 6 plazos exactos. En la primera pasada no salió ninguno porque el banco sustituía el texto corto por la página, en vez de añadirla como hace producción; corregido en `run_eval.py`. Y un ensayo con una copia de la base de docencia: se cogen las 18, ninguna queda para avisar y el panel enseña el plazo.

## 23/12, tarde: la primera línea dice si puede apuntarse (spec 006, fase 1, v0.24.0)

Laureano eligió «A, luego B». Esto es lo primero, la verdad: [los avisos, antes y después](https://claude.ai/artifact/EkEM4Kw9hDdhjqPvrX1ckX). Lo medido y lo que apareció al construirlo, en [`tasks.md`](specs/006-por-que-me-llega/tasks.md).

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D123 | **Lo que ya estaba cerrado la primera vez que se ve va en una línea al final**, y sin sonido si es lo único del día | Laureano lo dejó así al validar («Publícala», 23/12). Un aviso entero en gris ocupa como los demás; no mandar nada escondería que Vigía lo ha visto | `_ya_cerrado` y `solo_ya_cerrados` en `mensaje_claro.py` |
| D124 | **Si un anuncio se ha leído lo apunta el programa, no la IA.** Sin leer, «No lo sé seguro», aunque haya resumen | Las 54 ofertas de TES sin fecha tenían resumen y nadie había leído ninguna: 33 de los 156 avisos de docencia desde el 20/11 salían en verde sin saberlo | `leido` en `porque.py` |
| D125 | **A los 45 días, lo que nadie ha podido leer pasa a «Seguramente ya no»** | Una oferta privada de noviembre iba a encabezar el panel de enfermería durante todo 2027 | `reciente_hasta` en `porque.py` |
| D126 | **El ámbar es solo para «no lo sé»**; «En marcha» pasa a gris | Con los dos en ámbar no se distinguía lo que no se sabe de lo que ya no se puede pedir | `prepara` en `panel.js` y los colores de `panel.css` |
| D127 | **Las Rozas sale del vigilante de cambios** | Una página para 56 procesos: cualquier cambio llegaba como si fuera del suyo. Su fuente ya lee cada día el plazo y el turno de cada uno | `EXCLUDED_SOURCES` en `detail_watcher.py` |
| D128 | **Un recordatorio por proceso**, con la fecha del proceso y para quién es | Dos avisos de la misma oposición daban dos fechas: 25/12, contada por la IA, y 28/12, escrita en su página | El bucle de recordatorios de `main.py` |
| D129 | **Una fecha calculada no se da por cerrada hasta una semana después**: mientras, «No lo sé seguro: un festivo puede haberlo alargado» | Solo se cuentan los festivos nacionales. Los profesores visitantes salen el 24/12 y el Ministerio cierra el 28, porque el 7 fue festivo en Madrid: el 25 habría dicho «Ya no puedes apuntarte». Con los festivos de Madrid le pasa a uno de cada cinco plazos, hasta 6 días. Se vio después de que Laureano validara; los mensajes que leyó no cambian | `DIAS_FESTIVOS` en `porque.py` |
| D130 | **La fecha de una subvención es la de su ficha oficial**, no la contada | El anuncio del BOE cita su número y la ficha pública trae el día: los profesores visitantes cierran el 28/12 y contando salía el 24. De las 6 de docencia con ficha, 5 traen fecha y son las buenas. Si no contesta, no trae fecha o no cuadra con el anuncio, vale la contada. Si ya se había recordado la contada, se olvida y se avisa de la buena: el 23/12 a las 16:24 salió «Cierra mañana». Publicado con el «Publícalo» de Laureano (23/12) | `cierre_de_subvencion` en `bases.py` |

## 24/12: Vigía lee las bases (spec 006, fase 2, v0.25.0)

Es la segunda parte de «A, luego B». Publicada después de que Laureano revisara lo leído en las ocho convocatorias de enfermería («Adelante con todo»). Lo medido, en [`tasks.md`](specs/006-por-que-me-llega/tasks.md).

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D131 | **Se leen las de los anuncios del BOE y del BOCM**: dentro del anuncio, en la dirección que escribe, en Convoca, en la ficha de su subvención o en el boletín que cita (BOCM y Gipuzkoa). De otro boletín se dice cuál, número y fecha | Las ofertas de un portal no tienen bases. Cada boletín se abre de una forma: están los que ya han hecho falta | `anuncio_de` en `procesos.py`; `_INDICES` en `bases.py` |
| D132 | **No se da un clic más en la web de un ayuntamiento, ni se lee sedelectronica.es** | Medido el 24/12 con los 54 anuncios municipales del BOE y del BOCM de mayo a diciembre: con un clic más se llega a las bases de 3. Y no habría mejorado ningún aviso: en ocho meses, enfermería ha recibido tres de ayuntamientos (dos ya se leen, y la web de Getafe no se abre) y docencia, ninguno. De **sedelectronica.es**, donde están 22 de los 54, se dijo que sí rendiría, pero esos 54 eran de cualquier puesto y ninguno de los 22 era de enfermería. Medido otra vez el 26/12, solo con plazas de enfermería del BOE desde 2022 (las de ayuntamientos madrileños, más las de Enfermería del Trabajo en administraciones locales de toda España): 4 de 43 son de administraciones que la usan (Miraflores, Valdemorillo, Brea de Tajo y Torrevieja), y **ninguna de las 21 últimas**, desde agosto de 2023. La usan sobre todo pueblos pequeños. Lo que falla es otra cosa: de siete plazas madrileñas desde 2024, Vigía lee hoy las bases de una; en las demás, la web rechaza al bot, el enlace ya no existe, no se llega a las bases o el anuncio no dice dónde están. Sin medir: las bolsas, que no salen en el BOE. Cerrado por Laureano el 26/12 («Sí, ciérralo») | Volver a mirarlo si un aviso de enfermería se queda sin bases por estar ahí. Se abre guardando la cookie técnica de la visita |
| D133 | **Si el dato no cuadra del todo con su frase, no se dice en corto**: el aviso pone «si tienes la experiencia que piden» y la ficha enseña la frase | Un requisito falso echa a quien sí puede, y callar que piden algo tampoco vale. La IA copia bien las frases, pero en el dato a veces se come una opción («… o de Catedráticos») o da por requisito lo que libra de otro | `cuadra`, `deja_fuera` y `_libra_de_otro` en `clausulas.py` |
| D134 | **«Solo si ya eres…» lo decide el programa**: nunca si las bases hablan de turno libre, y siempre si piden años «como funcionario de carrera» | La IA clasificó lo mismo de dos formas en dos ensayos del mismo día: el acceso a catedráticos de Madrid salía unas veces en gris y otras en verde | `hay_turno_libre` y `ya_lo_es` en `clausulas.py` |
| D135 | **Lo que piden solo en algunas plazas no va en la primera línea**: «si tienes lo que pide cada plaza», y en la ficha, cada cosa con su plaza | A quien va a Alemania se le pediría el inglés de Estados Unidos | `_condiciones` en `procesos.py` |
| D136 | **Si el anuncio y las bases dan dos plazos, vale el que antes acaba, y se dice.** Pero una fecha escrita en el anuncio manda sobre la contada si se llevan una semana o menos | Un festivo de allí alarga la contada: los profesores visitantes habrían vuelto del 28 al 24 | `_con_el_plazo_de_las_bases` en `procesos.py` |
| D137 | **Si hoy no se han podido leer, se repite hasta cinco días; si la web dice que no, nunca** | El BOCM no contesta muchos días desde GitHub. Un bloqueo no se fuerza (regla 9) | `INTENTOS` en `leer_bases.py` |
| D138 | **Topes**: 40.000 letras por convocatoria, 10 convocatorias al día (40 al rehacer el panel) y 30 s de espera para el BOE y el BOCM | Las de EGOA ocupan 36.800 letras; el plan decía 30.000 y 10 s | `TOPE_LETRAS`, `limite` y `SEGUNDOS` |
| D139 | **«Lee las bases antes de apuntarte»**, y no «antes de pagar». Y la línea 🎯 ya no manda consultar las bases si Vigía las ha leído o dice dónde están | Sin leerlas no se sabe si hay tasa. Lo otro lo decía dos veces | `_sin_leer` en `mensaje_claro.py`; `sin_las_bases` en `porque.py` |
| D140 | **El título de la profesión no sale como condición**; un máster, otra especialidad o una edad máxima, sí. La ficha lo enseña todo | Los avisos ya son para especialistas: decirlo cada vez taparía lo que importa | `se_da_por_hecho` en el perfil de cada bot |

## 24/12: un boletín sin leer se dice, y se vuelve a pedir (v0.26.0)

Laureano: «Adelante con todo». El BOCM del 24/12 no contestó y el panel decía «Sí, se ha leído todo». El BOCM propio de docencia hace lo mismo.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D141 | **El BOE y el BOCM se cuentan boletín a boletín.** El que no se ha podido leer se nombra en «¿Se ha leído todo?», se vuelve a pedir en cada lectura hasta diez días y cuenta para la issue de los 3 días. El que ya se leyó un día no falta, aunque al repetirlo falle | Bastaba con que uno de los días pedidos trajera algo para dar la fuente por leída: el 24/12 falló tres veces de cuatro y salió «Sí». Y el boletín de un viernes solo se pedía el viernes y el lunes. Mirados 15 dailies de los dos bots, del 18 al 24/12: no se ha perdido ninguno. Las otras fuentes que se leen a medias (la Sede de la Comunidad, dos días) repiten lo mismo al día siguiente y siguen igual | Quitar `por_dias` de la fuente; `DIAS_PIDIENDO` en `storage.py` |

## 24/12: «¿Por qué me llega?», en el panel (spec 006, fase 3, v0.26.0)

La propuesta A, publicada con el visto bueno de Laureano («Publícalo todo en los dos bots»). Lo medido y lo no previsto, en [`tasks.md`](specs/006-por-que-me-llega/tasks.md).

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D142 | **Solo se cita lo que es de esa convocatoria**: su anuncio del BOE o del BOCM, su propia página o su título. De una página con muchas, la fila de su tabla (Las Rozas) o nada. Un título que escribe el bot (TES, la ficha de la Comunidad) no se cita | La página de Las Rozas tiene 56 a la vez: una frase de otra plaza convence de algo falso | `_apuntar` en `enricher.py`, `_COMPARTIDA_RE` en `motivos.py` y `titulos_propios` en el perfil |
| D143 | **Los anuncios del BOE y del BOCM que siguen vivos se abren una vez más**, también los de antes: veinte por lectura y, al BOCM, con los diez segundos que pide entre uno y otro | El texto de un anuncio no se guarda, y lo anterior a hoy solo podría enseñar su título. Con las webs reales: 8 anuncios en 46 segundos, y la segunda vez no repite ninguno | `anuncios` en `leer_bases.py` |
| D144 | **Si las palabras no explican nada, se explica por el portal**: «está en TodoELE, que solo publica trabajo de español». De TES, además, que no se guardó su texto | Pasa en 89 de las 137 abiertas de docencia: 48 de TodoELE, cuyo título no trae las palabras que busca el bot, y 41 de TES, que no se deja leer y cuyo título sale de la dirección | `motivos` en el perfil de cada bot |

## 24/12: «¿Por qué me llega?», en el chat (spec 006, fase 4)

La propuesta A en los avisos de Telegram, con el visto bueno de Laureano («Publícalo en los dos bots»). Lo medido y lo no previsto, en [`tasks.md`](specs/006-por-que-me-llega/tasks.md).

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D145 | **Los mensajes con cita se parten contando como cuenta Telegram**: solo lo que se ve, hasta 4.096 letras y 75 formatos, y nunca por mitad de una cita | Contando también las direcciones de los enlaces, docencia pasaría de 34 mensajes a 45 desde el 20/11; así son 32. Comprobado con el envío real: 4.127 letras mandadas, 2.525 contadas. Telegram admite 100 formatos, pero enlaza él solo cada dirección suelta: de ahí el margen | `_cabe` y `MAX_FORMATOS` en `notifier.py` |
| D146 | **«Enséñamelo en el anuncio» solo sale si hay una frase guardada que enseñar** | Sin ella, el panel se abriría para no enseñar nada. Pasa en 60 de los 162 avisos de docencia: los 36 de TES, que no se deja leer (D144), y 24 de antes de que se guardaran las frases | `_cita` en `mensaje_claro.py` |
| D147 | **Los recordatorios de cierre también llevan su porqué**, aunque la spec no lo pedía | Llegan semanas después del aviso, y son los que más prisa meten | `recordatorio` en `mensaje_claro.py` |
| D148 | **«Hoy…» cuenta todo lo que se avisó**, también el cambio de una página que no se supo explicar. Vale para el chat y para el panel | El aviso decía una cosa y la respuesta otra (el Canal de Isabel II, el 22/12). En el panel cambian 6 respuestas de enfermería y 27 de docencia | `avisados` en `montar`, en `procesos.py` |
| D149 | **Lo ya cerrado, en su línea del final, lleva «¿Por qué me llega?» como enlace al panel**, sin cita | Una cita debajo de una sola línea la haría parecer otra vez un aviso, y Laureano eligió que no lo fuera | `_linea_final` en `mensaje_claro.py` |

## 24/12, noche: los enlaces cortados de docencia (v0.27.1)

Laureano: «Arregla los enlaces cortados de docencia». Al medirlo con las bases y las páginas de verdad, el daño era mayor del que se había dicho: 54 avisos abiertos, no 7.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D150 | **La IA lee entera la dirección que una web escribe recortada.** Si aun así da una recortada, o con el final puesto a ojo, se guarda la entera que salga en la página, o ninguna | TodoELE recorta a las 40 letras y el BOCM a las 72, y la entera solo está en el enlace. De los 51 avisos de TodoELE abiertos con una así, ninguno tenía el enlace bueno: 7 lo llevaban cortado, 3 con un final inventado, 1 iba al propio anuncio y 40 no llevaban ninguno. El vigilante de páginas lee como antes: con otro texto, las creería cambiadas | `enlaces.py` y `enlaces_enteros` en `_html.py` |
| D151 | **Lo ya guardado se repara al rehacer el panel, sin IA ni avisos, y las ofertas que no llevaban enlace lo ganan** | TodoELE solo recorta la dirección de su campo «Enlace», que es donde se apunta uno; cuando sale entera, la IA la da en 21 de cada 26. De lo ya cerrado solo se quita lo roto. Hasta que cierren esas ofertas, rehacer el panel a mano vuelve a abrir medio centenar de páginas: un minuto y pico | `completar_enlaces` en `maintenance.py` |
| D152 | **Enfermería también pasa a la v0.27.1**, aunque Laureano solo habló de docencia y hoy ninguno de sus enlaces está mal | Una de cada cinco de sus convocatorias abiertas sale del BOCM, que recorta igual. Y que un enlace abra no basta: en docencia, el de los interinos llevaba a la lista de 2021-2022, ya cerrada, y no a la de 2026-2027. Los 12 anuncios de enfermería con enlace se han abierto uno a uno | `requirements.txt` de enfermería |
| D153 | **En una oferta, si la dirección de las bases y la de apuntarse son la misma, es la de apuntarse** (v0.27.2): «Inscribirme» en el panel e «Inscripción» en el mensaje. En las convocatorias oficiales sigue como «Bases» | Visto bueno de Laureano el 25/12 («Adelante») para las 8 ofertas abiertas de TodoELE en que pasaba. Un colegio no publica bases: esa es su página de empleo. En las dos oficiales abiertas con el mismo caso engañaría: la de la Generalitat Valenciana lleva a un índice de seis procesos, y la de las listas de interinos de Madrid dice «Plazo cerrado» en varios trámites. Por el mensaje no se le preguntó: cambia para que diga lo mismo que el panel | `repetida` en `procesos.py` y `_enlaces` en `mensaje_claro.py` |

## 26/12: las pruebas del panel y el asunto del correo (v0.27.3)

Laureano: «Sí, empieza por las pruebas del panel y el correo de avería. Ve hasta el final con todo ello».

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D154 | **El CI del núcleo pasa toda la suite en cada PR**, no solo las pruebas del panel, y en Python 3.9 | El núcleo no tenía ninguna prueba automática: dependía de acordarse de pasarla. La 3.9 es la que promete la regla 8, y los bots prueban con la 3.11 | Quitar el trabajo `suite` de `tests.yml` |
| D155 | **Las pruebas del panel abren un solo navegador, Chromium** | Es el motor de Chrome y Edge, y con él se reproduce el fallo del 22/12: vuelto a poner a propósito, las pruebas lo detectan. Safari no queda cubierto | Añadir otro en `navegador`, en `test_panel_en_navegador.py`, y en `tests.yml` |
| D156 | **El asunto del correo dice qué fuente es**: «ISCIII lleva 3 días sin leerse». Si son varias, «Aena e ISCIII llevan días fallando», y desde la cuarta, cuántas más. Si faltan boletines sueltos, «BOCM: 2 boletines sin leer» | Sin «el» delante, como ya lo dice el panel: con «Ficha de la Comunidad» o «Universidad» no cuadraría. En el BOCM, «sin leerse» sería mentira: se lee, y falta un número | `_titulo` en `health_alert.py` |
| D157 | **Los tests no salen a internet**: la red va cortada en todos | Ocho ficheros de pruebas pedían de verdad páginas del BOE, el BOCM y cuatro universidades, y llamaban a la API de Claude con una clave falsa. Aquí contestaban y no se notaba; desde GitHub, el CI se quedó colgado más de diez minutos. Cortada, pasan los mismos | `_sin_internet` en `tests/conftest.py` |

## 26/12: el ISCIII, desactivado en enfermería (v0.27.4)

Laureano: «Desactívalo». Su web rechaza a GitHub desde el 23/12 por la tarde, y desde un ordenador normal abre. No se fuerza.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D158 | **El ISCIII sale de las fuentes activas, y su lector se queda** (como Workday, D63) | Desde abril no ha dado ningún aviso, y lo que publica en el BOE llega por el BOE. **Lo que se pierde**: si abre una bolsa y solo la anuncia en su web, el bot no se entera | Volver a poner `"isciii"` en `_SOURCES_ENABLED` de `_default_profile.py`, y quitar su test |
| D159 | **Docencia se queda en la v0.27.3** | Tiene su propia lista de fuentes y no lee el ISCIII: no le cambia nada | Subir su `requirements.txt` |

## 29/12: TES se queda en docencia (spec 007)

Laureano: «Ok». Cierra la prueba de dos semanas que acababa el 8/1 (D56-D59).

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D160 | **TES sigue activa, sin mirar a mano la muestra de 15 ofertas** | Con el texto entero, la IA dio por buenas 61 de 71 (86 %), y el listón era la mitad. Sus fichas ya no se dejan leer. **Lo que no se ha medido**: el acierto de ahora, solo con el título | Quitar `"tes"` de `sources_enabled` en docencia |

## 29/12: lo que no encaja y el calendario (v0.28.0)

Laureano: «construye las dos mejoras hasta el final». Specs [010](specs/010-lo-que-no-encaja/spec.md) y [009](specs/009-calendario/spec.md). A buscar puestos de Historia enteramente en inglés, **no**.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D161 | **Qué no encaja se decide con reglas en código, no con la IA** | Los requisitos ya vienen sacados, no cuesta dinero y se puede ensayar con lo ya recibido. **Lo que no cubre**: un requisito escrito de una forma nueva sale entero, como hoy | Borrar el secreto `VIGIA_NO_ENCAJA` |
| D162 | **Un título que pide dos idiomas cuenta aunque no haya requisitos** («Teacher of French and Spanish»). La spec decía que sin requisitos salía entera | En TES solo se conoce el título, y ahí lo dice. Si pone «o», o es un auxiliar, sale entera | El final de `_pide_idioma` en `no_encaja.py` |
| D163 | **Si Telegram falla, en la base se guarda el aviso entero**, y así llega al día siguiente | La base es pública y guardaría el motivo | `en_publico` en `notifier.send` |
| D164 | **El calendario lleva solo Fulbright** | PADI y Talento ECM, del catálogo, no abren en una fecha | Añadir una `Cita` al perfil |
| D165 | **Enfermería se queda en la v0.27.4** | No usa ninguna de las dos | Subir su `requirements.txt` |
| D166 | **La lista de lo que no encaja va en el `daily.yml` de docencia, a la vista** (decidido por Laureano, sabiendo que es público) | No quería un secreto. Hacer privados los repos pararía los bots y quitaría los paneles | Pasarla a un secreto y poner `${{ secrets.VIGIA_NO_ENCAJA }}` |

## 29/12: reglas donde la web ya da el dato, y repasar lo abierto (v0.29.0)

Laureano: «Adelante con la 1 y la 2» ([spec 011](specs/011-arquitectura/spec.md)).

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D167 | **Los traslados de otras comunidades se descartan sin preguntar a la IA** (docencia). Siguen llegando el de Madrid y el del Ministerio | El 4/11 la IA dio por buenos 12. Se le explicó el 22/12, pero no ha salido ninguno para comprobarlo. El anuncio no dice la comunidad; el sumario del BOE, sí. Si no se sabe, decide la IA | Quitar `descartes` del perfil de docencia |
| D168 | **En TodoELE manda la «Fecha límite» de su web**, también en lo ya guardado | Cuatro ofertas sin plazo o con un día de más | Quitar `fecha_en_ficha` del perfil de docencia |
| D169 | **Un portal nuevo se mira entero; el que vuelve de una avería, desde la última vez que se leyó** | Se miraban solo tres días: así se perdió la bolsa del CEU, y TES estuvo un mes sin leerse | Quitar `listados()` de esa fuente y sus llamadas a `desde` |
| D170 | **Un listado vacío o a medias no cuenta como leído** | TES daba cero ofertas estando bloqueado, y parecía una lectura buena | Los `leidos_hoy` de cada fuente |
| D171 | **El primer día, los portales de siempre se dan por leídos** | Si no, llegarían de golpe las 27 ofertas de TES que no se mandaron (D96 decidió mandar solo las que cerraban en enero) | Borrar las filas de `tes` de la tabla `listados`, no la tabla entera: el siguiente daily las trae, con otras 7 ya vistas que han cambiado de título |
| D172 | **Enfermería sube también**, aunque hoy no le cambie nada | La cuenta tiene que empezar antes de encender un portal nuevo (D171) | Volver a la v0.27.4 en su `requirements.txt` |

## 30/12: cuánto se cobra y qué tipo de plaza es (v0.30.0)

Laureano: «Constrúyelo como está, con la tabla oficial» ([documento](specs/006-por-que-me-llega/sueldo-y-tipo-de-plaza.md)). Vistos los avisos, el 31/12: «Publícala». Solo en enfermería.

| # | Qué | Por qué | Cómo se deshace |
|---|---|---|---|
| D173 | **Una frase que no está en el documento: «No he podido averiguar el sueldo»**. Laureano la vio en los avisos antes de publicarla | La página contesta con una comprobación anti-robots (SPMAS), dan varias cifras o alguna hoja es una foto. Decir «no lo dicen» sería falso, y callarse, volver a lo de antes | Cambiar el texto en `cobra`, de `sueldo.py` |
| D174 | **Una cifra necesita dos lectores**: el programa la reconoce y la IA señala su frase | Una cifra equivocada es peor que ninguna | — |
| D175 | **Para el tipo de plaza mandan el título y la frase que la convoca**; la IA solo completa. Si algo se contradice, no se dice | En las del Gómez Ulla, «personal estatutario fijo» es lo que no se puede ser ya, y la plaza es temporal | — |
| D176 | **Es otra pregunta a la IA, aparte de la de las bases** | La de siempre no cambia ni una coma, y docencia no hace esta. Cuesta poco más de medio céntimo por convocatoria | `sueldos=None` en el perfil |
| D177 | **De lo que cuenta el Colegio no se usa ninguna cifra**, y lo que hay que hacer (🎯) sigue siendo lo que dice su noticia, que da la hora | R-016; y así el aviso del Banco de España queda como en el documento | — |
| D178 | **La cifra de la tabla no se guarda con cada convocatoria**, solo qué fila le vale | Cambiarla en febrero no obliga a releer nada | — |
| D179 | **La tabla no vale para media jornada, contratos de relevo ni hospitales que son fundación o empresa** (Fuenlabrada, Alcorcón) | Su sueldo es otro, y no lo sabemos | Los patrones de `sueldos`, en el perfil |
| D180 | **Estar colegiada se da por hecho en la primera línea**, como el título. En la ficha del panel sigue saliendo | Lo piden las bases del Banco, y sin eso no se puede trabajar. Sin esta regla, la primera línea aprobada dependía de qué frase copiara la IA | Quitar su patrón de `se_da_por_hecho` |
| D181 | **Una cifra solo es el sueldo si nada de lo que la rodea dice otra cosa**: ni entre «salario» y ella, ni detrás, ni el puesto que lleva encima. Si lo dice, si hay dos cifras distintas o si detrás va un complemento con la suya, «No he podido averiguar» | En la revisión, «600 € brutos al mes en tickets restaurante» y los 48.000 € del médico salían como el sueldo. Se pierde alguna cifra buena para no dar una mala | — |
| D182 | **«No lo dicen» necesita que los dos lectores estén de acuerdo.** Si uno ve algo que el otro no, «No he podido averiguar» | Las ofertas de empresa lo dicen de cien maneras, y «el anuncio no dice el sueldo» no puede ser mentira | — |
| D183 | **Para usar la tabla, el puesto tiene que estar en el título o en la frase que lo convoca** | Si no, otra bolsa del SERMAS que nombre la Enfermería del Trabajo entre los méritos se llevaría su sueldo | — |
| D184 | **Cuando docencia suba de versión, también leerá las bases con los títulos sin punto** («1 DESCRIPCIÓN…») | Es la misma pieza en los dos bots. Mientras siga en la v0.29.0 no cambia nada | No subirla, o quitar `_SIN_PUNTO_RE` |
