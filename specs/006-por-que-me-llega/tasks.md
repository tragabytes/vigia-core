# Tareas — 006 ¿Por qué me llega?

Spec: [`spec.md`](spec.md) · Plan y revisión adversarial (R1-R47): [`plan.md`](plan.md) · [Maquetas](https://claude.ai/artifact/GiFNFGwaQGzRu7TESJZJeP). Cada fase se puede parar sin dejar nada a medias.

## 0 · Decidir
**Cerrado el 23/12.** Laureano eligió **«A, luego B»**, es decir H1, H2 y A, con la B después a prueba. Lo que ya estaba cerrado la primera vez que se ve va en **una línea al final** («Publícala»).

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

## 3 · El porqué en el panel (H3, propuesta A)
**Publicada el 24/12 en la v0.26.0**, con el visto bueno de Laureano («Publícalo todo en los dos bots»). Sus 10 tareas, cerradas (R4, R6, R14, R18, R21, R24). Lo decidido, D142-D144.

**Medido**: las cuatro respuestas de las maquetas salen con sus palabras (E-003). Los datos pasan de 8 a 9 KB en enfermería y de 38 a 41 en docencia. Dibujar la escena cuesta menos de 1 ms de cada 33. **Sin probar**: un teléfono de verdad. «No me cuadra» llega bien a la página de Telegram, con el enlace y el texto; falta mandarlo desde un móvil.

**Lo que no estaba previsto:**
- **Las citas tienen tabla propia** (`citas`), y no van en `porques`: esa se reescribe al volver a contar un plazo, y las habría borrado.
- **El texto de un anuncio no se guardaba**: los del BOE y el BOCM que siguen vivos se abren una vez más (D143). Las Rozas da sus citas al leer su tabla.
- **La escena lleva encima de qué convocatoria es**: en la maqueta no estaba, y desde un enlace no se sabía.
- **Tres fallos al releer las respuestas de verdad**, los tres con test: una página vacía o de error se daba por leída para siempre; la que nace ya cerrada (3 de 432 en docencia) no se encontraba al tocar su aviso; y a una vista en mayo se le decía que era por la regla del 22 de diciembre.
- **Donde no dejan guardar nada, el panel se quedaba en negro**, desde la v0.22.0: un navegador que lo prohíbe, o el marco de otra aplicación. Arreglado, con test, y visto en Edge dentro de un marco aislado.

## 4 · El porqué en el chat (H3, propuesta A)
**Publicada el 24/12 por la noche en la v0.27.0**, con el visto bueno de Laureano («Publícalo en los dos bots»): [#99](https://github.com/tragabytes/vigia-core/pull/99). Lo decidido, D145-D149. Cómo llegaría cada día, con los avisos reales: [El porqué en el chat](https://claude.ai/artifact/LPh1iu6MbcRjbYDk5MZy7r).
- [x] **Parar y validar**: una semana, hasta el 31/12. ¿Ha tenido que preguntar por alguno? **Sí**, el 30/12, por el del Banco de España: cuánto se cobra y si es laboral o estatutaria. La E-005 no se cumple, y de ahí sale la historia 5

**Medido**: no hay más mensajes que antes (R7): en docencia, desde el 20/11, 32 en vez de 34. El más largo tiene 3.933 letras a la vista de 4.096, y 65 formatos de 100. Ninguna cita se parte, y fuera de ella no cambia nada en ningún aviso. Leídas las 180 respuestas de verdad, ninguna contradice a su aviso. En el teléfono se ven tres líneas más por aviso: un 18 % más largo en enfermería y un 27 % en docencia. **Sin probar**: cómo se ve en un teléfono, y un reenvío «Con retraso» de verdad.

**Lo que no estaba previsto:**
- **«Hoy…» se saltaba los cambios de una página que se avisan sin saber explicarlos, también en el panel ya publicado** (D148). El 22/12 el aviso del Canal de Isabel II hablaba del listado de notas, y su respuesta decía «El 26 de abril la vi por primera vez».
- **Telegram enlaza él solo cada dirección suelta**, y esos enlaces también gastan de los 100 formatos: 6 en el mensaje de prueba (D145).
- **En docencia, seis de cada diez citas dan como motivo el portal** (TodoELE o TES): el 23/12, 21 de 28. Es verdad, pero dice poco.

**Visto de paso, sin hacer:**
- **De los enlaces, queda**: la IA no ve las direcciones de los enlaces con nombre («Apply online»); y el BOE-A-2026-26807 trae mal escrita la suya, que da error (la buena lleva «no-universitarios»).
- «Hoy he visto algo nuevo» no dice qué: 4 de los 162 avisos de docencia. En el panel, 10 de 16 son la misma oferta vista en otro portal.
- Siete avisos del BOCM, del 5/8 al 13/11, están guardados con un día de menos, por un fallo de la fuente ya corregido.

## 4 bis · Cuánto se cobra y qué tipo de plaza es (H5), antes que la B
**Publicada el 31/12 en la v0.30.0, solo en enfermería.** Laureano aprobó [el documento](sueldo-y-tipo-de-plaza.md) el 30/12 y, vistos los avisos, dijo «Publícala». Cómo se hace y su revisión (R40-R47): [`plan.md`](plan.md) §12. Lo decidido, D173-D184.
- [x] El tipo de plaza y el sueldo, con las frases reales de las seis y sus trampas (R40-R42)
- [x] Las bases que enlaza el Colegio (R43), y los títulos del Banco de España
- [x] La tabla oficial en el perfil, con su año (R46, R47)
- [x] La línea 💶 y los dos datos del panel, con las mismas palabras
- [x] Tests de los seis invariantes del documento; docencia, igual letra a letra
- [x] Ensayo con la IA real: las seis y las que siguen abiertas, cada dato al lado de su frase (E-007)
- [x] **Parar**: Laureano ve [los avisos, antes y después](https://claude.ai/artifact/5DYGzxnot1v7nebhkq2yxe), antes de publicar nada
- [x] Publicar solo en enfermería (docencia no cambia)
- [ ] Leer el registro del siguiente daily y el primer aviso de verdad con la línea
- [ ] Cinco convocatorias seguidas: si sale mal una sola cifra, se quitan las cifras (E-009). Van 0

**Medido** el 30/12 con la IA real y los datos de producción, tres ensayos y 18 convocatorias: las seis salen letra a letra como en el documento. Lo demás de cada aviso no cambia, salvo en el del Banco de España: enlaza sus bases, y «¿Por qué me llega?» ya no manda leerlas. Ni un mensaje más: 85 y 85 en los 84 días guardados (E-008). Coste: seis décimas de céntimo de dólar por convocatoria, que se suman a los 3,4 de leer sus bases.

**Comprobado** el 31/12 con 5.106 anuncios reales del BOE y del BOCM, sin IA: suponiendo que señala todas las frases que nombran un sueldo. Sale una cifra en 16, y las 16 son el sueldo. Antes de los arreglos salía otra más, corta (abajo). Y con las 481 fichas que tienen guardadas los dos bots: 20 dan cifra, las 20 buenas.

**Lo que no estaba previsto:**
- **El sueldo, en dos partes**: del INAEM salía «53.788,42 €», y detrás va un complemento de 21.142,08 €. Ahora no se da (D181).
- **«Se fija fecha para el examen» salía como «Plaza fija»**, en tres títulos.
- **Una frase de más de 700 letras, copiada entera por la IA, no valía**. En 52 de esos anuncios, el tipo de plaza solo está en frases así.
- **La oferta de SPMAS acababa en la lista de su portal nuevo**, y se decía «El anuncio no dice el sueldo». Ahora la página tiene que ser del mismo sitio y llevar el título de la oferta.
- **La revisión encontró sueldos y tipos de plaza falsos en ofertas de empresa**: el del médico, o «600 € al mes en tickets restaurante». Ahora, si algo de lo que rodea a la cifra dice otra cosa, no se da (D181).
- **En el PDF del Banco, los requisitos van en dos columnas** y las frases salen mezcladas: no se pueden comprobar, y la ficha enseña los que da la noticia.
- La cifra del personal laboral solo se ha probado con un texto de 2025: no hay ninguna convocatoria así.

## 5 · Prueba de la B (H4), solo si Laureano la elige
- [x] Confirmar que los dos chats de enfermería son privados (R28): lo son, visto el 24/12 al mandar la prueba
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
