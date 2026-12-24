# Tareas — 006 ¿Por qué me llega?

Spec: [`spec.md`](spec.md) · Plan y revisión adversarial (R1-R39): [`plan.md`](plan.md) · [Maquetas](https://claude.ai/artifact/GiFNFGwaQGzRu7TESJZJeP). Cada fase se puede parar sin dejar nada a medias.

## 0 · Decidir
- [x] Repasar los avisos reales como los ve ella: 19 en enfermería y 156 en docencia
- [x] Dos maquetas con avisos de este mes
- [x] Plan detallado y revisión adversarial con los datos de producción
- [x] Comentarios de Laureano del 23/12: Vigía lee las bases, qué hace cada pastilla, pastillas y efectos nuevos
- [x] Laureano elige qué se construye: **«A, luego B»** (23/12/2026), es decir H1, H2 y A, con la B después a prueba
- [x] Laureano decide qué pasa con lo que ya estaba cerrado la primera vez que se ve: **una línea al final**, como se le enseñó («Publícala», 23/12)

## 1 · La verdad (H1)
**Publicada el 23/12 en la v0.24.0**, después de que Laureano leyera [los avisos, antes y después](https://claude.ai/artifact/EkEM4Kw9hDdhjqPvrX1ckX) y [una copia del panel](https://claude.ai/artifact/7mgJPAvkUbG44RZjPB9emu). Sus 15 tareas, cerradas (R1-R3, R5, R7, R9, R13, R19, R20, R22, R31). Lo decidido y lo que apareció al construirla: D123-D130.

**Medido**: enfermería, 20 avisos (los 19 y uno de una empresa): 4 🟢, 1 🟡, 15 ⚪️. Docencia, desde el 20/11: 34 mensajes en vez de 46 y un 41 % menos de texto. **Sin probar**: en un teléfono y en Telegram de verdad.

- La línea 🎯 no sale si da otra fecha que la primera línea, o una ya pasada.
- «Solo es información» exige que la IA lo haya dicho; ahí, y en un «no lo sé» que sí se leyó, va el resumen.
- **Al publicar**, unos 10 minutos (la caché de GitHub Pages) un panel abierto de antes puede enseñar datos viejos. Se arregla al recargar.

## 2 · Las bases (H2)
**Construida el 24/12 en la rama `spec-006-las-bases`, sin publicar**: falta que Laureano la valide. Lo decidido, D131-D140.
- [x] Guardar como prueba las bases de San Fernando, Donostia y EGOA
- [x] La fecha exacta de las subvenciones: **publicada en la v0.24.2** (D130)
- [x] Test: qué direcciones se pueden abrir y cuáles no; ante un rechazo, no se insiste (R35)
- [x] Test: con las dos plazas de San Fernando delante, elige la de relevo; si dudara, ninguna (R30)
- [x] `vigia/bases.py`: encontrarlas en el anuncio, en la dirección que escribe, en Convoca, en la ficha de la subvención y en el boletín citado (BOCM y Gipuzkoa, y el BOE si corrige una convocatoria suya; del resto, decir cuál, número y fecha). `vigia/clausulas.py`: quedarse con sus cláusulas
- [x] `vigia/leer_bases.py`: la IA señala, el programa comprueba. Test: un dato cuya frase no está, o está fuera de requisitos, no sale (R33, R34)
- [x] Primera línea con la condición; tasa, dónde se pide, examen y dónde saldrá lo siguiente, en la ficha, cada dato con su frase
- [x] Si no se han podido leer, lo dice con el motivo y el enlace; también si remiten a otras bases (R39)
- [x] Medir el coste real: 3,1 céntimos de dólar por convocatoria en enfermería y 0,3 en docencia
- [x] Probar las bases de Ceuta y las de docencia
- [ ] **Parar y validar**: Laureano revisa los datos de las 8, [cada uno al lado de su frase](https://claude.ai/artifact/Mt8Zp9A16XqL93H3Mqo4MJ). La ficha, en la [copia del panel](https://claude.ai/artifact/7mgJPAvkUbG44RZjPB9emu), ya con las bases

**Medido** el 24/12 con la IA real y los datos de producción, cinco ensayos:
- **Enfermería, 6 leídas de 8** (E-002 pedía 6). Getafe solo publica un extracto en el BOCM y su sede no abre; las de Ceuta salen en su boletín. Las dos dicen dónde están. **Docencia, 8 de 11**: faltan Navarra (no abre), la Generalitat Valenciana (su boletín) y Castilla y León (no dice dónde).
- **Cuatro avisos cambian de color**, los cuatro de verde a gris: la Orden 585 de Sanidad, el acceso a catedráticos de Madrid, el panel de expertos de las Escuelas de Idiomas y el de Melilla del 24/12 eran solo para funcionarios. Donostia dice el euskera y San Fernando el carné. Cádiz cerraba el 31 de julio, no el 1 de agosto.
- 1175 pruebas en verde en Python 3.9 y 3.12, sin tocar las que había antes de esta fase, y las de los dos bots.

**Lo que no estaba previsto:**
- **La IA copia bien las frases y falla en el dato**: calla una opción («… o de Catedráticos»), toma por requisito lo que libra de otro (un máster, en China) o clasifica lo mismo de dos formas en dos ensayos. Lo que no cuadra con su frase no se dice en corto: se enseña la frase (D133, D134).
- **Casi ningún ayuntamiento publica las bases en el BOCM**: el anuncio manda a su web, a la portada de empleo. Llegar a ellas es un clic más que el R-012 no permite. Lo decide Laureano (D132).
- **El BOCM no contesta muchos días desde GitHub**: entonces se dice en qué boletín están y se repite al día siguiente, hasta cinco (D137).
- Los PDF traen sellos girados, números de página en mitad de las frases y direcciones cortadas con «...».

**Visto de paso, sin hacer:**
- Si una convocatoria cambia su plazo, los recordatorios ya enviados con el de antes tapan los del nuevo. Con las subvenciones ya está resuelto (D130); en lo demás, no.
- En docencia, los concursos de traslados de Madrid y de Castilla y León se juntan en uno (cerrados en noviembre).
- El BOCM puede pasar días sin leerse y el panel decir que sí (`RELEVO.md`).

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
