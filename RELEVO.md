# Mensaje de arranque para una sesión nueva

Abre la sesión en `C:\Users\Laureano de Tomas\proyectos\vigia-core` y pega esto:

---

Seguimos con vigia. Todo en español, también tu razonamiento y las descripciones de los comandos.

Lee, por este orden:
1. `CLAUDE.md` (mapa y reglas propias).
2. `DECISIONES.md`, sobre todo lo que lleva ❓.
3. El `RELEVO.md` del bot que toque (`vigia-enfermeria`, `vigia-docencia`): ahí están sus pendientes.
4. `MANTENIMIENTO.md`, según lo que toque.

**Dailies del 1/1/2027 y los de respaldo del 31/12, leídos: bien los cuatro.** En enfermería son los primeros con la v0.30.0.
- **Enfermería** ([53110212331](https://github.com/tragabytes/vigia-enfermeria/actions/runs/53110212331), [52994944080](https://github.com/tragabytes/vigia-enfermeria/actions/runs/52994944080)): sin novedades ni mensajes. **La línea 💶 sigue sin estrenarse**: van cero de las cinco convocatorias. El BOCM y la web de la Comunidad cortaron varias veces. El 31 se quedaron sin leer los BOCM del 29 y del 30; hoy ya están, menos dos anuncios del 30, que se vuelven a pedir solos. Leídos aparte, ninguno es de enfermería. AENA, en mantenimiento.
- **Docencia** ([53110717062](https://github.com/tragabytes/vigia-docencia/actions/runs/53110717062), [52993761908](https://github.com/tragabytes/vigia-docencia/actions/runs/52993761908)): una oferta nueva de TES, en Kenia, avisada. Las diez fuentes, sin errores. Comprobado lo que quedaba de la v0.29.0: los cuatro plazos de TodoELE se corrigieron el 29/12 por la tarde ([52558710753](https://github.com/tragabytes/vigia-docencia/actions/runs/52558710753)).
- **El BOE también anuncia plazas en «otros anuncios oficiales»** (sección 5B). El núcleo mira sus títulos, pero no los abre: solo abre los de las secciones 2A, 2B y 3. Las del Banco de España salieron ahí con un título que no nombra la enfermería, y llegaron un día después por la web del Colegio. **Laureano, 1/1: no es necesario abrirlos.** Repasados los 18.138 de 2026: de enfermería, solo ese.

**Dailies del 31/12, leídos: bien los dos**, con la v0.29.0.
- **Docencia** ([52928340202](https://github.com/tragabytes/vigia-docencia/actions/runs/52928340202)): una oferta nueva, de TES. El BOE no conectó; el del 31, mirado desde aquí, no convoca nada de profesorado.
- **Enfermería** ([52927719809](https://github.com/tragabytes/vigia-enfermeria/actions/runs/52927719809)): sin novedades. No conectaron el BOCM del 31 ni cuatro anuncios del 30; leídos desde aquí, ninguno es de enfermería. La web de datos del Ayuntamiento de Madrid (`datos.madrid.es`) falla desde el 30/12, también desde un ordenador normal; antes, en diciembre, solo el 24.
- Los del 30/12, también bien: ese día llegó el Banco de España.

**Publicado el 31/12 por la mañana: v0.30.0**, cuánto se cobra y qué tipo de plaza es ([spec 006, historia 5](specs/006-por-que-me-llega/sueldo-y-tipo-de-plaza.md); D173-D184). Solo en enfermería, después de que Laureano viera [los avisos](https://claude.ai/artifact/5DYGzxnot1v7nebhkq2yxe) («Publícala»): núcleo [#120](https://github.com/tragabytes/vigia-core/pull/120) y [enfermería #85](https://github.com/tragabytes/vigia-enfermeria/pull/85). Docencia sigue en la v0.29.0. Es lo que hubo que preguntar en la semana de «¿Por qué me llega?», por el aviso del Banco de España.
- **El panel, rehecho sin avisar a nadie** ([52947234770](https://github.com/tragabytes/vigia-enfermeria/actions/runs/52947234770)): las cinco que no han cerrado dicen lo mismo que en el ensayo. SERMAS, 32.134,80 € según la tabla oficial de 2026; Banco de España, «lo dan en su web»; San Fernando, «Las bases no dan la cifra»; Ministerio, «Las bases no dicen el sueldo»; la oferta de ePreselec, «No he podido averiguar». Además solo cambia la ficha del Banco, que ya tiene leídas sus bases. Visto en la web, en tamaño de móvil y sin fallos.
- **La línea 💶 sale en el aviso de una convocatoria nueva**, no en los recordatorios de las que ya se avisaron: esas la llevan en el panel.
- **Qué mirar**, en las cinco convocatorias siguientes: en el registro, `sueldo: <título> → <lo que dice>`, y compararlo con sus bases. **Si sale mal una sola cifra, se quitan las cifras** (`MANTENIMIENTO.md` §9).
- **Sin probar**: cómo se ve en un Telegram de verdad.

Lo siguiente, con fecha:
- **La fase 5 de la [spec 006](specs/006-por-que-me-llega/tasks.md)**, la prueba de la B, va después de las cinco convocatorias de arriba.
- **Hacia el 9/2/2027** sale la tabla de sueldos de 2027: cómo se cambia, en `MANTENIMIENTO.md` §9.
- **SPMAS ha cambiado de portal** (visto el 30/12): su dirección de ePreselec lleva a `spmas.viterbit.site`, y el bot dice «0 ofertas, 0 errores» como si nada. No se ha perdido ningún aviso: de sus 13 ofertas de ese día, ninguna es de enfermería, fija y en Madrid. Sin arreglar: leer el portal nuevo, y que un portal que se muda salga como avería.
- **Vistas el 31/12 y sin arreglar, dos cosas que no han costado ningún aviso de estos meses**:
  - El lector de PDF (`leer_documento`) no junta las palabras que el BOCM parte **en mayúsculas**. De octubre a diciembre, 20 convocatorias se quedan sin fecha de cierre; ninguna está en los avisos de los dos bots. El otro lector (`extract_pdf_text`, con el que se decide si un anuncio interesa) no junta ninguna, pero no ha perdido nada: en 604 PDF de esos meses, los dos bots eligen lo mismo con las palabras partidas y enteras.
  - Enfermería no lee [la página de Defensa](https://www.defensa.gob.es/portalservicios/procesos/personalestatutario/PROCESO_SELECTIVO_PERSONAL_ESTATUTARIO_TEMPORAL_HCD_MADRID/) con los puestos temporales del Hospital Gómez Ulla, que no salen en los boletines. En noviembre de 2025 hubo ahí uno de Enfermería del Trabajo. Contesta desde GitHub: probado el 31/12, con una de cinco peticiones cortada.
- **El 1 de enero es el primer cambio de año de los dos bots.** Mirado en el código el 31/12, y no depende de él nada de lo que se lee: el número del BOCM no se usa, los festivos se calculan y la Universidad de Alcalá se lee con todas sus pestañas. **El daily del 1, bien. Qué mirar** en el del lunes 4: que el BOE y el BOCM se lean como siempre.
- **Falta que Laureano elija**: ocho mejoras, con su utilidad medida en seis meses, en la [spec 007](specs/007-proximas-mejoras/resultados.md). El calendario y ordenar las ofertas de español, publicados el 29/12.
- **TES se queda** en docencia (Laureano, 29/12; D160). Cerrada la prueba del 8/1.
- **PENDIENTE, lo pide Laureano (29/12): revisar la arquitectura, porque se depende mucho de GitHub.** El análisis, con datos, en la [spec 011](specs/011-arquitectura/spec.md). De sus opciones, hechas la 1 y la 2 (v0.29.0, D167-D172); **falta que elija** sobre la 3 (servidor en España), la 4 (buzón de alertas) y la 5 (búsqueda semanal). Lo que hoy cuelga de GitHub:
  - **El daily de cada bot** corre en Actions; lo lanza a las 9:00 un servicio externo (D60).
  - **La base de datos** es un fichero en la rama `state`.
  - **Los paneles** los sirve Pages. Con cuenta gratuita, solo desde repos públicos.
  - **El núcleo** se descarga en cada daily desde este repo, por etiqueta y sin clave. **Hacerlo privado pararía los dos bots.**
  - **Las claves** de Telegram y de la IA están en sus secretos. Claude no puede crearlos desde la nube.
  - **De ahí sale que todo sea público**: código, relevos, base y paneles.
  - Preguntas para empezar: qué molesta más (que sea público, tener que tocar GitHub, o que falle GitHub) y cuánto se quiere gastar y mantener.
- **Lo que no encaja, en una línea** ([spec 010](specs/010-lo-que-no-encaja/spec.md)): encendido en docencia el 29/12, con la lista en su `daily.yml` (D166).
- **1/9/2027**: primer aviso del [calendario](specs/009-calendario/spec.md). La [spec 008](specs/008-callar-un-proceso/spec.md) (callar un proceso), aparcada el 29/12.
- **En marzo de 2027**: volver a mirar las bolsas de interinos de otras comunidades (spec 007).
- **Hacia el lunes 18/1/2027**: mirar E-002 y E-004 de la [spec 003](specs/003-fijo-y-empresa-final/tasks.md), ya cerrada.
- **Esperan a Laureano**: la clave de InfoJobs, y probar el panel en su teléfono.
- **La próxima vez que una fuente se averíe**: que el título de la incidencia diga cuál es. Con los datos del 25/12, el ensayo da «🔴 ISCIII lleva 3 días sin leerse».

**Dailies del 28/12, leídos: bien los dos** (docencia [52253310651](https://github.com/tragabytes/vigia-docencia/actions/runs/52253310651), enfermería [52252615575](https://github.com/tragabytes/vigia-enfermeria/actions/runs/52252615575)).
- **Docencia**: seis ofertas nuevas de español en el extranjero y los dos recordatorios esperados: los profesores visitantes, que cierran hoy, y Secundaria en la Generalitat Valenciana, mañana. TES se vuelve a leer (27 ofertas), y las cuatro que se han probado abren.
- **BOCM**: docencia no pudo leer el del 26/12 y lo volverá a pedir. Enfermería sí lo leyó. Su sumario, mirado a mano, no trae nada de profesorado.
- **Enfermería**: sin novedades. AENA contesta otra vez. Salió el recordatorio de la oposición de la Comunidad, que acaba hoy: es solo para aprobados, y así lo dice, como pide la spec 006.
- **Cerrada la [spec 003](specs/003-fijo-y-empresa-final/tasks.md)** (Laureano, 28/12).

**Publicado el 26/12 por la tarde: v0.27.4** (D158-D159), solo en enfermería: **el ISCIII, desactivado** («Desactívalo», Laureano). Núcleo [#111](https://github.com/tragabytes/vigia-core/pull/111) y [enfermería #79](https://github.com/tragabytes/vigia-enfermeria/pull/79). Docencia sigue en la v0.27.3: no lo leía.
- **Por qué**: desde el 23/12 por la tarde su web rechaza a GitHub, con «Error al acceder al recurso» en todas las páginas, y desde un ordenador normal abre. No es el lector, y no se fuerza.
- **No se ha perdido nada**: lo último de esa página es del 27/8/2026, y desde abril no había dado ningún aviso. Lo que publique en el BOE llega por el BOE. Si abre una bolsa y solo la anuncia en su web, el bot no se entera.
- **Panel rehecho sin avisar a nadie** ([51984953042](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51984953042)): 15 fuentes, el ISCIII ya no sale entre las que fallan y las convocatorias son las mismas. Cerrada la [#76](https://github.com/tragabytes/vigia-enfermeria/issues/76). El panel antiguo (`clasico.html`) lo sigue enseñando averiado hasta el daily del lunes 28.

**Publicado el 26/12: v0.27.3** (D154-D157), en los dos bots, pedido por Laureano («Ve hasta el final con todo ello»): núcleo [#108](https://github.com/tragabytes/vigia-core/pull/108), [docencia #83](https://github.com/tragabytes/vigia-docencia/pull/83) y [enfermería #78](https://github.com/tragabytes/vigia-enfermeria/pull/78). Ni el panel ni los avisos cambian.
- **El núcleo ya tiene pruebas automáticas en cada PR** (`tests.yml`, unos dos minutos): la suite en Python 3.9 y el panel abierto en un navegador de verdad. Vuelto a poner a propósito el fallo del 22/12, lo detectan. No cubren Safari ni un teléfono real.
- **El correo de una avería dice en el asunto qué fuente es.**
- **Los tests ya no salen a internet**: algunos pedían páginas de verdad, y desde GitHub se quedaban colgados.

**Dailies de respaldo del 25/12 por la tarde, leídos el 26/12: bien los dos** (docencia [51805670716](https://github.com/tragabytes/vigia-docencia/actions/runs/51805670716), enfermería [51806940681](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51806940681)).
- **Docencia**: dos ofertas nuevas de TodoELE, Casablanca (13/1) y Texas (15/1), las primeras desde la v0.27.1. **Sus enlaces para apuntarse están enteros y abren**, aunque TodoELE los escribe recortados. Las diez fuentes, sin errores.
- **Enfermería**: sin novedades. No se leyeron el ISCIII, AENA (en mantenimiento, también el 26/12) ni el mismo PDF del BOCM del 23/12, el de Griñón.
- **Cerrada la D132**: no se lee sedelectronica.es.

**Publicado el 25/12 por la mañana: v0.27.2** (D153), en el núcleo y en docencia, con el visto bueno de Laureano («Adelante»): núcleo [#104](https://github.com/tragabytes/vigia-core/pull/104) y [docencia #80](https://github.com/tragabytes/vigia-docencia/pull/80). Si una oferta da la misma dirección para las bases y para apuntarse, sale como «Inscribirme» en el panel y como «Inscripción» en el mensaje. Son 8 ofertas abiertas de TodoELE; en pantalla no cambia nada más. El panel se rehízo sin avisar a nadie ([51755275472](https://github.com/tragabytes/vigia-docencia/actions/runs/51755275472)). Enfermería sigue en la v0.27.1: no tiene ninguna oferta así.

**Dailies del 25/12, leídos: bien los dos, los primeros con la v0.27.1** (runs: enfermería [51751643945](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51751643945), docencia [51752293867](https://github.com/tragabytes/vigia-docencia/actions/runs/51752293867)).
- **Docencia**: ningún aviso nuevo y un recordatorio, el «Cierra en 3 días» de los profesores visitantes, el primero de verdad con «¿Por qué me llega?». Telegram lo aceptó con su formato. Las diez fuentes, sin errores.
- **Enfermería**: sin novedades y sin mensaje. No se leyeron AENA (en mantenimiento), el ISCIII (un error suyo desde el 23 por la tarde; a los tres días se abrió sola la incidencia [#76](https://github.com/tragabytes/vigia-enfermeria/issues/76), y a media mañana su web ya se leía) ni un PDF del BOCM del 23/12, mirado desde aquí: una plaza de auxiliar administrativo en Griñón.
- **La web de TES está cerrada por Navidad y vuelve el 27/12.** Hasta entonces no abren los enlaces de sus 45 ofertas del panel de docencia. De ahí eran dos de los cinco que no contestaban la noche del 24.

**Publicado el 24/12 a última hora: v0.27.1**, los enlaces para apuntarse, enteros (D150-D152), en los dos bots. Lo pidió Laureano antes de irse a dormir («Arregla los enlaces cortados de docencia»): núcleo [#101](https://github.com/tragabytes/vigia-core/pull/101), [docencia #79](https://github.com/tragabytes/vigia-docencia/pull/79) y [enfermería #75](https://github.com/tragabytes/vigia-enfermeria/pull/75). TodoELE y el BOCM escriben recortadas las direcciones largas, y la IA copiaba la recortada, le ponía el final a ojo o no daba ninguna.
- **Docencia, reparada esa noche** al rehacer el panel, sin avisar a nadie ([51679440539](https://github.com/tragabytes/vigia-docencia/actions/runs/51679440539)): 54 avisos abiertos tienen ya el enlace bueno (se había dicho que eran 7). En el panel son 50 fichas: 38 no tenían «Inscribirme» y 12 llevaban a un error o a otra página. No cambia nada más. Abiertos los 89 enlaces del panel, van 83; de los otros seis, cinco son webs que no contestan o no dejan entrar a un programa, y uno es una errata del propio BOE.
- **Enfermería**: ninguno estaba mal, y su panel no cambia.
- **Comprobado** el 25/12 por la tarde: los dos primeros avisos nuevos de TodoELE llevan el enlace de la oferta, y entero. Los mensajes ya mandados se quedan como estaban. Lo que queda de los enlaces, en «Visto de paso» de [`tasks.md`](specs/006-por-que-me-llega/tasks.md).

**Publicado el 24/12 por la noche: v0.27.0**, el porqué dentro de cada aviso de Telegram (la fase 4 de la spec 006, D145-D149), en los dos bots y con el visto bueno de Laureano («Publícalo en los dos bots»): núcleo [#99](https://github.com/tragabytes/vigia-core/pull/99), [docencia #77](https://github.com/tragabytes/vigia-docencia/pull/77) y [enfermería #74](https://github.com/tragabytes/vigia-enfermeria/pull/74). Los dos paneles se rehicieron esa noche, sin avisar a nadie: cambian las respuestas previstas y nada más (27 en docencia y 6 en enfermería, D148). **Qué mirar**: los primeros mensajes de verdad, que la cita llega plegada y que «Enséñamelo en el anuncio» abre su ficha. Tocan, como poco, el viernes 25 en docencia («Cierra en 3 días», los profesores visitantes) y el lunes 28 en los dos: «Cierra HOY» de esos mismos y, en enfermería, el de la elección de destino de la Comunidad. **Sin probar**: cómo se ve en un teléfono y un reenvío «Con retraso» de verdad. Hasta el 31/12, una semana de uso; después, la fase 5, la prueba de la B: [`tasks.md`](specs/006-por-que-me-llega/tasks.md). [Cómo llega cada día](https://claude.ai/artifact/LPh1iu6MbcRjbYDk5MZy7r).

**Publicado el 24/12 por la tarde: v0.26.0**, en los dos bots, con el visto bueno de Laureano («Publícalo todo en los dos bots»): núcleo [#97](https://github.com/tragabytes/vigia-core/pull/97), [docencia #76](https://github.com/tragabytes/vigia-docencia/pull/76) y [enfermería #73](https://github.com/tragabytes/vigia-enfermeria/pull/73). Trae «¿Por qué me llega?» en cada ficha del panel (la propuesta A, D142-D144) y el BOE y el BOCM contados boletín a boletín (D141); docencia lleva además su BOCM por días y sus propios motivos. Arregla también que el panel se quedara en negro donde el navegador no deja guardar nada, que venía de la v0.22.0. Los dos paneles se rehicieron esa tarde, sin avisar a nadie: se releyeron de golpe los 30 anuncios vivos de docencia y los 20 de enfermería, y las respuestas son las del ensayo (Las Rozas, de momento, solo enseña su título). **Sin probar**: un teléfono de verdad. «No me cuadra» llega bien a la página de Telegram; falta mandarlo desde un móvil.
- **Primera lectura de docencia con ella**, el 24/12 a las 16:09 ([51611699188](https://github.com/tragabytes/vigia-docencia/actions/runs/51611699188)): ningún aviso nuevo y un recordatorio, el «Cierra en 4 días» de los profesores visitantes. El BOCM no contestó en tres de sus cuatro días, y el panel lo dice. Esa mañana sí se habían leído: la cuenta de boletines empezó esa tarde y no lo sabe. Se corrige sola en cuanto contesten.
- **Primera lectura de enfermería con ella**, a las 16:23 ([51613964133](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51613964133)): ningún aviso, y mala tarde de conexiones desde GitHub. No contestaron el BOE (ninguno de sus cuatro días), el BOCM (tres de cuatro), el Ayuntamiento de Madrid ni el ISCIII, la página de Las Rozas llegó vacía, y duró 22 minutos en vez de 11. El panel los nombra todos. Por el mismo estreno cuenta de más: el BOE de esos días se había leído por la mañana, y el BOCM del 22 y el 23, en días anteriores. El único sin leer es el BOCM del 24/12, mirado desde aquí: 15 anuncios, todos convenios.
- **Qué mirar**: que Las Rozas enseñe también su plazo y «Promoción Interna», que salen al leer su web (el 24/12 llegó vacía), y cuánto dura la lectura si el BOCM falla varios días seguidos: los boletines pendientes se suman, y cada PDF que no contesta cuesta casi dos minutos.

**Estado (22/12).** Revisión nocturna (spec 004) publicada en la v0.19.0, y lo que contestó Laureano por la mañana en la **v0.20.0** (D93-D98): mensaje claro en los dos bots; en enfermería, varias especialidades, seguimiento 365 días, calendario del Canal y plazas sin especialidad; en docencia, 18 ofertas de TES rescatadas. **Todo desplegado**: núcleo [#79](https://github.com/tragabytes/vigia-core/pull/79) con su etiqueta, [docencia #65](https://github.com/tragabytes/vigia-docencia/pull/65) y [enfermería #64](https://github.com/tragabytes/vigia-enfermeria/pull/64), con el CI en verde.

**Dailies del 23/12, leídos: bien los dos, con la v0.22.3 y la IA funcionando** (runs: enfermería [51281687293](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51281687293), docencia [51282529570](https://github.com/tragabytes/vigia-docencia/actions/runs/51282529570); los lanzó cron-job.org a las 08:00 y 08:05 UTC). Revisado en tres sesiones, con el mismo resultado:
- **EGOA** (BOE-A-2026-26700): avisada y corregida, 31 plazas de Enfermería y cierre el 21/1/2027. Contado a mano (20 días hábiles desde el 22/12, sin el 25/12, el 1/1 ni el 6/1), coincide; la IA decía el 22.
- **Avisos del 22/12 que salieron sin IA**: resumidos 3 de 4 en enfermería y 20 de 21 en docencia.
- **Fuentes**: BOE, Las Rozas y Universidades, que fallaron el 22/12 en enfermería, se leen sin errores. En docencia, ninguna falló (BOE 72, BOCM 13, TES 25, TodoELE 36). Solo falló **el BOCM en enfermería** (abajo).
- **Avisos nuevos**: en enfermería, Las Rozas (2 plazas de DUE, solo promoción interna, D105). En docencia, 32 nuevos, 6 descartados y 7 mensajes; 30 son de TodoELE, que publica por tandas: no es un fallo.
- **Panel**: 20 procesos vivos en enfermería y 127 en docencia. Fichas escritas: 3 y 40, ninguna fallida.
- **Issues #58 y #64**: cerradas solas el 22/12 (15:39 y 15:23 UTC). Ninguna de salud abierta.
- **Telegram**: Laureano confirma que los mensajes llegan bien, con el formato nuevo y «Ver en el panel».
- **Listados de interinos**: no salió `listado del … con N especialidades`, y es correcto. No había listado nuevo: el vigilante de páginas vio que se quitaban dos enlaces, y esa vía no abre los PDF. La línea saldrá cuando RRHH publique una novedad de «nuevos aspirantes admitidos».
- **Fallo encontrado y arreglado en la v0.23.0** (D121, D122): las 18 ofertas de TES se habían quedado sin su plazo.

**Publicado el 23/12 por la mañana: v0.23.0** (D121, D122), en el núcleo ([#90](https://github.com/tragabytes/vigia-core/pull/90)) y en los dos bots ([docencia #71](https://github.com/tragabytes/vigia-docencia/pull/71), [enfermería #69](https://github.com/tragabytes/vigia-enfermeria/pull/69)), con el CI en verde. No queda nada a medias.

**Dailies del 24/12, leídos: bien los dos, los primeros de la mañana con la v0.24.0** (runs: enfermería [51541120190](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51541120190), docencia [51541880514](https://github.com/tragabytes/vigia-docencia/actions/runs/51541880514)). También corrieron los de respaldo del 23/12 por la tarde ([51369003492](https://github.com/tragabytes/vigia-enfermeria/actions/runs/51369003492), [51366362955](https://github.com/tragabytes/vigia-docencia/actions/runs/51366362955)).
- **Enfermería**: sin novedades y sin mensaje. **No llegó «Cierra mañana» de la oposición de la Comunidad.** San Fernando ya tiene resumen y nombre, «Enfermero/a, laboral fijo (relevo)», y cierra el 11/1; Las Rozas dice «acabó el 25 de marzo de 2025».
- **Docencia**: 6 novedades en un mensaje, todas con su fecha. Las 18 de TES se resumieron otra vez sin repetirse, y no quedan fichas sin escribir. El 23/12 a las 16:24 salió «Cierra mañana» de los profesores visitantes, con la fecha contada (abajo).
- **El BOCM no conectó desde GitHub** en enfermería con ninguno de los tres días. El 22 y el 23 se habían leído la víspera por la tarde, y el del 24 lo he mirado desde aquí: 15 anuncios, todos convenios, nada de empleo. **Pero el panel dice que el BOCM se ha leído, y no es verdad**: basta con que un día de los que se piden traiga algo (el 21) para dar por buena la lectura, aunque fallen los demás (`lecturas` y `con_datos` en `main.py`). Así tampoco cuenta para la issue de los 3 días. Arreglado el mismo día, en la v0.26.0 (D141).
- **Las Rozas** contestó con la página vacía: se apunta como fallo, no como «ya no hay».

**Spec 006, en construcción** (23/12): «¿Por qué me llega este aviso?». Laureano eligió «A, luego B». **La fase 1 se publicó ese día en la v0.24.0** (D123-D129), después de que leyera [los avisos, antes y después](https://claude.ai/artifact/EkEM4Kw9hDdhjqPvrX1ckX): núcleo [#92](https://github.com/tragabytes/vigia-core/pull/92), [docencia #73](https://github.com/tragabytes/vigia-docencia/pull/73) y [enfermería #71](https://github.com/tragabytes/vigia-enfermeria/pull/71). Los dos paneles se republicaron por la tarde, sin avisar a nadie, y dicen lo mismo que el ensayo que validó (Las Rozas da otro motivo para el mismo «ya no» hasta que el daily lea su web). Estado: [`tasks.md`](specs/006-por-que-me-llega/tasks.md).
- **La fase 2, leer las bases, se publicó el 24/12 en la v0.25.0**, en los dos bots (D131-D140: núcleo [#96](https://github.com/tragabytes/vigia-core/pull/96), [docencia #75](https://github.com/tragabytes/vigia-docencia/pull/75) y [enfermería #72](https://github.com/tragabytes/vigia-enfermeria/pull/72)), después de que Laureano revisara [cada dato al lado de su frase](https://claude.ai/artifact/Mt8Zp9A16XqL93H3Mqo4MJ). En enfermería se leen 6 de 8, y en docencia, 8 de 11. Los paneles se rehicieron ese día, y ahí se leyó de golpe lo que había abierto: San Fernando ya dice «si tienes permiso de conducir clase B» y lo que cuesta, y Melilla (docencia) está en gris. **Qué mirar en los dailies**: en el log, `bases: N leídas de M`.
- **v0.24.2** (24/12), solo en el núcleo y en docencia: la fecha de una subvención sale de la ficha oficial que cita el anuncio, y si ya se había recordado otra, se avisa de la buena (D130). Los profesores visitantes pasan del 24 al **28/12** (a las 15:00: la hora no la dice el bot). El 24 por la tarde le llegó a docencia «Cierra en 4 días». **Qué mirar**: «Cierra HOY» el 28. La v0.24.1 no llegó a ningún bot. Enfermería no tiene subvenciones y sigue en la v0.24.0.

**De Laureano**: usar el panel unos días en el teléfono y ver que «Ver en el panel», desde Telegram, abre la convocatoria correcta.

**Publicado el 22/12 por la tarde: v0.21.0** (D99-D108), en los dos bots. Trae la issue de salud solo por averías, la EGOA, el prompt de docencia, la promoción interna sin descartar, el panel sin las cuatro fuentes que no leen nada y el primer cambio de una página explicado. Laureano pidió no esperar a los dailies del 23/12.
- **En febrero**: quitar `volver_a_preguntar` del perfil de enfermería.

**Publicado el 22/12 por la noche: v0.22.3, el panel nuevo para el móvil** (spec 005, D109-D120), en los dos bots: <https://tragabytes.github.io/vigia-enfermeria/> y <https://tragabytes.github.io/vigia-docencia/>. El de antes sigue en `clasico.html`. Cómo funciona y cómo se toca: `MANTENIMIENTO.md` §9. Falta: que Laureano lo use una semana, verlo en un teléfono de verdad (las pruebas son con el navegador emulándolo) y lo que está sin marcar en `specs/005-panel-movil/tasks.md`.

**La API de Claude estuvo sin saldo el 22/12** desde las 16:03; a las 17:39 ya contestaba. Los dailies de esa tarde (horario de respaldo de GitHub, v0.22.1) avisaron sin resumen ni filtro. Las fichas del panel se escribieron luego con la IA real, sin fallos (D114).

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
- **Spec 003, cerrada el 28/12** ([`specs/003-fijo-y-empresa-final/`](specs/003-fijo-y-empresa-final/tasks.md)): a la mujer de Laureano le llegaban decenas de avisos de SPMAS, todos temporales y casi todos repetidos. v0.17.0 corta las repeticiones de ePreselec, quita los contratos temporales sueltos (las bolsas e interinidades públicas siguen), deja de leer Fraternidad-Muprespa y de SPMAS solo lee «Empresa cliente» (D40-D47). Su `tasks.md` dice qué comprobar en el primer daily.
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
