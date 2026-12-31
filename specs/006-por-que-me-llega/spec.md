# Especificación: ¿Por qué me llega este aviso?

**Carpeta**: `specs/006-por-que-me-llega/` · **Fecha**: 2026-12-23 · **Estado**: aprobada por Laureano el 23/12/2026 («A, luego B»). Historia 1 validada y publicada ese mismo día (v0.24.0). Historia 2, validada y publicada el 24/12 (v0.25.0). Historia 3: validada y publicada el 24/12, en el panel (v0.26.0) y en el chat (v0.27.0). Historia 5: validada y publicada el 31/12, solo en enfermería (v0.30.0).

**Lo que se pidió**: «Muchas veces mi mujer recibe los avisos y no sabe por qué los recibe. Ella tiene que poder interactuar vía Telegram o entrando en el panel (en el aviso en concreto) o en ambos sitios y preguntar ¿Por qué recibo este aviso? A veces recibe cosas como hoy uno de Las Rozas que me dice que caducó el año pasado el plazo para inscribirse. […] Diseño excelente, elegante e inteligente basado en la estética de Matrix y tipo hacker, […] efectos suaves y lentos y efecto WOW. […] Haz dos propuestas arriesgando en una de ellas.»

**Lo que corrigió al verlo** (23/12): «¿Es cierto que no has leído las bases? ¿Y no deberías leerlas para aportar valor? ¿Qué hacen los botones de "seguirla" y "olvidarla"? […] Quiero algo más visualmente moderno y bonito, y cuando las pulse quiero un efecto WOW.» De ahí salen la historia 2, que es nueva, y las pastillas.

**Maquetas** (privadas, con avisos reales de este mes): [así llega hoy, propuesta A y propuesta B](https://claude.ai/artifact/GiFNFGwaQGzRu7TESJZJeP). El detalle técnico y la revisión adversarial están en [`plan.md`](plan.md).

## Qué pasa hoy

Repasados los 19 avisos que han llegado a enfermería desde el 1 de septiembre (sin contar los de empresas):

| | Avisos |
|---|---|
| Eran para apuntarse: Getafe, la escala de Sanidad y Consumo, y Donostia. **Donostia exigía euskera C1 y el aviso no lo decía** | 3 |
| No se podían pedir. **Los 15 mandaban hacer algo sin decir para quién era**, y 7 iban en verde | 15 |
| También era para apuntarse, y no lo decía (San Fernando de Henares) | 1 |

- **13 de los 19 eran un paso más de algo ya avisado**, casi todos de la oposición de la Comunidad de Madrid. Es el caso más normal, no el raro.
- **Las Rozas** decía «presenta alegaciones». El plazo acabó el 25 de marzo de 2025 y era solo para personal de la casa. Llegó hoy porque desde ayer se buscan también plazas sin especialidad.
- **San Fernando de Henares es el fallo contrario, y peor**: hay una plaza de enfermería abierta hasta el 11 de enero de 2027 y el panel dice «No hay ningún plazo abierto». El bot leyó el anuncio, que da veinte días, pero ese día la IA estaba sin saldo y nadie los contó. En vez de «no lo sé», dijo «no».
- **Vigía lee el anuncio, pero no abre las bases si están en otro sitio, y ahí está lo que decide.** Las de San Fernando piden carné de conducir B; el anuncio no lo dice. De las 64 fichas de enfermería desde junio, solo 3 traen la tasa.
- **Tampoco le llegaría lo que viene después.** Según sus bases, los anuncios siguientes de San Fernando salen en la web y en el tablón del Ayuntamiento, no en el boletín que Vigía mira. Los 10 días para corregir errores cuentan desde ahí.
- **En docencia pasa también**: la convocatoria de profesorado visitante en EE. UU., Canadá, Alemania y China sale «sin fecha de cierre». Contando los días hábiles acaba el 24 de diciembre; la base oficial de subvenciones pone el 28.

«¿Por qué me llega?» son en realidad cuatro preguntas: ¿qué tiene que ver conmigo?, ¿por qué hoy?, ¿me puedo apuntar?, ¿qué hago? **La mejor respuesta es que no haga falta preguntar.**

## Las dos propuestas

| | A · La respuesta va en el aviso | B · Tiempo bala (la arriesgada) |
|---|---|---|
| En Telegram | Cada aviso lleva dentro «¿Por qué me llega?». El motivo se lee sin tocar nada; un toque despliega el resto | El aviso es un bloque animado dentro del chat: pregunta, la lluvia se congela, la cámara gira y las letras del anuncio se alinean hasta poder leerse |
| En el panel | El Operador relee el anuncio y las bases: una luz baja, el código se vuelve letras y se para en las palabras que cuentan | Lo mismo que en A |
| Qué puede hacer ella | Ver la prueba, ir a inscribirse o mandar «No me cuadra» | Además, pastilla roja «Seguirla» y pastilla azul «Olvidarla» |
| Lo mejor | Funciona en cualquier teléfono, sin piezas nuevas | Nadie espera eso en un chat, y ella manda sobre lo que recibe |
| Lo peor | En el chat, sobria: el efecto está en el panel | Telegram lo permite desde hace seis semanas; sin probar en un teléfono; hay que recoger lo que toca |

**Mi recomendación**: las historias 1 y 2 y la A primero. La B después, encima, probándola solo con Laureano y con un criterio escrito para abandonarla.

### Qué hace cada pastilla (solo en la B)

| | Roja, «Seguirla» | Azul, «Olvidarla» |
|---|---|---|
| Qué cambia | Vigía mira además la página donde las bases dicen que saldrá lo siguiente. Los avisos de esa oposición van los primeros | No le llega nada más de esa oposición |
| Qué ve al pulsarla | La pastilla se abre, sale una luz y la cámara la sigue entre las letras del anuncio. Al otro lado está el camino hasta la plaza, con el paso de ahora encendido | La pastilla se abre, las letras vuelven a ser código, se deshacen y se desvanecen. El mensaje encoge |
| Lo que nunca hará | Prometer que mira una página que no puede leer | Callar un plazo nuevo para apuntarse: si vuelven a convocar, avisa |

Las dos se deshacen con un toque. Si no toca ninguna, todo sigue como hoy. En la pantalla el cambio es inmediato; Vigía se entera en la vuelta siguiente, porque corre una vez al día.

## Historias

### H1 — El aviso dice la verdad antes de que pregunte (P1) · el MVP

La primera línea contesta lo que decide todo: si se puede apuntar. Y si Vigía no lo sabe, lo dice.

**Por qué es la primera**: sin esto, «¿por qué me llega?» explicaría muy bien un aviso equivocado. **Cómo se comprueba sola**: rehaciendo los 19 avisos de arriba con el formato nuevo y comparándolos.

1. **Dado** el anuncio de Las Rozas, **cuando** llega el aviso, **entonces** la primera línea dice «Ya no puedes apuntarte: acabó el 25 de marzo de 2025» y no manda hacer nada.
2. **Dado** el anuncio de San Fernando y la IA sin saldo, **cuando** llega el aviso, **entonces** dice «Puedes apuntarte hasta el 11 de enero (calculado)»: contar los días no necesita IA.
3. **Dado** un anuncio que no se ha podido leer, **cuando** llega el aviso, **entonces** dice «No lo sé seguro» en el chat y en el panel, y nunca «no hay plazo».
4. **Dado** un plazo que es solo para quienes ya aprobaron, **cuando** llega el aviso o el recordatorio, **entonces** dice «Solo para aprobados, hasta el 28 de diciembre» y conserva lo que hay que hacer, empezando por «Si estás entre los aprobados».
5. **Dado** algo ya cerrado la primera vez que Vigía lo ve, **cuando** sale el mensaje del día, **entonces** va en una sola línea al final, no como un aviso más.

### H2 — Vigía lee las bases (P2) · nueva

Qué piden, cuánto cuesta, dónde se pide, cómo es el examen y dónde saldrá lo siguiente.

**Por qué va la segunda**: sin esto, «Ahora» solo puede mandarla a leer 35 páginas. **Cómo se comprueba sola**: con las 8 convocatorias públicas de enfermería de este año, cada dato al lado de la frase de donde sale.

1. **Dado** San Fernando, **cuando** llega el aviso, **entonces** dice «Puedes apuntarte, si tienes carné de conducir B, hasta el 11 de enero (calculado)», cuánto cuesta (31,10 €) y dónde se pide.
2. **Dado** que piden algo que no todo el mundo tiene (un idioma, un carné, años de experiencia), **cuando** llega el aviso, **entonces** eso va en la primera línea.
3. **Dado** que no ha podido abrir las bases, **cuando** llega el aviso, **entonces** lo dice, con el motivo y el enlace: «Lee las bases antes de apuntarte: están en una web que no puedo abrir». Nunca hace como que las ha leído. *(Decía «antes de pagar»: si no se han leído, no se sabe si hay tasa.)*
4. **Dado** que las bases y el anuncio no dicen lo mismo, **cuando** llega el aviso, **entonces** da la fecha más temprana y avisa de que no coinciden. *(Matiz del 24/12: si se llevan una semana o menos y la del anuncio está escrita, vale la escrita: un festivo de allí alarga la contada.)*
5. **Dado** un proceso con las bases leídas, **cuando** abre su ficha, **entonces** ve todo eso, y cada dato enseña su frase.

### H3 — «¿Por qué me llega?», en el aviso y en el panel (P3) · propuesta A

Tres frases, siempre las mismas y en el mismo orden: **Porque…**, **Hoy…**, **Ahora…**

**Por qué va después**: necesita la verdad de la H1 y lo leído en la H2. **Cómo se comprueba sola**: ella abre cuatro avisos distintos y cuenta con sus palabras por qué le llegó cada uno.

1. **Dado** un aviso en Telegram, **cuando** toca «¿Por qué me llega?», **entonces** lee las tres frases sin salir del chat.
2. **Dado** un aviso, **cuando** toca «Enséñamelo en el anuncio», **entonces** se abre esa convocatoria en el panel y ve el texto del anuncio, y el de las bases, con las palabras que cuentan encendidas. *(Matiz del 24/12: si del anuncio no se guardó ninguna frase, el aviso no lo ofrece; pasa en 60 de 162 en docencia. «Ver en el panel» sigue ahí.)*
3. **Dado** un paso más de una oposición que ya se seguía, **cuando** pregunta, **entonces** la respuesta es «Porque sigo esta oposición desde abril y hay un paso nuevo», no «porque dice enfermería».
4. **Dado** algo que Vigía no ha podido leer, **cuando** pregunta en el panel, **entonces** esa parte se queda en código, la luz se para ahí en ámbar y se le dice por qué y dónde está.
5. **Dado** que algo no le encaja, **cuando** toca «No me cuadra», **entonces** se abre Telegram con el mensaje ya escrito y ella elige a quién mandarlo.

### H4 — Tiempo bala en el chat, con pastillas (P4) · propuesta B

**Por qué va la última**: es la única que depende de algo muy nuevo y de recoger lo que ella toca. **Cómo se comprueba sola**: primero le llega solo a Laureano; si va fluido en su teléfono, a ella dos semanas.

1. **Dado** el mensaje del día, **cuando** pregunta, **entonces** las tres frases se leen desde el primer instante y, mientras, las letras se alinean; con el dedo puede girarlas.
2. **Dado** un proceso, **cuando** toca la roja, **entonces** ve el camino hasta la plaza; y desde la vuelta siguiente sus avisos empiezan por «Porque me pediste seguirla» y llegan aunque solo salgan en la web de ese ayuntamiento.
3. **Dado** un proceso, **cuando** toca la azul, **entonces** no le llegan más pasos, puede deshacerlo, y **si vuelve a abrirse un plazo para apuntarse, le llega igual**.
4. **Dado** un proceso sin nada por delante, como Las Rozas, **cuando** pregunta, **entonces** solo se le ofrece «Olvidarla».
5. **Dado** que lo siguiente saldrá en una página que Vigía no puede leer, **cuando** toca la roja, **entonces** el camino lo dice y enseña cuál tendrá que mirar ella.
6. **Dado** un Telegram antiguo, **cuando** llega el mensaje, **entonces** ve el mismo contenido en texto, con sus enlaces.

### H5 — Cuánto se cobra y qué tipo de plaza es · publicada el 31/12

Sale de la semana de prueba: es lo que ella ha tenido que preguntar (E-005). Está aparte: [`sueldo-y-tipo-de-plaza.md`](sueldo-y-tipo-de-plaza.md).

## Casos raros

- **Nada que avisar**: como hoy, no llega mensaje.
- **El ayuntamiento tiene dos plazas con el mismo nombre**: pasa en San Fernando, con otra que cerró el 14 de diciembre. Si no está claro qué bases son las de ese anuncio, no se usan.
- **Salen las bases y el plazo aún no se ha abierto**: «Todavía no: se abre cuando salga en el BOE». Pasó con Getafe: las bases, en octubre; el plazo, en noviembre.
- **Las bases son una foto o pesan demasiado**: como si no se pudieran abrir.
- **Las que van en la línea del final**, ya cerradas: su «¿Por qué?» lleva directo al panel.
- **Toca la notificación nada más llegar**: el panel tarda un minuto en ponerse al día. Dice que la está trayendo y la abre sola, en vez de «ya no está».
- **No hay fecha de cierre**: «Puedes apuntarte, no dice hasta cuándo»; con más de 45 días, «Seguramente ya no». En un portal de ofertas se cuentan desde que Vigía la ve, porque solo enseña las que siguen abiertas.
- **La IA resume algo sin haberlo leído** (pasa con todas las ofertas nuevas de TES: 33 desde el 19 de diciembre): «No lo sé seguro», aunque haya resumen.
- **La fecha de cierre sale de contar días**: lo dice, «(calculado)». Y hasta una semana después no la da por cerrada, sino «No lo sé seguro»: un festivo de Madrid puede haberla alargado *(añadido el 23/12, al publicar)*.
- **Lo único del día es algo ya cerrado**, como hoy: llega esa línea sola, sin sonido.
- **El mismo proceso sale en tres sitios el mismo día**: un aviso, una respuesta.
- **Lee el mensaje dos días después**: en la A, las fechas del chat son las del día en que llegó. En el panel y en la B, «ayer» y «ya ha cerrado» se calculan al mirarlo.
- **El mensaje llega con retraso**, porque Telegram falló el día que tocaba: la respuesta dice «Ese día», no «Hoy».
- **Un recordatorio de cierre** lleva también su porqué: llega semanas después del aviso, cuando ya nadie se acuerda *(añadido el 24/12, al construirlo)*.
- **Avisos anteriores a este cambio**: la respuesta sale del título. Si no basta, lo dice; no se inventa.
- **Las dos personas que reciben los avisos de enfermería**: en la A ven lo mismo. En la B, cada una tiene sus pastillas.
- **Toca una pastilla un viernes**: se guarda en su teléfono y se vuelve a mandar hasta que Vigía la confirma.

## Requisitos

- **R-001**: La primera línea de cada aviso DEBE decir si puede apuntarse, con palabras además del color.
- **R-002**: Si no ha podido leer el anuncio, Vigía NUNCA DEBE decir que puede apuntarse, ni que no. Que la IA haya escrito un resumen no significa que lo haya leído. *(Matiz del 23/12, al construirlo: pasados 45 días dice «Seguramente ya no», con la fecha del anuncio.)*
- **R-003**: Un aviso NUNCA DEBE mandar hacer algo sin decir para quién es. Vigía no sabe si ella está en ese proceso, así que tampoco lo esconde.
- **R-004**: El motivo DEBE verse en el chat sin tocar nada; la respuesta entera, con un toque, en el chat y en la ficha del panel; la prueba en el anuncio, con dos.
- **R-005**: Lo que va entre comillas DEBE estar tal cual en el anuncio o en las bases, y ser de esa convocatoria, no de otra de la misma página.
- **R-006**: Las tres frases las escribe un programa con datos comprobados. La IA NUNCA las redacta.
- **R-007**: El aviso y el panel DEBEN decir lo mismo de cada convocatoria.
- **R-008**: Si falla algo al preparar la respuesta, el aviso DEBE llegar igual, como hoy.
- **R-009**: Los efectos NUNCA DEBEN retrasar la lectura ni tapar un botón. Con «reducir movimiento», todo quieto y completo.
- **R-010**: Lo que ella elige NUNCA DEBE verse en el panel, que es público.
- **R-011**: Un dato de las bases solo DEBE decirse si su frase está en ellas. Si no se han leído, DEBE decirse, con el enlace.
- **R-012**: Vigía solo DEBE abrir las páginas que escriba el propio anuncio oficial, los boletines que cite, la ficha oficial de la subvención que nombre y el portal de convocatorias que comparten varios ayuntamientos. Si una web lo rechaza, no se fuerza.
- **R-013**: Cada pastilla DEBE decir lo que hace antes de pulsarla.

## Qué invariantes toca

| Invariante | Dónde está escrito | ¿Puede romperse en silencio? |
|---|---|---|
| Que algo no conteste no significa que no haya nada | Reglas del proyecto, 5 | **Sí**: es lo de San Fernando. Test con la IA apagada, y otro con las bases sin abrir |
| Verde solo si se puede pedir | Spec 005, reglas de diseño | **Sí**: es lo de Las Rozas. Test con los 19 avisos |
| El chat y el panel calculan lo mismo | Spec 005, plan | **Sí**: el 15/12 decían cosas distintas. Test que compara |
| Cada bot usa su propio perfil | Reglas del proyecto, 7 | **Sí**: docencia daría motivos de enfermería. Test |
| Lo que se guarda es público | Reglas del proyecto, 1 | **Sí**: se vería quién olvida qué. Test |
| Un bloqueo no se fuerza | Reglas del proyecto, 9 | **Sí**: ahora se abren enlaces nuevos. Test de qué direcciones puede abrir |
| Un fallo de formato no hace perder un aviso | Decisiones, D48-D53 | **Sí**: test que rompe la respuesta y comprueba que el aviso sale |
| Los cambios no rompen a los bots | Reglas del proyecto, 6 | No: lo dicen los tests que ya hay, sin tocarlos |

## Criterios de éxito

- **E-001**: De los 19 avisos repasados: ninguno en verde sin poder pedirse, ninguno manda hacer algo sin decir para quién es, y en verde los 4 que se podían pedir, con su fecha y con lo que exigen de más: euskera C1 en Donostia, carné B en San Fernando.
- **E-002**: De las 8 convocatorias públicas de enfermería de este año, Vigía lee las bases de 6 como mínimo, y en las demás dice que no ha podido. Ningún dato sin su frase.
- **E-003**: En los cuatro anuncios de las maquetas, todo lo que va entre comillas está en el texto original.
- **E-004**: Docencia no recibe más mensajes que ahora (43 desde el 20 de noviembre; con el cambio serían 37). *(Medido el 24/12, con el porqué dentro: 32, contra los 34 de lo ya publicado.)*
- **E-005**: Tras una semana, ella no ha tenido que preguntarle a Laureano por ningún aviso.
- **E-006** (B): se abandona si no va fluido en su teléfono, o si en dos semanas no usa las pastillas.

## Decisiones

1. **Qué se construye**: H1, H2 y la A, y la B después a prueba. *Laureano, 23/12/2026: «A, luego B».*
2. **Lo que ya estaba cerrado la primera vez que se ve** (Las Rozas): una línea al final, lo recomendado. *Laureano, 23/12/2026: «Publícala», con los avisos delante.* Las otras dos opciones eran un aviso normal en gris, como en las maquetas, o no mandarlo.
3. **El clic más en las webs de los ayuntamientos** (R-012): medido el 24/12 y no construido. De 54 anuncios, serviría en 3, y no habría mejorado ninguno de los avisos que ha recibido ella. Tampoco se lee sedelectronica.es: ninguna de las 21 últimas plazas de enfermería estaba ahí. *Laureano, 26/12/2026: «Sí, ciérralo» (D132).*

## Supuestos

- Leer las bases entra se elija lo que se elija. Cuesta 3 céntimos de IA por convocatoria en enfermería y 0,3 en docencia: leer las 14 de este año ha costado 0,21 $ (medido el 24/12).
- El título de la profesión no se repite como requisito. Lo demás que pidan de especial, sí, aunque ella lo tenga: Vigía no sabe qué tiene, y guardarlo lo haría público.
- En la A no hay pastillas: la ficha dice dónde saldrá lo siguiente, pero lo mira ella.
- Habla Vigía, en primera persona y sin nombrar a nadie.
- Los pasos de una oposición que ya se sigue se mandan, como decidiste. Ahora dicen para quién son.
- Los requisitos corrientes y el resumen largo salen del mensaje y se leen en el panel. Si se dejaran, docencia pasaría de 43 mensajes a 56.
- El aviso llama a cada convocatoria igual que el panel: «Enfermero/a DUE, promoción interna», no el título oficial.
- Docencia se queda con la A aunque se elija la B: hay días con 26 avisos. De sus 11 anuncios del BOE y del BOCM se leen las bases de 8, y en los otros 3 dice que no y dónde están (medido el 24/12). Las ofertas de los portales no tienen bases.
- No entra escribirle preguntas libres al bot: haría falta alguien escuchando todo el día y una IA que podría inventar.
