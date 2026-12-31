# Plan detallado — 006 ¿Por qué me llega?

Spec: [`spec.md`](spec.md) · Tareas: [`tasks.md`](tasks.md) · [Maquetas](https://claude.ai/artifact/GiFNFGwaQGzRu7TESJZJeP). Escrito el 23/12/2026 contra las bases de datos de producción de ese día, y rehecho ese mismo día con los comentarios de Laureano. **Publicados el §2 (fase 1), en la v0.24.0, y el §4 (fase 2), en la v0.25.0. Lo que cambió al hacerlo está en [`tasks.md`](tasks.md).** Las cifras de «avisos» cuentan lo que ve quien los recibe: uno por proceso y día.

## 1. La idea en cinco líneas
1. Un solo **veredicto** por proceso, calculado una vez al día. Lo leen el chat, los recordatorios y el panel.
2. Las **bases** se leen cuando se puede: qué exigen, tasa, dónde se pide, examen y dónde saldrá lo siguiente.
3. Tres **frases** hechas con plantillas y datos: Porque, Hoy, Ahora. La IA no las escribe.
4. Una **prueba**: hasta tres trozos literales del anuncio o de las bases, con las palabras que cuentan marcadas.
5. Si algo de esto falla, el aviso sale exactamente como hoy.

## 2. El veredicto
Se mira por orden y manda la primera que se cumple.

| # | Qué se sabe | Qué se dice | Color |
|---|---|---|---|
| 1 | Plaza aprobada sin convocar; o bases publicadas que cuentan el plazo desde otro boletín, o no dicen cuál es | Todavía no: falta la convocatoria; o el plazo se abre cuando salga en el BOE; o no dice cuándo se abre | ⚪️ |
| 2 | El perfil la declara siempre abierta | Puedes apuntarte cuando quieras | 🟢 |
| 3 | Plazo para apuntarse, sin vencer | Puedes apuntarte, **si tienes X**, hasta el Y. Si la fecha sale de contar días: «(calculado)» | 🟢 |
| 4 | Lo mismo, pero es promoción interna | Solo si ya trabajas allí, hasta el X | ⚪️ |
| 5 | Plazo vivo para quien ya está dentro | Solo para aprobados, hasta el X. O para quien se apuntó, se examina o se examinó | ⚪️ |
| 5b | Plazo vivo, y no se sabe para quién | No lo sé seguro: pone hasta el X, pero no deja claro para quién | 🟡 |
| 6 | Plazo para apuntarse, vencido | Ya no puedes apuntarte: acabó el X; si es calculado, «hacia el X» | ⚪️ |
| 6b | Lo mismo, pero calculado y vencido hace una semana o menos | No lo sé seguro: acabó el X (calculado), pero un festivo puede haberlo alargado | 🟡 |
| 7 | Va por admitidos, examen, notas o destino | Ya no puedes apuntarte: van por el examen | ⚪️ |
| 8 | **Nadie ha leído el anuncio**, o la IA no contestó y el texto no da plazo | No lo sé seguro: no he podido leerlo. A los 45 días, la fila 10 | 🟡 |
| 9 | No es una convocatoria (listas, instrucciones) | Solo es información | ⚪️ |
| 10 | Sin fecha, leído o no, de hace más de 45 días (en un portal de ofertas, desde que se vio) | Seguramente ya no | ⚪️ |
| 11 | Leído y sin fecha; la IA dice que no se puede y nada lo respalda | No lo sé seguro | 🟡 |
| 12 | Leído y sin fecha | Puedes apuntarte: no dice hasta cuándo | 🟢 |

- **«Si tienes X»** sale solo de las bases y solo con lo que no todo el mundo tiene: un idioma, un carné, años de experiencia. Dos como mucho; el resto, en la ficha. Lo que se da por hecho (el título de la profesión, la nacionalidad, la edad) va en el perfil de cada bot.
- **Un plazo escrito manda sobre la fase, y los dos sobre la IA.** La IA sola nunca basta para un «no».
- **Contar los días no espera a la IA.** El programa ya sabe hacerlo, pero hoy solo lo hace si ella contesta. Con el texto y nada más acierta San Fernando (11 de enero) y EGOA (21 de enero).
- **Leído** significa que el texto nombra el puesto y dice algo más. Que la web conteste no basta: puede contestar con un error.
- Un cambio que no se ha podido explicar sale en 🟡, como hoy.
- **Viaja con su calendario.** No se guarda «puedes», sino «puedes hasta el 21 de enero; desde el 22, ya no». El teléfono elige según el día y no repite ninguna regla: desaparecen las dos copias que hay hoy, una en cada lenguaje.

## 3. Las tres frases
| | Caso | Plantilla |
|---|---|---|
| **Porque** | Paso más de algo ya avisado (13 de 19) | sigo esta oposición desde abril y hay un paso nuevo |
| | Primera vez | dice «palabras halladas» y es de la Comunidad de Madrid |
| | La regla es más nueva que el anuncio | dice «…»: desde el 22 de diciembre miro también sin especialidad |
| | Motivo propio del perfil | esta escala, «Sanidad y Consumo», tiene plazas de Enfermería |
| | Portal de un solo tema (TodoELE, TES) | está en TodoELE, que solo publica trabajo de español |
| **Hoy** | Boletín del día | ha salido en el BOE |
| | Fecha anterior, o fuente que no la da | la he visto por primera vez |
| | Página ya avisada | ha cambiado su web |
| **Ahora** | Puede, y he leído las bases | pídela en la web del Ayuntamiento y paga la tasa: 31,10 €. Si no se sabe en qué web: apúntate y paga la tasa |
| | Puede, y no he podido abrirlas | lee las bases antes de apuntarte: están en una web que no puedo abrir |
| | No se sabe | ábrelo tú: si hay plazo, sigue abierto |
| | No es para ella, seguro | nada: era solo para quien ya trabaja allí |
| | Depende de si está en el proceso | solo si estás entre los aprobados: tienes hasta el 28 de diciembre |

- Sin cifras en «Porque» y sin adjetivos. Si falta el dato, se quita el trozo: nunca se rellena.
- En el chat, fechas fijas; en el panel y en el bloque de la B, «ayer» o «el lunes» se calculan al mirar.
- Los motivos propios van en el perfil de cada bot: patrón, frase y desde cuándo se busca. Solo las excepciones; el resto sale solo con las palabras halladas.

## 4. Las bases
Construido el 24/12. Dónde están las de los anuncios del BOE y del BOCM de este año, miradas una a una y leídas con la IA real:

| Dónde | Enfermería (8) | Docencia (11) | Se leen |
|---|---|---|---|
| Dentro del propio anuncio | 4 | 4 | Sí |
| En la convocatoria que el anuncio corrige | — | 1, Melilla | Sí |
| En la ficha oficial de la subvención que cita | — | 3 | Sí, el documento de la convocatoria |
| En Convoca, un portal que comparten varios ayuntamientos | 1, San Fernando | — | Sí: listado público, sin usuario, con cada documento y su fecha |
| En otro boletín, citado por número y fecha | 3: Donostia, Getafe y Ceuta | 1, Generalitat Valenciana | Donostia sí. Getafe solo publica un extracto: las completas están en su sede, que una petición simple no abre. De los demás se dice cuál, número y fecha: cada boletín se abre de una forma |
| En una web enlazada desde el anuncio | — | 1, Navarra | No abre. Se dice, con el enlace |
| No dice dónde | — | 1 | No. Se avisa |

1. **Qué se abre**: lo que escriba el propio anuncio, los boletines que cite, la ficha de su subvención y Convoca. Solo https y direcciones públicas, 5 MB y 10 segundos como mucho (30 con el BOE y el BOCM, que tardan más), sin entrar con usuario. Si una web lo rechaza, no se insiste; si no contesta, se repite al día siguiente, hasta cinco.
2. **Que sean esas**: tienen que coincidir la plaza, el régimen (funcionario o laboral) y la fecha del anuncio. Con dos candidatas, ninguna.
3. **Solo las cláusulas que importan**: objeto, publicidad, requisitos, solicitudes, admitidos, ejercicios y calificación. Fuera, el tribunal, la protección de datos y el temario. El tope son 40.000 letras: las de EGOA ocupan 36.800.
4. **La IA señala, el programa comprueba.** Devuelve cada dato con su frase. La frase tiene que estar tal cual en su cláusula; el dato, no decir nada que no diga ella ni callar otra opción que dé. Si falla lo primero, no se usa; si falla lo segundo, se enseña la frase y no el dato.
5. **Una vez por anuncio**, y se guarda. Coste medido: 6.700 tokens de entrada y 730 de salida por convocatoria en enfermería, 3,1 céntimos de dólar (3 $ y 15 $ por millón); en docencia, con Haiku 5.5, 0,3 céntimos.

## 5. La prueba
1. Se busca **en el texto que se leyó ese día**, justo después de la IA y antes de exportar: después ya no existe (solo se guarda el de las páginas vigiladas).
2. Hasta tres citas de tres líneas: qué la ha traído, el plazo y qué exige o para quién es. Cada una, con el sitio y la fecha de dónde sale; las de las bases, con su página.
3. **Solo texto de esa convocatoria**: el que dio la fuente, sus bases o una página que sea solo suya. Si la página la comparten varias, no hay cita.
4. La comparación ignora tildes y mayúsculas, pero lo que se enseña es el original, letra a letra. El corte se marca con «…».
5. Si la fecha es calculada, no se enciende la fecha (no está), sino «veinte días hábiles».
6. Lo que no se ha leído se enseña como lo que es: código sin descifrar, con el motivo y el enlace.
7. Se guarda en una tabla nueva, como las fichas. Los avisos anteriores a este cambio tienen frase, pero no prueba.

## 6. Dónde va cada cosa
| Pieza | Qué cambia |
|---|---|
| `vigia/porque.py` (nuevo) | `veredicto()`, `frases()` y `citas()`. Funciones puras: entran avisos y fecha, salen datos |
| `vigia/bases.py`, `clausulas.py` y `leer_bases.py` (nuevos) | Encontrarlas y abrirlas; quedarse con las cláusulas y comprobar cada frase; preguntar a la IA y guardar. Los PDF, con `sources/_pdf.py`: los de San Fernando, en 4 segundos |
| `vigia/enricher.py` | `_precargar` apunta si hubo texto del anuncio, no solo respuesta de la web. Contar el plazo (`_corregir_plazo`) sale del camino de la IA |
| `vigia/main.py` | Tras la IA y antes de `export_all`: calcular y guardar. Tras exportar, rellenar `mensaje_claro.RESPUESTAS`, igual que ya se hace con `EN_PANEL` |
| `vigia/storage.py` | Dos tablas nuevas, `porques` y `bases`, las dos `(id_hash, datos)`. Nada de lo que hay cambia |
| `vigia/procesos.py` | `montar` añade el veredicto con su calendario; la opinión de la IA deja de borrar el plazo |
| `vigia/mensaje_claro.py` · `notifier.py` | Primera línea, cita desplegable, línea final de «ya cerradas», recordatorios que dicen para quién son, y `_plain` |
| `vigia/panel/panel.js` · `.css` | «No lo sé» como estado, lo leído en las bases, botón «¿Por qué me llega?» y la escena en `#p/<id>/porque` |
| `vigia/sources/las_rozas.py` | Lee la tabla de detalle de cada proceso: plazo y turno |
| `vigia/profile.py` | Dos campos nuevos y opcionales: `motivos` y `se_da_por_hecho` |

El panel pasa de 30 a 36 KB comprimidos en docencia y de 6 a 7 en enfermería (el tope de la spec 005 son 60), sin contar lo de las bases: va todo en `procesos.json`.

## 7. Propuesta A
**En el chat.** Cada aviso: veredicto · nombre corto · qué ha cambiado o qué hacer, diciendo para quién · enlaces · cita «¿Por qué me llega?». La cita desplegable de Telegram enseña tres líneas sin tocar nada: **el «Porque» se lee gratis** y un toque abre el resto y «Enséñamelo en el anuncio».

**En el panel, el Operador relee el anuncio.**

| Momento | Qué se ve | Cuánto |
|---|---|---|
| Entra | Veredicto y las tres frases, ya legibles. El anuncio es código | 0,8 s |
| Lee | Una luz baja despacio; a su paso, los glifos se posan y son letras. Primero el anuncio, luego las bases | de 6 a 10 s en total |
| Encuentra | La luz se para, el bloque verde cubre las palabras y su frase se enciende | 0,8 s por cita |
| No puede | Llega a lo que no se leyó: sigue en código, la luz se queda en ámbar | se queda así |
| Acaba | «No me cuadra» e «Inscribirme» o «Abrir el anuncio», que están desde el principio | — |

Un toque la completa. Con «reducir movimiento», todo puesto y quieto. A un lector de pantalla se le da la frase entera, no letra a letra. «No me cuadra» abre Telegram con el mensaje escrito y ella elige a quién: ningún nombre queda publicado.

## 8. Propuesta B
Telegram permite desde el 9/11/2026 poner un bloque animado propio dentro de la burbuja (`sendWidget`). La lluvia se congela, la cámara gira y las letras, dispersas en profundidad, **solo se alinean desde un punto**; con el dedo se mueve el punto de vista. Debajo, las tres frases y las pastillas: gel y cristal, con código vivo dentro.

| Momento | Roja, «Seguirla» | Azul, «Olvidarla» | Cuánto |
|---|---|---|---|
| Toca | Se abre por la mitad y el teléfono vibra suave | Igual | 0,4 s |
| Viaja | Una luz vuela al fondo y la cámara va detrás, entre las letras del anuncio. La lluvia pasa de verde a rojo por el blanco | Una luz azul va al centro; su onda deshace las letras en código y se las lleva como polvo | 2 s |
| Llega | El camino: una cápsula por paso, la de ahora encendida, y dónde saldrá lo siguiente | «Olvidada». El mensaje encoge de 560 a 230 px | 1 s |

- **Seguirla** añade esa página a las que ya se revisan cada día (`detail_snapshots`). En Convoca se mira el listado de documentos y solo los de ese título. **Olvidarla** calla los pasos, nunca un plazo nuevo para apuntarse.
- **El camino** sale de una lista fija de pasos; el detalle de cada uno, solo si su frase está en las bases. En la maqueta se enciende siempre el primero; de verdad, el de ese día.
- **Nadie escucha en directo.** El toque se guarda en su teléfono, se manda a Telegram y el bot lo recoge en la siguiente vuelta. El bloque lo reenvía hasta que el bot lo confirma.
- Lo que no cabe o no se ve (Telegram antiguo, notificación, lista de chats) sale en el pie de texto, con sus enlaces.
- Si la B no cuaja, la escena vale para el panel, y las pastillas pueden ser dos enlaces de la A que abren el chat con el bot: sin efecto y con un toque más.

**La maqueta lleva dentro el bloque de verdad**, medido con las reglas de Telegram: 4.078 bytes de código (tope 4.096), 1.016 de textos con tres avisos y 739 de caminos (tope 1.024 cada uno). En el peor momento, 1.920 órdenes de dibujo por fotograma (tope 4.000), 72 ms/s de dibujo (tope 100), 26 ms/s de código (tope 300) y 10 elementos con sombra, desenfoque o transparencia (tope 16).

## 9. Revisión adversarial
Hecha intentando romper el plan y las maquetas con los datos reales.

### Graves: han cambiado el plan
| # | Hallazgo | Prueba | Cambio |
|---|---|---|---|
| R1 | **Explicar bien un aviso equivocado lo empeora** | De 19 avisos, 15 no se podían pedir, los 15 mandaban hacer algo y 7 iban en verde | La H1 va primero y se entrega sola |
| R2 | **Si la IA falla, el aviso miente** | San Fernando, 22/12. El registro dice que el bot leyó el anuncio y que la IA no contestó, sin saldo. El plazo estaba en el texto, «veinte (20) días naturales». La ficha solo admite sí o no, y dijo «no». En docencia, profesorado visitante (BOE, 2/12): quince días hábiles que nadie contó, y el panel la da por abierta hasta el 16 de enero | El plazo se cuenta sin IA, también en lo ya guardado (volviendo a leer el anuncio), y existe un tercer valor: «no lo sé» (filas 8 y 11) |
| R3 | **Que la IA conteste no significa que haya leído** | 13 ofertas de TES se resumieron solo con el título. En 5, la web sí contestó: «error de carga» (esas deberían corregirse mañana con la v0.23.0; las otras 8, no). Mi primera regla decía «puedes apuntarte» | Se apunta si hubo texto del anuncio; no se deduce de que haya resumen ni de que la web responda |
| R4 | **La prueba salía de otra convocatoria** | La página de Las Rozas tiene 56. La primera «Promoción interna» que encontró mi prototipo era de otra | Punto 5.3: texto acotado o sin cita |
| R5 | **El chat y el panel se contradicen** | El 15/12, Telegram: «presentar documentación y elegir plaza». El panel: «solo para quien ya está en el proceso» | Un veredicto para los dos, y un test que compara |
| R6 | **Ella llega antes que el panel** | El mensaje sale 60 s antes de que se publique (54 en docencia). Quien toca la notificación lee «ya no está en el panel» | «Acaba de salir, la estoy trayendo», y reintenta dos minutos |
| R7 | **La respuesta alarga los mensajes** | Docencia, desde el 20/11: de 43 mensajes a 56 | Plazo repetido, requisitos corrientes y resumen se leen en el panel: 37 |
| R8 | **La maqueta prometía frases que el programa no sabe escribir** | «Guarda 31 plazas para Enfermería», «inscríbete en IPS» | Quitadas. Todo lo que enseñan ahora las maquetas sale de plantillas |
| R9 | **«Nada que hacer» también puede ser falso** | Vigía no sabe si ella está entre los aprobados de la Comunidad de Madrid | No se esconde: «solo si estás entre los aprobados», con lo que hay que hacer |
| R10 | (B) **No sobra sitio** | Quedan 18 bytes de 4.096 para código y 8 de 1.024 para textos con tres avisos | Dos avisos por bloque como mucho (669) y recortar código antes de empezar. Un test mide los topes |
| R11 | (B) **Un toque puede perderse** | Telegram lo guarda 24 horas y el bot no corre el fin de semana | Se guarda en el teléfono, se reenvía y hay una recogida corta también sábado y domingo |
| R12 | (B) **Olvidar podía tapar una plaza nueva** | La Comunidad vuelve a convocar con el mismo nombre | Olvidar calla los pasos, nunca un plazo para apuntarse |
| R29 | **La mandaba a leer lo que Vigía no había leído** (lo vio Laureano) | San Fernando pide carné de conducir y el anuncio no lo dice. Donostia pedía euskera C1, y yo la había contado entre las buenas | La H2, y la condición en la primera línea |
| R30 | **Las bases pueden ser de otra plaza** | En el portal de San Fernando hay dos: «ENFERMERO/A», de funcionario, que cerró el 14/12, y «ENFERMERO/A (CONTRATO RELEVO)», que es la del anuncio | Punto 4.2: si no coincide todo, no se usan |
| R31 | **El plazo puede contar desde otro boletín** | Getafe publicó las bases en el BOCM el 22/10, sin decir el plazo. Los veinte días contaban desde el BOE del 11/11: contados desde el BOCM habrían acabado ese mismo día | El programa ya se calla si la frase nombra otro boletín. Falta decir «todavía no», y no «puedes apuntarte» (fila 1) |
| R32 | **Sin leer las bases, lo siguiente no llega** | San Fernando: «Los sucesivos anuncios se publicarán en la página web y en el tablón de anuncios», no en el BOCM | La ficha dice dónde saldrán. Mirar allí es lo que hace «Seguirla» |

### Importantes
| # | Hallazgo | Cambio |
|---|---|---|
| R13 | 18 fuentes ponen la fecha de hoy cuando no la encuentran; en Las Rozas, 13 de 56 filas no la traen | «Ha salido» solo en boletines. Lo demás, «la he visto por primera vez» |
| R14 | La palabra puede ser del portal y no del anuncio (TodoELE, TES) | Se explica por la fuente |
| R15 | «Hoy» deja de ser hoy en un reenvío con retraso | En los reenvíos, «Ese día» |
| R16 | Si Telegram rechaza el formato, el plan B enseñaría la etiqueta de la cita | `_plain` la quita. Comprobado que hoy no |
| R17 | Ya hay una razón escrita por la IA en cada aviso, con jerga interna | No se enseña |
| R18 | Las plazas son ambiguas: 31 del área, 54 en total | Sin cifras en «Porque» |
| R19 | La fecha calculada parecería oficial | «(calculado)» en la primera línea, como hoy |
| R20 | El chat junta avisos con menos reglas que el panel: 3 repetidos en docencia | Se juntan por el proceso del panel |
| R21 | Docencia daría motivos de enfermería si se leen al importar | Se leen al usarlos, regla 7 del proyecto |
| R22 | Un día en que lo único es algo ya cerrado, como hoy, sonaría el móvil para nada | Esa línea sola llega sin sonido |
| R23 | Cambiar lo que se le pide a la IA para las fichas las reescribe todas | No se toca: las bases van en una petición aparte |
| R24 | La base de datos es pública | Citas cortas de textos públicos, sin nada de quien los recibe |
| R33 | Lo mismo puede ser requisito o mérito: Donostia exige el C1 de euskera y da puntos por el de inglés | Un requisito solo vale si su frase está en la cláusula de requisitos. Comprobado: el de euskera lo está |
| R34 | Unas bases son texto de fuera: podrían llevar instrucciones para la IA | De su respuesta solo se usan frases que están en las bases, en su cláusula |
| R35 | Seguir enlaces nuevos desde el servidor es delicado | Lista cerrada de lo que se abre (punto 4.1), con test |
| R36 | «Si tienes carné B» le sobrará si ya lo tiene | Es corto y no se guarda qué tiene ella: sería público |
| R39 | Unas bases remiten a otras: las de Donostia, a unas generales publicadas aparte | La ficha lo dice y las enlaza. No se da por leído lo que no se ha leído |
| R25 | (B) Un teléfono lento puede pasarse del tope de dibujo | Medido, 72 de 100 en el peor momento. La primera prueba es en los teléfonos reales |
| R26 | (B) Lo que elige cada uno acabaría en una base pública | Huella con clave, como ya se hace con los destinatarios pendientes |
| R27 | (B) Solo una petición a la vez, y 15 s sin respuesta | El botón cambia al instante; el envío va por detrás |
| R28 | (B) El bloque no se puede reenviar y solo existe en chat privado | El pie lleva los enlaces. Antes de empezar, confirmar que los dos chats lo son |
| R37 | (B) Con más de 16 elementos con efectos, Telegram para el bloque. La primera versión de las pastillas llegaba a 15 | Rehecha: 10. Un test los cuenta |
| R38 | (B) «La miraré por ti» puede ser mentira si esa web no se deja leer | Solo se promete si ya se ha leído una vez. Si no, el camino dice cuál mirar |

### Lo que aguanta
- **Los 19 avisos, rehechos con estas reglas**: 4 verdes, los 4 que se podían pedir (Getafe, Donostia, EGOA y San Fernando), y 15 en gris. Donostia, con su condición: euskera C1. San Fernando lo he contado aparte, con el texto del BOCM: la base no lo guarda.
- El veredicto coincide con el panel de hoy en 16 de 20 procesos de enfermería y en 110 de 127 de docencia. Los otros 21, mirados uno a uno: 12 «no lo sé», todos de TES; 4 «solo es información», 4 «seguramente ya no» y San Fernando, que pasa a verde. Profesorado visitante gana su fecha.
- **Contar el plazo sin IA**, probado con los 57 anuncios de BOE y BOCM ya resumidos en las dos bases: ninguna fecha falsa en los 26 que no eran convocatorias. En las 31 que sí, 5 fechas iguales, 1 que corrige a la IA (daba un sábado), 1 que faltaba (profesorado visitante) y 24 en las que prefiere callarse.
- Las citas literales se encuentran solas en los cuatro anuncios de las maquetas. Las de las bases de San Fernando las he comprobado a mano contra el PDF.
- El portal de San Fernando publica cada paso con el título de su plaza y su fecha: «Seguirla» se puede cumplir.
- Un mensaje de 32 avisos con cita se parte en 6 sin romper ninguna.
- Un enlace a la respuesta funciona ya con el panel publicado (probado): abre la ficha de esa convocatoria.
- Las dos maquetas, completas y quietas con «reducir movimiento». El bloque de la B, también a 320 y 430 px, al volver a abrirlo y con el plazo ya pasado.

### Lo que no he podido comprobar
- Que la fecha contada sea la oficial. En profesorado visitante sale el 24/12 y la base de subvenciones pone el 28: peca de temprana, que es el lado bueno, pero hay que decir «(calculado)» y esperar una semana antes del «ya no» (fila 6b).
- Nada de esto en un teléfono ni en Telegram de verdad. La B, menos: el bloque se ha probado en un navegador que lo imita. En especial, si la burbuja encoge sin saltos.
- ~~Lo que acierta la IA señalando frases en unas bases, lo que cuesta de verdad, y las bases de Ceuta y de docencia.~~ Medido el 24/12: [`tasks.md`](tasks.md), §2.
- Que «No me cuadra» deje el mensaje escrito en todas las versiones de Telegram.

## 10. Fases
| Fase | Qué | Se pasa a la siguiente si |
|---|---|---|
| **1 · La verdad** (H1) | Veredicto, «no lo sé», para quién es, Las Rozas, línea de «ya cerradas», recordatorios | Los 19 avisos rehechos: 4 en verde, los 4 que se podían pedir. La suite pasa sin tocar los tests que hay |
| **2 · Las bases** (H2) | Encontrarlas, leerlas, comprobar cada frase; condición, tasa y dónde se pide | Lee al menos 6 de las 8, ningún dato sin su frase, y Laureano revisa los datos de las 8 |
| **3 · El porqué en el panel** (H3) | Frases, prueba y escena | Todo lo entrecomillado está en el original; de 320 px a escritorio, y con «reducir movimiento» |
| **4 · El porqué en el chat** (H3) | Cita desplegable y enlaces | Una semana sin que ella pregunte |
| **5 · Prueba de la B** (H4) | Un bloque real, solo a Laureano | Fluido en su teléfono y con sitio de sobra. **Si no, se abandona aquí** |
| **6 · B con pastillas** (H4) | Recogida, preferencias, páginas seguidas y dos semanas de uso | Las usa. Si no, se vuelve a la A |

**Marcha atrás.** Fases 1-4: cada bot vuelve a la v0.23.0 cambiando una línea; la tabla nueva puede quedarse, nadie más la lee. Leer las bases y la B, además, con un interruptor cada una en el perfil.

## 11. Descartado
- **Preguntas libres al bot.** Haría falta alguien escuchando todo el día y una IA que puede inventar. Son cuatro preguntas y se contestan antes de hacerlas.
- **Los botones clásicos de Telegram.** Dejan un reloj girando hasta que alguien contesta, y el bot corre una vez al día.
- **Que la IA escriba el porqué**, o un resumen de las bases. Es justo lo que no se puede comprobar.
- **Buscar las bases en un buscador** cuando el anuncio no dice dónde están. Aparecerían las de otro año o las de otra plaza.
- **Que Vigía interprete la ley.** San Fernando es un contrato de relevo, y la ley los reserva a quien está en paro o con contrato temporal en la empresa. Las bases no lo mencionan: la ficha dice «contrato de relevo» y nada más.
- **Publicar el panel antes de avisar.** Un fallo al publicar retrasaría los avisos.

## 12. El sueldo y el tipo de plaza (H5)
Escrito el 30/12/2026 con las bases de producción de ese día. Lo que manda es [el documento aprobado](sueldo-y-tipo-de-plaza.md); aquí, cómo se hace.

### Lo que dicen los textos de verdad
| Convocatoria | De dónde sale el tipo | De dónde sale el sueldo | Trampas en el mismo texto |
|---|---|---|---|
| Banco de España | «relación jurídica de naturaleza laboral» y, lejos, «procesos selectivos de empleo fijo» | «la del nivel y grupo a los que se refiere la convocatoria, la cual puede consultarse en…»: un enlace dentro del PDF | Experiencia con «contrato laboral», funcionarios en los requisitos |
| San Fernando | «en régimen de personal laboral fijo mediante la modalidad contractual de contrato de relevo» | «con las retribuciones […] contenidas en el presupuesto municipal» | Tribunal de «funcionario/a de carrera o personal laboral fijo» |
| Ministerio | «la toma de posesión como personal funcionario de carrera» | Nada; el salario mínimo, para la tasa | Una base entera sobre la bolsa de interinos |
| Donostia | «la provisión como personal funcionario de carrera» | Nada | «Coberturas temporales», funcionarios en prácticas |
| Getafe | «Régimen: Laboral fijo.», en el extracto del BOCM | «S. Base: 38.515,17 euros» | «ocupado de manera interina» |
| SERMAS | «Temporal», en el título. Que es estatutario, solo en la tabla | La tabla | «No poseer la condición de personal empleado público fijo, sea estatutario, laboral o funcionario» |
| Canal de Isabel II (cerrada) | No lo dice | «la retribución fija anual es de 44.045,74 €» | «fija» es la retribución, no la plaza |
| Oferta de SPMAS | — | — | Su página contesta con una comprobación anti-robots, no con la oferta |
| Gómez Ulla (otras especialidades) | «nombramiento de personal estatutario temporal», en el título | Nada | «No tener la condición de personal estatutario fijo», «se provean por personal estatutario fijo» |

### Cómo se hace
1. **Una pregunta aparte a la IA**, en un módulo nuevo (`vigia/sueldo.py`), después de leer las bases. La que ya hay no se toca: lo leído hasta hoy no cambia y docencia no hace esta nunca.
2. **La IA solo señala frases**: `plaza`, una lista por cada tipo de plaza; `sueldo`, dos como mucho. El programa comprueba que están en el texto (`clausulas.cita`) y **escribe él el dato** con las palabras oficiales.
3. **Qué lee**: el título, las primeras 1.500 letras y lo que rodea a cada mención de sueldo o de tipo de plaza en el texto **entero**, también en los apartados que la otra pregunta se salta (en el Banco de España están en «Nombramiento»). Tope, 12.000 letras.
4. **Tipo de plaza**: régimen (laboral, funcionario, estatutario) y duración (de carrera, fijo, indefinido, interino, temporal), con esas palabras pegadas a «personal», «plaza», «contrato»… **Mandan el título y el objeto** de la convocatoria (R40). De lo demás no valen las frases sobre el tribunal, los requisitos, los méritos, la experiencia, las prácticas o la bolsa. Dos regímenes en una misma plaza, o fijo y temporal a la vez: no se dice.
5. **Sueldo**: el importe como está escrito, con lo que aclare lo que lo rodea (de sueldo base, brutos, al año, en 14 pagas) y la horquilla entera. La última palabra antes del importe tiene que ser sueldo, salario, retribución o «S. Base» (R41): un complemento, una tasa o el salario mínimo no lo son.
6. **Sin cifra**: «El sueldo es el del nivel 14 del grupo directivo» si su frase habla del nivel y en el texto hay uno solo; «lo dan en su web», enlazado, si la frase lleva un enlace a la misma web. Si remite a otro sitio, «Las bases no dan la cifra».
7. **«Las bases no dicen el sueldo»** exige que se hayan leído, que ninguna hoja sea una foto y que no quede en todo el texto un sueldo con importe que la IA no haya señalado. Con solo el anuncio, «El anuncio no dice el sueldo», y para eso hay que haberlo leído y que su página sea solo suya (R45). Lo que no se ha podido leer, o es dudoso: «No he podido averiguar el sueldo». **Esta última frase no está en el documento aprobado: hay que decírselo.**
8. **La tabla oficial** va en el perfil (`Profile.sueldos`): dos filas con su cifra, su año, la fila tal como está en el PDF y el enlace. Al leer se guarda solo qué fila vale; la cifra se pone al montar la convocatoria, así que cambiarla cada año no obliga a releer nada (R47). `sueldos=None`, el valor por defecto, apaga todo esto: es lo que tiene docencia.
9. **Cuándo vale una fila** (R46): lo dicen el organismo **y** el texto leído, el puesto es de enfermería del trabajo, el tipo de plaza no la contradice y no es a tiempo parcial ni de relevo. La laboral exige además que el texto diga que es laboral. Si el anuncio da cifra, manda la suya.
10. **De dónde se lee** (R44): del anuncio que lleva a las bases; si no lo hay, del Colegio; si tampoco, de la última convocatoria de esa página que no sea un cambio.
11. **Las bases que enlaza el Colegio**: los enlaces de su ficha cuyo texto diga «bases» o «convocatoria», tres como mucho, con las reglas de siempre (https, dirección pública, 5 MB, un rechazo no se fuerza). Si no enlaza ninguna, su aviso queda como hoy (R43). La cifra de la noticia no se usa nunca, y lo que hay que hacer sigue siendo lo que decía ella, que lleva la hora.
12. **Los títulos del Banco de España** («1 DESCRIPCIÓN DEL PUESTO DE TRABAJO», sin punto) no se reconocen hoy. Esa forma se prueba solo si las de siempre no dan ningún apartado.
13. **Dónde se guarda**: tabla nueva `sueldos (id_hash, datos)`. Una vez por anuncio; se repite si falla la red o la IA (cinco días, como las bases) y cuando se consiguen leer unas bases que faltaban. Lo que se acaba de abrir para leer las bases no se pide otra vez.
14. **En el aviso**, una línea 💶 tras la de 🏛️, si se puede pedir o no se sabe, y solo con el anuncio del que se leyó: ni un cambio de página ni el mismo proceso en otra fuente la repiten. **En el panel**, dos datos, «Tipo de plaza» y «Sueldo», con las mismas palabras y su frase debajo: los dos salen de `cobra`, que se escribe una vez en `procesos.montar`.

### Qué se toca
| Pieza | Cambio |
|---|---|
| `vigia/sueldo.py` (nuevo) | Qué se lee, la pregunta, las comprobaciones y la línea |
| `vigia/clausulas.py` | `apartados`: la forma «N TÍTULO», de reserva. `cita` y `_FIN_RE` no se tocan: son también de docencia |
| `vigia/bases.py` | Los enlaces del Colegio, el extracto del BOCM (Getafe), lo ya abierto en esta vuelta y la página de una oferta, solo si sigue siendo la suya |
| `vigia/sources/_pdf.py` | Los enlaces de un PDF y cuántas de sus hojas son una foto |
| `vigia/leer_bases.py` | Lee también las del Colegio. `cuanto` y `sueldos`: de dónde se lee cada una y cuándo se repite |
| `vigia/procesos.py` | `montar` añade `cobra`. `anuncio_de` no se toca (R43) |
| `vigia/mensaje_claro.py`, `vigia/panel/panel.js` | La línea y los dos datos |
| `vigia/profile.py`, `_default_profile.py` | `sueldos` y las dos filas |
| `vigia/storage.py`, `vigia/main.py` | La tabla, y la llamada tras leer las bases, con su propio `try` |
| `evals/bases/ver.py` | Enseñar también lo del sueldo, para ensayar con la IA real |

### Cómo se comprueba
- Con las frases reales de las seis y las trampas de la tabla, sin red ni IA: cada una sale como en el documento, y cada trampa sola no dice nada.
- «No lo dicen» no sale con las bases a medias, con una hoja fotografiada, sin abrir, ni si la IA se calla y en el texto hay un importe.
- Un aviso de docencia, letra a letra igual con y sin esto; y su panel, el mismo JSON.
- El aviso y el panel, con las mismas palabras (se ejecuta el `panel.js`).
- Qué enlaces del Colegio abre y cuáles no.
- Ensayo con la IA real de las seis y de las abiertas, cada dato al lado de su frase.

**Coste**, medido: seis décimas de céntimo más por convocatoria. **Marcha atrás**: `sueldos=None` en el perfil lo apaga entero; vaciar la tabla y callar las cifras, una línea.

### Lo que cambió al construirlo
- **Una página propia solo se cree si sigue siendo la suya**: del mismo sitio, sin ser una lista ni una portada, y con ocho de cada diez palabras del título. Las de verdad llevan casi todas; la lista de un portal, dos o tres.
- **De una noticia del Colegio sin bases no se da ninguna cifra**, pero si no la nombra se dice «El anuncio no dice el sueldo», y ahí sí vale la tabla.
- En una página web cada línea cuenta como una frase; en un PDF, no.
- Si falla la IA no se pone la línea: «no lo dicen» necesita los dos lectores. Se repite como las bases.
- **Una cifra vale si nada de lo que la rodea dice que sea otra cosa** (D181): ni entre «salario» y ella, ni detrás hasta la coma, ni el último puesto que da título a lo de debajo. Sin la palabra «salario», solo si la frase empieza ofreciéndola, en bruto y con su periodo.
- **Lo que va detrás de «no», «posibilidad», «opción» o «posterior» no es el tipo de plaza**; lo que va detrás de «sin», solo hasta la coma. Y hay nombres que se tapan: «empresa de trabajo temporal», «incapacidad temporal», «asistencia al personal laboral».

### Revisión del código
Revisor: sonnet, contexto limpio (30/12/2026). Tres vueltas, siempre ejecutando frases como las de un ayuntamiento, una mutua o un portal de empleo. Casi todo lo que encontró eran cifras o tipos de plaza falsos en ofertas de empresa; ninguno, en las 18 convocatorias de verdad. Lo dado por bueno está en `test_sueldo.py`, caso a caso.
- **Se deja**: una lista de «ofertas parecidas» en la misma página podría dar un sueldo ajeno. No sale en ninguna de las 391 páginas guardadas de los dos bots.
- **Descartado**: que docencia recibiera el dato vacío. No lo recibe.

### Revisión adversarial
Revisor: sonnet, contexto limpio, con los textos de producción (30/12/2026). Los ocho hallazgos se han aceptado y están ya en los puntos de arriba.

| # | Hallazgo | Prueba | Cambio |
|---|---|---|---|
| R40 | Una plaza temporal podía salir como fija | Gómez Ulla: «No tener la condición de personal estatutario fijo» y «se provean por personal estatutario fijo» pasaban los filtros | Mandan el título y el objeto; más frases que no valen (4) |
| R41 | Getafe, la única que da la cifra, la perdía | Las frases se cortan en «S.» y el importe se quedaba con «Base» | Se mira lo que rodea al importe, no su frase; vale «S. Base» (5) |
| R42 | El Banco de España perdía el «fijo» | Su única frase, «procesos selectivos de empleo fijo», es la de los 24 € | El filtro de la tasa, solo para el sueldo (4 y 5) |
| R43 | Leer las del Colegio rompía una prueba y mandaba leer bases que no hay | `test_solo_las_de_lo_que_se_puede_pedir`, `1 == 0`; las ofertas de empresa del Colegio no tienen bases | Función aparte; `anuncio_de` no se toca (11) |
| R44 | El SERMAS, la convocatoria con la que empezó la tabla, no se leía nunca | No sale en un boletín | Cada convocatoria elige de dónde se lee (10) |
| R45 | De una oferta de empresa no se decía nada, y salía una frase no aprobada | «Las bases dan varias cifras» | «El anuncio no dice el sueldo» si se ha leído; esa frase, fuera (7) |
| R46 | La tabla podía dar una cifra falsa | Un puesto de funcionario de Sanidad, o uno a media jornada, pasaba por el SERMAS o por laboral | Lo tienen que decir el organismo y el texto; nunca a tiempo parcial ni de relevo (9) |
| R47 | La cifra se quedaba guardada con cada convocatoria | En febrero habría que releerlas todas | Se guarda qué fila vale, no la cifra (8) |

**Aguanta**: la forma «N TÍTULO» (11 apartados en el Banco, y de otros 27 textos ninguno pasa de una coincidencia), el enlace a las bases de la ficha del Colegio, el de dentro del PDF y el filtro «no poseer» del SERMAS. Donostia y Salud Pública remiten a unas bases generales que no se leen: el panel ya lo dice.
