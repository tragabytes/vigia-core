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
**Publicada el 24/12 en la v0.25.0**, después de que Laureano revisara [cada dato al lado de su frase](https://claude.ai/artifact/Mt8Zp9A16XqL93H3Mqo4MJ) («Adelante con todo»). Sus 12 tareas, cerradas (R30, R33-R35, R39). Lo decidido, D131-D140.

**Medido** el 24/12 con la IA real y los datos de producción, cinco ensayos:
- **Enfermería, 6 leídas de 8** (E-002 pedía 6). Getafe solo publica un extracto en el BOCM y su sede no abre; las de Ceuta salen en su boletín. Las dos dicen dónde están. **Docencia, 8 de 11**: faltan Navarra (no abre), la Generalitat Valenciana (su boletín) y Castilla y León (no dice dónde).
- **Coste**: 3,1 céntimos de dólar por convocatoria en enfermería y 0,3 en docencia.
- **Cuatro avisos cambian de color**, los cuatro de verde a gris: la Orden 585 de Sanidad, el acceso a catedráticos de Madrid, el panel de expertos de las Escuelas de Idiomas y el de Melilla del 24/12 eran solo para funcionarios. Donostia dice el euskera y San Fernando el carné. Cádiz cerraba el 31 de julio, no el 1 de agosto.

**Lo que no estaba previsto:**
- **La IA copia bien las frases y falla en el dato**: calla una opción («… o de Catedráticos»), toma por requisito lo que libra de otro (un máster, en China) o clasifica lo mismo de dos formas en dos ensayos. Lo que no cuadra con su frase no se dice en corto: se enseña la frase (D133, D134).
- **Casi ningún ayuntamiento publica las bases en el BOCM**: el anuncio manda a la portada de empleo de su web. El clic más está medido y no construido (D132).
- **El BOCM no contesta muchos días desde GitHub**: entonces se dice en qué boletín están y se repite al día siguiente, hasta cinco (D137).

**Visto de paso, sin hacer:**
- Si una convocatoria cambia su plazo, los recordatorios ya enviados con el de antes tapan los del nuevo. Con las subvenciones ya está resuelto (D130); en lo demás, no.
- En docencia, los concursos de traslados de Madrid y de Castilla y León se juntan en uno (cerrados en noviembre).
- ~~El BOCM puede pasar días sin leerse y el panel decir que sí.~~ Hecho en la v0.26.0 (D141).

## 3 · El porqué en el panel (H3, propuesta A)
**Publicada el 24/12 en la v0.26.0**, con el visto bueno de Laureano («Publícalo todo en los dos bots»). Lo decidido, D142-D144.
- [x] Las tres frases, con los motivos del perfil leídos al usarlos (R14, R18, R21). Test con los dos perfiles
- [x] Las citas. Tests: todo lo entrecomillado está en el original; de una página con varias convocatorias, nada (R4)
- [x] Las citas, guardadas; las frases, en `procesos.json`. Test: nada de quien recibe los avisos (R24)
- [x] La escena: la luz, las palabras encendidas, lo no leído en ámbar; un toque la completa
- [x] Lector de pantalla y «reducir movimiento»
- [x] «No me cuadra», con el mensaje escrito
- [x] Una convocatoria que acaba de salir se abre sola en cuanto llega, con reintento durante tres minutos (R6)
- [x] La barra de desplazamiento bajo el radar (viene de la spec 005)
- [x] Probado a 320, 360, 390, 430 y 1280 px, en los dos bots: las 335 convocatorias, una a una, caben
- [x] **Parar y validar**: visto bueno de Laureano el 24/12

**Medido**: las cuatro respuestas de las maquetas salen con sus palabras (E-003). Los datos pasan de 8 a 9 KB en enfermería y de 38 a 41 en docencia. Dibujar la escena cuesta menos de 1 ms de cada 33. **Sin probar**: un teléfono de verdad. «No me cuadra» llega bien a la página de Telegram, con el enlace y el texto; falta mandarlo desde un móvil.

**Lo que no estaba previsto:**
- **Las citas tienen tabla propia** (`citas`), y no van en `porques`: esa se reescribe al volver a contar un plazo, y las habría borrado.
- **El texto de un anuncio no se guardaba**: los del BOE y el BOCM que siguen vivos se abren una vez más (D143). Las Rozas da sus citas al leer su tabla.
- **La escena lleva encima de qué convocatoria es**: en la maqueta no estaba, y desde un enlace no se sabía.
- Las citas son de 75 letras: con más, la hoja no cabía en el teléfono sin desplazarla.
- El rótulo dice «Las bases» sin la página del PDF: no se guarda en cuál estaba cada frase.
- **Tres fallos al releer las respuestas de verdad**, los tres con test: una página vacía o de error se daba por leída para siempre; la que nace ya cerrada (3 de 432 en docencia) no se encontraba al tocar su aviso; y a una vista en mayo se le decía que era por la regla del 22 de diciembre.
- **Donde no dejan guardar nada, el panel se quedaba en negro**, desde la v0.22.0: un navegador que lo prohíbe, o el marco de otra aplicación. Arreglado, con test, y visto en Edge dentro de un marco aislado.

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
