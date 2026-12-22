# Mensaje de arranque para una sesión nueva

Abre la sesión en `C:\Users\Laureano de Tomas\proyectos\vigia-core` y pega esto:

---

Seguimos con vigia. Todo en español, también tu razonamiento y las descripciones de los comandos.

Lee, por este orden:
1. `CLAUDE.md` (mapa y reglas propias).
2. `DECISIONES.md`, sobre todo lo que lleva ❓.
3. El `RELEVO.md` del bot que toque (`vigia-enfermeria`, `vigia-docencia`): ahí están sus pendientes.
4. `MANTENIMIENTO.md`, según lo que toque.

**Estado (22/12).** Revisión nocturna (spec 004) publicada en la v0.19.0, y lo que contestó Laureano por la mañana en la **v0.20.0** (D93-D98): mensaje claro en los dos bots; en enfermería, varias especialidades, seguimiento 365 días, calendario del Canal y plazas sin especialidad; en docencia, 18 ofertas de TES rescatadas. **Todo desplegado**: núcleo [#79](https://github.com/tragabytes/vigia-core/pull/79) con su etiqueta, [docencia #65](https://github.com/tragabytes/vigia-docencia/pull/65) y [enfermería #64](https://github.com/tragabytes/vigia-enfermeria/pull/64), con el CI en verde. No queda ningún PR abierto. El primer daily con esta versión es el del 23/12.

**Publicado el 22/12 por la tarde: v0.21.0** (D99-D108), en los dos bots. Trae la issue de salud solo por averías, la EGOA, el prompt de docencia, la promoción interna sin descartar, el panel sin las cuatro fuentes que no leen nada y el primer cambio de una página explicado. Laureano pidió no esperar a los dailies del 23/12, así que ese es su primer daily, y también el primero de la v0.20.0.
- **Qué comprobar en el primer daily con v0.21.0**: enfermería, `Se vuelve a preguntar a la IA por …BOE-A-2026-26700` y el aviso de la EGOA (31 plazas, cierra el 21/1/2027); que las issues #58 y #64 se cierren solas; docencia, en la siguiente publicación de listados de interinos, `listado del … con N especialidades` y ningún aviso si no están las nuestras.
- **En febrero**: quitar `volver_a_preguntar` del perfil de enfermería.

**Publicado el 22/12 por la noche: v0.22.2, el panel nuevo para el móvil** (spec 005, D109-D120), en los dos bots: <https://tragabytes.github.io/vigia-enfermeria/> y <https://tragabytes.github.io/vigia-docencia/>. El de antes sigue en `clasico.html`. Cómo funciona y cómo se toca: `MANTENIMIENTO.md` §9. Falta: que Laureano lo use una semana, verlo en un teléfono de verdad (las pruebas son con el navegador emulándolo) y lo que está sin marcar en `specs/005-panel-movil/tasks.md`.

⚠️ **Lo primero: la API de Claude está sin saldo desde las 16:03 del 22/12**, en los dos bots. Se acabó probando las fichas del panel. Solo Laureano puede recargar: <https://platform.claude.com/settings/billing>. Mientras tanto, los dailies avisan **sin resumen y sin que la IA descarte nada** (más ruido), y el panel usa los títulos oficiales recortados. Al recargar, todo lo pendiente se resume solo. **Entonces, comprobar**:
- En el log, `fichas: N escritas, 0 sin poder`. En docencia usa Haiku, y su arreglo (D114) no se ha podido probar con la IA real: si salen muchas «sin poder», mirar `stop_reason` en el aviso.
- Leer los títulos y resúmenes nuevos en el panel de docencia (40 fichas por daily; con «Solo republicar el panel», todas de una vez).

**En los dailies del 23/12, además**: `Panel exportado: N procesos vivos` y que «Ver en el panel», en Telegram, abre la convocatoria correcta.

**Primer daily real con todo esto: ya pasó, el 22/12 por la tarde** (lo lanzó el horario de respaldo de GitHub: docencia 16:20 con la v0.22.1, enfermería 16:31 con la v0.22.1), **sin IA**:
- Salió Telegram en los dos (docencia 21 avisos, casi todo TES; enfermería 3), **sin resumen ni filtro**. No se repetirán con resumen: ya constan como avisados. El resumen saldrá en el panel al recargar.
- De la lista de abajo ya llegaron, por tanto, el calendario del Canal, San Fernando de Henares y las ofertas de TES.
- **EGOA** (BOE-A-2026-26700): se le quitó el «no» y espera a la IA hasta el 27/12 (el relevo del bot dice 28: vale este). El panel ya la enseña, pero con cierre el **22/1/2027**, estimación vieja de la IA: el bueno es el **21/1**. Se corrige sola al resumirse; comprobarlo.
- En enfermería el BOE no conectó (3 errores), y fallaron Las Rozas y 2 lecturas de universidades. El BOE se pide 3 días hacia atrás.

**Empieza por aquí: comprobar los dailies del 23/12** (enfermería a las 9:00 y docencia a las 9:05, hora de Madrid) y contar a Laureano cómo salieron:
- Los dos: el mensaje sale con el formato nuevo (`🔗 [BOE] · …`) y `Telegram: mensaje enviado a N/N`.
- Enfermería: `canal_isabel_ii_calendario 1 raw items, 0 errores` (llega un aviso con las notas definitivas de la convocatoria 245) y más páginas en el DetailWatcher (unas 7).
- Enfermería: puede llegar «Diplomado Universitario de Enfermería (DUE)» de **Las Rozas** (PI-03/2024): son 2 plazas de **promoción interna**, en fase de admitidos. Está bien que llegue: Laureano no quiere descartarlas (D105).
- Enfermería: llega la **plaza de San Fernando de Henares** (BOCM del 22/12, n.º 84: 1 plaza de Enfermero/a, laboral fijo con contrato de relevo) con cierre hacia el **11/1/2027**. Es la primera sin especialidad; el simulacro del CI ya la encontró.
- Docencia: 18 ofertas de TES con su plazo.
- Los dos: que **el BOE se lea**. El 22/12 no conectó en el daily de docencia ni en el CI de enfermería (`ConnectTimeoutError`), pero sí en el daily de enfermería: depende del servidor de GitHub que toque. El bot pide los 3 últimos días, así que un corte suelto no pierde nada; si dura 3 días, sí, y saltará la issue de avería.
- **Issues de salud abiertas, revisadas el 22/12** (las cuatro webs respondían 200 desde la nube de Claude):
  - **docencia #64: fallo real de un día.** El daily no leyó BOE, Cervantes ni Colegios.es. Se cierra sola si el 23/12 responden todas.
  - **enfermería #58: falsa alarma.** El ISCIII se leyó bien a las 08:01 (`1 raw items, 0 errores`); lo que falló fue la comprobación de después (un solo intento, 10 s). Lleva abierta desde el 19/12 porque solo se cierra si **todas** las fuentes responden a la vez, y cada día falla una distinta. Con la v0.21.0 se cierra sola si no hay ninguna avería de 3 días.
- Al terminar, marcar lo hecho en el `tasks.md` de la spec 004.

**Propuesto el 22/12: panel nuevo para el móvil** ([`specs/005-panel-movil/`](specs/005-panel-movil/spec.md)), un solo diseño para los dos bots, con maqueta que se puede tocar y [plan detallado](specs/005-panel-movil/plan.md) (qué se pierde y revisión adversarial). Falta el visto bueno para construirlo, después de leer los dailies del 23/12; no se ha tocado nada del panel actual.

**Pendiente para otra sesión** (Laureano, 22/12):
1. ~~EGOA en el prompt de enfermería.~~ Hecho, en la v0.21.0 (D101, D102).
2. ~~Prompt de docencia.~~ Hecho (D103, D104).
3. **InfoJobs**: falta la clave de Laureano.
4. ~~Quitar del panel las cuatro fuentes que no leen nada.~~ Hecho, en la v0.21.0 (D106).
5. ~~Que el primer cambio de una página diga qué ha cambiado.~~ Hecho, en la v0.21.0 (D107).
6. ~~Que la issue de salud avise solo de averías de verdad.~~ Hecho, en la v0.21.0 (D99). Lo de `las_rozas` no era el probe: la página llega sin la tabla y tampoco se leía (D100).
7. **Febrero**: quitar `RESCATE` de `tes.py` en docencia.

**Estado (21/12, tarde).**
- **CODEM se lee desde su web** (**v0.18.1 publicada**, D73-D77: [vigia-core#76](https://github.com/tragabytes/vigia-core/pull/76); la etiqueta salió sola sobre el commit de merge). No eran timeouts sueltos: desde el 16/12 el RSS de actualidad fallaba en todos los dailies (6 de 6), porque el servidor de CODEM tarda más de 90 s en generarlo y su cortafuegos corta con un 504; subir el tiempo de espera no sirve. El listado `/actualidad` responde en 3 s, y cada noticia lleva ya su enlace propio (el RSS daba a todas el mismo). «Empleo público» de CODEM no se actualiza desde el 11/11/2025.
  - **Enfermería ya está en v0.18.1** ([vigia-enfermeria#60](https://github.com/tragabytes/vigia-enfermeria/pull/60), fusionado el 21/12). Docencia no lee CODEM y sigue en v0.18.0. El dry-run del CI de ese PR, desde GitHub, dio `codem 5 raw items, 0 errores` con una página. En ese mismo dry-run el BOE no conectó (`ConnectTimeoutError`, 5 errores); en el CI de las 13:05 y en el daily de la mañana dio 25 items y 0 errores, y desde la nube de Claude respondía en 1 s: un corte de ese runner. Si se repite en el daily, mirarlo.
  - **Comprobado el 22/12**: CODEM bien en los dos dailies de enfermería posteriores. El de respaldo de GitHub del 21/12 a las 17:32 (ya con v0.18.1): `codem 5 raw items, 0 errores`, una página, probe `ok` sobre `/actualidad`, y ninguna fuente con error (el BOE, 25 items). El del 22/12 a las 08:00 (ya con v0.19.0, que lo incluye): `codem 1 raw items, 0 errores`, probe `ok`. De CODEM no llegó nada nuevo al dashboard (ninguna noticia pasa el extractor) y nada se repitió. Errores sueltos del 22/12 en enfermería, sin daño: dos PDF del BOCM sin leer (ofertas de San Sebastián de los Reyes y Torrejón de Ardoz, nada de enfermería) y un timeout en la página 2 del buscador de la Comunidad (sus procesos de Enfermería del Trabajo ya estaban en producción). Docencia el 22/12 (v0.19.0): un solo recordatorio, el de 7 días de la oposición de Secundaria de la Generalitat Valenciana (BOE, cierra el 29/12); desde la v0.18.0 no ha salido ninguno de TodoELE, TES ni colegios. Su BOE no conectó (3 errores); el 19/12 y el 21/12 ya se leyeron el 21/12, y el 22/12 entra en el daily del 23/12.
- **InfoJobs (enfermería)**: la API sigue abierta (`api.infojobs.net/api/9/offer`, búsqueda por palabra, provincia y tipo de contrato). Falta la clave de Laureano: se crea una aplicación en developer.infojobs.net con su cuenta de InfoJobs, que da un *Client ID* y un *Client Secret*. Con ella se prueban búsquedas reales y se decide con criterio de abandono.

**Estado (21/12).**
- **v0.17.2 publicada** con etiqueta automática (D68-D69): desde ahora, fusionar a `main` un `pyproject.toml` con versión nueva crea la etiqueta. Docencia y enfermería se suben a ella el 21/12.
- **Workday desactivada en docencia** (vigia-docencia#60). La issue de salud #55 de docencia debería cerrarse sola en el próximo probe.
- **Lanzador externo comprobado**: el lunes 21/12, cron-job.org lanzó enfermería a las 08:00 UTC y docencia a las 08:05, las dos en verde (`workflow_dispatch`).
- **TES**: el primer daily con el mapa de ofertas dio 15 ofertas (`tes 15 raw items, 0 errores`).
- **Enfermería el 21/12**: 6 fuentes con error, todas por timeouts o conexiones caídas (UAM, UC3M, Correos, Comunidad de Madrid, CODEM); ninguna por anti-robots.
- **Python 3.9 en la nube, probado** (D65): una sesión nueva lo trae listo; `python3.9 -m pytest` en el núcleo da 632 pasados y 2 saltados.
- **Spec 003, primer daily real bien** (19/12 y 21/12 en enfermería): `ePreselec: 0 items relevantes (2 empresas)`, ninguna línea `DetailWatcher snapshot` de ePreselec y ningún aviso temporal. Queda la comprobación de la semana.
- **PR #65 del núcleo cerrado sin fusionar** (Laureano, 21/12): lo que documentaba ya está en `main`.
- **Oposición de Secundaria de la Generalitat Valenciana (docencia)**: en la base, relevante, con plazo hasta el 29/12 y sin recordatorios enviados. El de 7 días sale el martes 22/12.
- **Recordatorios de docencia, medidos** (base de producción, 16/10-21/12): 643 recordatorios en 44 dailies (mediana 13 al día, máximo 71 el 23/11) de 258 convocatorias, casi todas con los tres umbrales (7, 3 y 1 días). El 90 % son ofertas de ELE: TodoELE 332 y TES 244; de procesos públicos, 54 (sobre todo 19 convocatorias de concursos de traslados con el mismo plazo, el 26/11). 63 salieron el mismo día que la propia novedad. En diciembre ya bajan solos (unos 5 al día, casi todos de TodoELE), porque TES no trae plazos desde el 19/12. **Laureano eligió (21/12) recordatorios solo para procesos públicos** (habrían sido 54): **v0.18.0** (D70-D72). Docencia se sube a ella; enfermería, con la próxima versión. **Por comprobar** en el primer daily de docencia con v0.18.0: `Recordatorios de cierre de plazo` solo de BOE, BOCM o Novedades de RRHH, nunca de TodoELE, TES ni colegios.

**Estado (20/12).**
- **Workday (docencia) llevaba cinco semanas sin leerse** (D63-D67): desde el 16/11, un 429 a la primera petición en los tres portales, todos los días, con el daily en verde. Es la comprobación anti-robots de Cloudflare (lo de «un solo día» del 19/12 era un error). Laureano decidió desactivarla en docencia. **v0.17.2** (publicada el 21/12): el probe, el log y el DetailWatcher dicen `bloqueada por el anti-robots de Cloudflare (HTTP N)` en vez de «Too Many Requests» o «posible parser roto», el DetailWatcher deja de abrir Workday y el agente semanal ya no da un bloqueo por parser roto.
- **Entorno de la nube con Python 3.9** (D65): el script de arranque del entorno «vigia-core» deja `python3.9 -m pytest` listo en cada sesión nueva. Probado el 21/12 (ver 21/12).
- **CODEM (enfermería)**: su RSS de actualidad dio timeout (60 s) en 5 de los 10 últimos dailies. ~~Sin mirar.~~ Mirado y arreglado el 21/12 (ver 21/12, tarde).

**Estado (19/12).**
- **Telegram lento ya no hace perder avisos** (v0.17.1, D48-D53): publicada el 19/12 y los dos bots ya la usan (docencia saltó desde v0.16.2). Por comprobar en el primer run de cada bot que falle Telegram: el run sale en rojo con `Telegram no respondió: N mensajes guardados` y el siguiente daily los manda con «Con retraso». Docencia perdió así el 18/12 la oposición de Secundaria de la Generalitat Valenciana (Geografía e Historia, plazo hasta el 29/12); Laureano iba a preguntar si llegó. Si no llegó, el recordatorio de 7 días sale hacia el 22/12.
- **Prueba de Haiku cerrada** (Laureano, 19/12, D54-D55): docencia se queda con Haiku 5.5 y Sonnet 4.6 de forma fija; se avisa si cualquiera de los dos dice SÍ. Haiku solo no sirve, pero ve ofertas de español en el extranjero que Sonnet 4.6 no ve.
- **TES (docencia) se lee desde su mapa de ofertas**, a prueba hasta el 8/1/2027 (D56-D59). Llevaba desde el 19/11 dando 0 ofertas sin error: no la bloqueaba GitHub, sino una comprobación anti-robots que salta con cualquier petición automática. El `RELEVO.md` de docencia dice qué mirar y cuándo se abandona.
- **El daily lo lanza cron-job.org a las 9:00** (Laureano, 19/12, D60-D62): GitHub lo arrancaba con 7-13 h de retraso y mover el minuto no ayuda. Los bots ya no corren dos dailies a la vez. **Montado el 19/12**: enfermería a las 9:00 y docencia a las 9:05, de lunes a viernes; las dos pruebas dieron 204 y lanzaron un daily de verdad. La clave caduca el 19/12/2027 (`MANTENIMIENTO.md` §8). Comprobado el 21/12: los dos dailies salieron a su hora (ver 21/12).
- **Pendiente de la revisión del 19/12** (propuesta a Laureano, sin decidir):
  - ~~El 18/12, Workday dio 429 en los tres colegios de docencia (un solo día; sin mirar).~~ No era un día: cinco semanas (ver 20/12).
  - Docencia manda hasta 22 recordatorios al día (721 desde octubre), casi todos de ofertas de español en el extranjero. Medido el 21/12 (ver 21/12): el máximo fue 71. Decidido: solo procesos públicos (v0.18.0).
  - Fuentes nuevas: probar la API de InfoJobs en enfermería (necesita una clave suya), con criterio de abandono.
  - ~~PR #65 del núcleo choca con lo actual (su D40 ya la usa la spec 003): cerrarlo o rehacerlo.~~ Cerrado el 21/12.

**Estado (18/12).**
- **Spec 003 en curso** ([`specs/003-fijo-y-empresa-final/`](specs/003-fijo-y-empresa-final/tasks.md)): a la mujer de Laureano le llegaban decenas de avisos de SPMAS, todos temporales y casi todos repetidos. v0.17.0 corta las repeticiones de ePreselec, quita los contratos temporales sueltos (las bolsas e interinidades públicas siguen), deja de leer Fraternidad-Muprespa y de SPMAS solo lee «Empresa cliente» (D40-D47). Su `tasks.md` dice qué comprobar en el primer daily.
- **Spec 002 aparcada** (Laureano, 18/12) con 6 tareas abiertas en su [`tasks.md`](specs/002-uso-api-anthropic/tasks.md), entre ellas decidir la prueba de Haiku en docencia (acababa el 30/10).

**Estado (19/10).**
- Núcleo en **v0.16.2**, con los dos bots pineados a esa versión. La v0.16.2 hace que el probe de Workday mire la página del portal (la raíz del dominio da 406 siempre). La v0.16.1 arregla los mensajes de Telegram que se partían a mitad de etiqueta: el 19/10 docencia perdió 3 de 6 trozos (38 novedades). Ventana de 3 días desde v0.9.0 (D22).
- Uso de la API (spec 002): el gasto queda en el log de cada run (`Enricher uso:`) y se reintentan las convocatorias que se quedaron sin resumir (v0.15.0). **Docencia prueba Haiku 5.5 hasta el 30/10** con Sonnet 4.6 de testigo (D36-D38): cada lunes hay que buscar `Testigo:` en el log del daily.
- Docencia lee 10 fuentes nuevas desde el 16/10 (spec 001 de docencia, D28-D33). Su relevo dice qué comprobar el lunes 19/10.
- Los tres repos trabajan con la forma de temario-eir.

**Visto en los dailies del 19/10** (GitHub los lanzó con 7 h de retraso, a las 15:00 UTC):
- Los dos: `since_date=2026-10-14` (lunes, menos 5) y `caché leída` > 0. ePreselec con sus 3 empresas y sin anti-robots.
- Enfermería: el enricher reintenta cada día una oferta de abril del Canal de Isabel II (CODEM, enlace genérico `Canales/Ficha.aspx`, sin página que leer) y falla con «loop excedió 4 iteraciones». Gasta unas 4 llamadas al día. Sin decidir si se deja de reintentar tras N fallos.
- Docencia, testigo: 7 veces Haiku dijo SÍ y Sonnet NO (puestos universitarios y colegios fuera de España) y 1 vez Haiku NO y Sonnet SÍ (panel de expertos de las EOI de Ceuta y Melilla, solo para funcionarios y con el plazo ya cerrado). Laureano decide si esto último cuenta para abandonar la prueba.
- Docencia: el probe de Workday daba 406 (arreglado en v0.16.2) y Colejobs da 403 desde GitHub, con issue de salud abierta. Lo de Colejobs (desactivarla o darle una semana) está en el `RELEVO.md` de docencia, pendiente de Laureano.

**Por comprobar** (los puntos 1-5 ya salieron bien el 15/10; se dejan como lista de qué mirar si algo vuelve a fallar) (cómo: `MANTENIMIENTO.md` §3):
1. **UAH (v0.8.4)**: el probe de `universidades_madrid` debe salir `ok` en vigia-enfermeria. Si sale `error`, el aviso ya dirá qué listado está vacío.
2. **Comunidad de Madrid (v0.8.4)**: `comunidad_madrid … 0 errores` la mayoría de los días; algún `Read timed out` suelto puede seguir, pero ya no el 70 % de los días. Ojo: al no cortarse, ahora lee más páginas (en el CI del 14/10, 19 items en vez de 0-9) y salen más avisos de «detalle 404» y «sin fecha → today()» de ofertas viejas. Es ruido: el extractor las descarta (comprobado: solo pasó el proceso de Enfermería del Trabajo de 2025, que ya está en producción desde abril). Si algún día llega a Telegram un aviso de un proceso viejo de la Comunidad, la causa es esta. En ese CI hubo también un 404 pasajero en la página 2 de «salud laboral» (desde local responde bien).
3. **Telegram (v0.8.5)**: cuando haya avisos, el log debe tener `Telegram: mensaje enviado a N/N destinatarios`.
4. **Dashboards**: las tarjetas deben decir `AI SUMMARY (claude-sonnet-4-6)`, no `pending enrichment`.
5. El issue abierto en vigia-enfermeria («Fuentes con error en el probe») debería cerrarse cuando el probe salga limpio.

**Por dónde seguir:**
0. **Uso de la API de Anthropic** ([`specs/002-uso-api-anthropic/`](specs/002-uso-api-anthropic/tasks.md)): lunes 19/10, comprobar en el daily de los dos bots las líneas `Enricher uso:` (con `caché leída` > 0) y, en docencia, `Testigo:`. El 30/10 se decide la prueba de Haiku.
1. **v0.9.0**: en el primer daily, `since_date` debe ser hoy menos 3 (lunes: menos 5) y no deben llegar avisos de cosas ya vistas.
2. **v0.10.0**: `epreselec … 3 empresas` sin `bloqueado por el anti-robots`; si sale a diario, añadir una pausa entre empresas (D25).
3. Pendientes de cada bot en su `RELEVO.md`.
