# Tareas — 006 ¿Por qué me llega?

Spec: [`spec.md`](spec.md) · Plan y revisión adversarial (R1-R39): [`plan.md`](plan.md) · [Maquetas](https://claude.ai/artifact/GiFNFGwaQGzRu7TESJZJeP). Cada fase se puede parar sin dejar nada a medias.

## 0 · Decidir
- [x] Repasar los avisos reales como los ve ella: 19 en enfermería y 156 en docencia
- [x] Dos maquetas con avisos de este mes
- [x] Plan detallado y revisión adversarial con los datos de producción
- [x] Comentarios de Laureano del 23/12: Vigía lee las bases, qué hace cada pastilla, pastillas y efectos nuevos
- [x] Laureano elige qué se construye: **«A, luego B»** (23/12/2026), es decir H1, H2 y A, con la B después a prueba
- [x] Laureano decide qué pasa con lo que ya estaba cerrado la primera vez que se ve: **una línea al final**, como se le enseñó («Publícala», 23/12)

## 1 · La verdad (H1): se entrega sola
**Publicada el 23/12 en la v0.24.0**, después de que Laureano leyera [los avisos, antes y después](https://claude.ai/artifact/EkEM4Kw9hDdhjqPvrX1ckX) y [una copia del panel](https://claude.ai/artifact/7mgJPAvkUbG44RZjPB9emu) con los datos del 23/12.

Primero, los tests que fallan hoy:
- [x] Guardar como prueba los textos reales: San Fernando, EGOA, Las Rozas, Comunidad de Madrid, Getafe, profesorado visitante y la página de error de TES
- [x] Los 19 avisos rehechos, con su color y su primera línea: 4 verdes, los 4 que se podían pedir (R1)
- [x] Con la IA apagada, San Fernando sale hasta el 11/1/2027; sin texto, «No lo sé seguro» (R2, R3)
- [x] Con las bases de Getafe del BOCM, «Todavía no»; con su anuncio del BOE, hasta el 1 de diciembre (R31)
- [x] El chat y el panel dicen lo mismo de cada proceso, hoy y cada uno de los 60 días siguientes (R5)
- [x] Si el veredicto falla, el mensaje es idéntico al de hoy

Después, el resto:
- [x] `vigia/porque.py`: el veredicto con su calendario; la IA sola deja de poder decir «no»
- [x] Contar el plazo sin esperar a la IA, y una pasada por lo ya guardado (R2)
- [x] Apuntar si de verdad hubo texto del anuncio (R3)
- [x] `las_rozas.py` lee la tabla de detalle de cada proceso: plazo y turno (R13)
- [x] Mensaje: primera línea, para quién es lo que hay que hacer (R9), «(calculado)» (R19), requisitos corrientes y resumen al panel (R7), un aviso por proceso (R20)
- [x] Lo ya cerrado, en una línea al final; sin sonido si es lo único del día (R22)
- [x] Recordatorios que dicen para quién son
- [x] Panel: «No lo sé» como estado propio, también en el radar y la lista
- [x] **Parar y validar**: ensayo con copias de las dos bases; Laureano lee los 19 avisos rehechos y una semana de docencia antes de publicar

**Medido** con copias de las dos bases: enfermería, 20 avisos (los 19 y uno de una empresa): 4 🟢, 1 🟡, 15 ⚪️. Docencia, desde el 20/11: 34 mensajes en vez de 46 y un 41 % menos de texto. 905 pruebas en verde en Python 3.9 y 3.12, sin tocar las que había. **Sin probar**: en un teléfono y en Telegram de verdad.

**Lo que no estaba previsto:**
- **TES contesta a todo con un error de 209 letras.** La IA había resumido sus 54 ofertas sin fecha sin leer ninguna, y 18 iban a salir en verde. Ahora si se ha leído lo apunta el programa, no la IA: las 33 de docencia desde el 19/12 dicen «No lo sé seguro».
- **Lo que nadie ha podido leer**, a los 45 días dice «Seguramente ya no» en vez de seguir en duda un año. En un portal de ofertas cuentan desde que se vio: solo enseña las que siguen abiertas. Matiza el R-002.
- Un plazo vivo que no deja claro para quién es: «No lo sé seguro: pone hasta el X…». Y uno que ya había pasado al verlo no cuenta: el 15/10 tapaba el bueno.
- **Una fecha calculada no se da por cerrada hasta una semana después.** Los profesores visitantes salen contados el 24/12 y cierran el 28, porque el 7 fue festivo en Madrid: el 25 habría dicho «Ya no puedes apuntarte». Se vio después de que Laureano validara; de lo que leyó no cambia nada.
- La línea 🎯 no sale si da otra fecha que la primera línea, o una ya pasada.
- **Las Rozas sale del vigilante de cambios**: son 56 procesos en una página, y lo que cambiaba en uno llegaba como si fuera de otro.
- **Un recordatorio por proceso.** Con la v0.23.0, el 24/12 habría llegado «Cierra mañana» de la oposición de la Comunidad: acaba el 28 y es solo para aprobados.
- «Solo es información» exige que la IA lo haya dicho; ahí, y en un «no lo sé» que sí se leyó, va el resumen, para decidir si merece abrirlo.
- En el panel, «En marcha» pasa a gris: el ámbar es solo para «no lo sé».
- Dos enlaces de la misma web en un aviso se numeran, y el enlace del panel ya no llega suelto en otro mensaje.
- **Al publicar**, unos 10 minutos (la caché de GitHub Pages) un panel abierto de antes enseñaría todo cerrado. Se arregla al recargar.

## 2 · Las bases (H2)
- [ ] Guardar como prueba las bases de San Fernando, Donostia y EGOA
- [x] La fecha exacta de las subvenciones: el anuncio del BOE da su número BDNS y la ficha pública trae `fechaFinSolicitud` (profesores visitantes: 28/12, y contando salía el 24). De las 6 de docencia con ficha, 5 traen fecha y son las buenas; sin fecha, o si no cuadra con el anuncio, vale la contada
- [ ] Test: qué direcciones se pueden abrir y cuáles no; ante un rechazo, no se insiste (R35)
- [ ] Test: con las dos plazas de San Fernando delante, elige la de relevo; si dudara, ninguna (R30)
- [ ] `vigia/bases.py`: encontrarlas en el anuncio, en Convoca y en el boletín citado (BOCM y Gipuzkoa; del resto, decir cuál, número y fecha); quedarse con sus cláusulas
- [ ] La IA señala, el programa comprueba. Test: un dato cuya frase no está, o está fuera de requisitos, no sale (R33, R34)
- [ ] Primera línea con la condición; tasa, dónde se pide, examen y dónde saldrá lo siguiente, en la ficha
- [ ] Si no se han podido leer, lo dice con el motivo y el enlace; también si remiten a otras bases (R39)
- [ ] Medir el coste real con las 8 de enfermería
- [ ] Probar las bases de Ceuta y las 9 enlazadas de docencia
- [ ] **Parar y validar**: Laureano revisa los datos de las 8, cada uno al lado de su frase

## 3 · El porqué en el panel (H3, propuesta A)
- [ ] Las tres frases, con los motivos del perfil leídos al usarlos (R14, R18, R21). Test con los dos perfiles
- [ ] Las citas. Test: todo lo entrecomillado está en el original. Test: página con varias convocatorias, sin cita (R4)
- [ ] Las frases en la tabla `porques` (ya existe, de la fase 1) y su salida en `procesos.json`. Test: nada de quien recibe los avisos (R24)
- [ ] La escena: la luz, las palabras encendidas, lo no leído en ámbar; un toque la completa
- [ ] Lector de pantalla y «reducir movimiento»
- [ ] «No me cuadra», con el mensaje escrito
- [ ] «Acaba de salir, la estoy trayendo», con reintento (R6)
- [ ] En un ordenador sale una barra de desplazamiento bajo el radar: la aguja se sale de su cuadro (viene de la spec 005)
- [ ] Probarlo a 320, 360, 390, 430 y 1280 px, en los dos bots
- [ ] **Parar y validar**: Laureano lo mira en su teléfono

## 4 · El porqué en el chat (H3, propuesta A)
- [ ] Cita desplegable y enlace a la prueba; `_plain` la limpia (R16); en los reenvíos, «Ese día» (R15)
- [ ] Un mensaje de prueba, solo a Laureano
- [ ] Contar los mensajes de docencia: no más que ahora (R7)
- [ ] **Parar y validar**: una semana. ¿Ha tenido que preguntar por alguno?

## 5 · Prueba de la B (H4), solo si Laureano la elige
- [ ] Confirmar que los dos chats de enfermería son privados (R28)
- [ ] Traer el bloque de la maqueta, dejar 200 bytes libres, dos avisos por bloque y un test que mide los topes (R10, R37)
- [ ] El camino enciende el paso de ese día, también al abrirlo semanas después: la maqueta enciende siempre el primero
- [ ] Un bloque de verdad, solo a Laureano: fluidez, batería, si encoge bien y qué ve un Telegram antiguo (R25)
- [ ] **Parar y decidir**: si no va fluido, se abandona y la escena pasa al panel

## 6 · B con pastillas (H4)
- [ ] Recogida de lo que toca, también sábado y domingo; se reenvía hasta confirmarlo (R11, R27)
- [ ] Seguir: la página de lo siguiente, entre las que se revisan cada día; prometerlo solo si ya se ha leído (R32, R38)
- [ ] Preferencias por persona, con huella. Test: ningún identificador en la base ni en el panel (R26)
- [ ] Test: lo olvidado calla los pasos, nunca un plazo nuevo para apuntarse (R12)
- [ ] Dos semanas de uso, y decidir si se queda

## Al cerrar cada fase
- [ ] Suite en verde sin tocar los tests que hay: `PYTHONIOENCODING=utf-8 python -m pytest tests -q --capture=no`
- [ ] Publicar el núcleo y subir los dos bots (`MANTENIMIENTO.md` §5), con el CI en verde
- [ ] Leer el registro y el mensaje real del día siguiente (`MANTENIMIENTO.md` §3)
- [ ] Lo decidido, en `DECISIONES.md` desde la D123; cómo se toca, en `MANTENIMIENTO.md` §9; el estado, en `RELEVO.md`
