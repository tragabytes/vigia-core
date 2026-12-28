# Especificación: solo trabajo fijo y, en lo privado, solo empresa final

**Carpeta**: `specs/003-fijo-y-empresa-final/` · **Fecha**: 2026-12-18 · **Estado**: cerrada el 28/12/2026, con E-002 y E-004 por mirar hacia el 18/1/2027 ([`tasks.md`](tasks.md))

**Lo que se pidió** (Laureano, 18/12/2026): «A mi mujer le llegan muchos avisos de trabajo de enfermera en mutuas y servicios de prevención y encima trabajo temporal. A ver, no quiere ni oír hablar de trabajo temporal, y además el trabajo que le llegue del mundo privado que sea exclusivamente de empresa final, es decir de cliente, no de servicios de prevención externos como quirón por ejemplo.»

## Qué pasa hoy

Mirado en la base de datos de producción de vigia-enfermeria y en el log del daily del 18/12.

**De dónde salen los avisos.** Del 1/11 al 18/12 llegaron a Telegram **62 avisos, y 53 eran de ePreselec**: todos de **SPMAS**, un servicio de prevención ajeno (en su propio portal busca «Comercial Servicio de Prevención Ajeno»), y todos **temporales** («Enfermero/a general o Especialista en Enfermería del Trabajo – Madrid (Temporal)»).

**Esos 53 avisos son solo 4 ofertas.** El resto son repeticiones por un fallo. ePreselec no tiene una página por oferta: el enlace de cada una abre el listado entero de SPMAS, de toda España. El vigilante de cambios mira ese enlace cada día y, cuando SPMAS publica o retira cualquier oferta (un técnico en Melilla, un comercial en Málaga…), lo anuncia como «actualización» de cada oferta de Madrid que sigue vigilando. Salen dos o tres mensajes iguales el mismo día, y seguirían durante 90 días por oferta. Es el mismo fallo que se arregló en septiembre con los listados de la UAM.

**Por qué entraban.**
- SPMAS, Fraternidad-Muprespa (una mutua) y Applus+ se añadieron como fuentes el 16/10, a propósito, para tener cobertura privada (DECISIONES D26). Fraternidad y Applus no han dado ningún aviso todavía.
- El enricher ya clasifica bien estas ofertas como «temporal», pero el criterio de relevancia no excluye nada temporal. Y dice que un servicio de prevención «que requiere esa titulación» es relevante, sin distinguir si es propio o ajeno.

**Lo temporal en lo público.** En 2026 hubo además unos 20 avisos de **bolsas públicas**: la bolsa única de empleo temporal de Especialista en Enfermería del Trabajo del SERMAS, la bolsa de trabajo de Enfermería del Trabajo de la Comunidad de Madrid (Bloque I), el banco de datos de Enfermería de Empresa de RTVE y una bolsa de la UAH. Las bolsas son listas para contratos temporales e interinidades.

## Historias

### H1 — Cada oferta privada se avisa una sola vez (P1) · el MVP

El vigilante de cambios deja de mirar las ofertas de ePreselec. Una oferta privada no tiene fases que seguir (admitidos, examen, nombramientos): lo único que «cambia» en su enlace es el listado de al lado.

**Por qué es la primera**: es el 80 % del ruido de noviembre y diciembre, y volvería con cualquier empresa de ePreselec que se añada, aunque se quite SPMAS.

**Cómo se comprueba sola**: en el primer daily después de publicarlo, el log no tiene ningún cambio detectado en páginas de ePreselec y a Telegram no llega ninguna «actualización» de SPMAS.

**Criterios de aceptación**:

1. **Dado** una oferta de ePreselec ya avisada, **cuando** la empresa publica o retira otra oferta, **entonces** no llega ningún aviso.
2. **Dado** una página pública que sí se vigila (la ficha del proceso de Enfermería del Trabajo de la Comunidad de Madrid), **cuando** cambia, **entonces** se sigue avisando como hasta hoy.

---

### H2 — Nada de trabajo temporal (P1)

No llega a Telegram ningún **contrato temporal suelto**: los de empresas (sustituciones, obra o servicio, circunstancias de la producción, ETT) y los contratos temporales de una administración que no vienen de una bolsa. **Siguen llegando** las oposiciones, los concursos de traslados, los **procesos de estabilización** (dan plaza fija aunque lleven «empleo temporal» en el nombre) y, por decisión de Laureano (pregunta 1), **las bolsas y las interinidades públicas**.

Dos barreras:
1. Las ofertas de ePreselec con «temporal» en el título se descartan en la propia fuente: no gastan una llamada al enricher y se filtran aunque el enricher esté caído.
2. Para todo lo demás, el **tipo de proceso** que asigna el enricher (oposición, bolsa, concurso de traslados, interinidad, temporal, otro). El perfil de enfermería excluye solo «temporal». Para que encaje con la pregunta 1, el enricher pasa a llamar «interinidad» solo a la de una administración pública; una sustitución en una empresa es «temporal». Y se le dice expresamente que una estabilización es «oposición».

Lo descartado por la barrera 2 queda en el dashboard, en la base histórica, marcado como descartado y con el motivo («trabajo temporal»), para poder comprobar qué se quita. No genera recordatorios de cierre de plazo.

**Cómo se comprueba sola**: con los títulos reales de producción (las 4 ofertas de SPMAS, la estabilización del SERMAS, la oposición de la Comunidad de Madrid) se ve cuáles pasan y cuáles no.

**Criterios de aceptación**:

1. **Dado** «Enfermero/a general o Especialista en Enfermería del Trabajo – Madrid (Temporal)» en ePreselec, **entonces** no llega a Telegram ni pasa por el enricher.
2. **Dado** el proceso de estabilización del SERMAS de Enfermero/a Especialista en Enfermería del Trabajo, **entonces** llega.
3. **Dado** una oferta privada sin «temporal» en el título que el enricher clasifica como temporal por su texto, **entonces** no llega y en el dashboard sale como descartada por trabajo temporal.
4. **Dado** una bolsa pública (la bolsa única del SERMAS) o una interinidad pública, **entonces** llega, como hasta hoy.
5. **Dado** una sustitución de seis meses en el servicio médico de una empresa, **entonces** no llega.

---

### H3 — En lo privado, solo empresa final (P1)

Lo privado solo entra por las empresas de ePreselec que se eligen a mano, así que la regla se aplica **eligiendo y acotando esas empresas**, no en el enricher:

- Deja de leerse **Fraternidad-Muprespa** (mutua).
- **SPMAS** (servicio de prevención ajeno) solo cuenta para sus ofertas **«Empresa cliente»** (el puesto está dentro de la empresa cliente), y siempre que no sean temporales y sean de Madrid (pregunta 2). Sus ofertas para su propia red de centros, no.
- **Applus+ se queda**: es una empresa de inspección y certificación, y su enfermera trabaja para su propia plantilla.
- **Lo público no cambia**: un ayuntamiento, un hospital del SERMAS o una empresa pública (Metro, Canal de Isabel II, Renfe, Correos, AENA, RTVE…) contratan para su propio servicio de prevención: son empresa final.
- La regla queda escrita junto a la lista de empresas, para que quien añada una sepa el criterio: empresa final sí; servicio de prevención ajeno, mutua o ETT no, salvo sus ofertas «Empresa cliente».

**Cómo se comprueba sola**: con los títulos reales de SPMAS guardados en producción, solo pasan los «Empresa cliente» de Madrid no temporales; el primer daily lee dos empresas de ePreselec y el log lo dice.

**Criterios de aceptación**:

1. **Dado** «Enfermero/a general o especialista en enfermería del trabajo – Madrid» de SPMAS (para su propia red), **entonces** no llega.
2. **Dado** «Enfermero/a General o Especialista en Enfermería del Trabajo – Empresa cliente (Madrid)» de SPMAS, **entonces** llega.
3. **Dado** lo mismo con «Temporal» en el título, **entonces** no llega.
4. **Dado** una oferta de Fraternidad-Muprespa, **entonces** no llega: no se lee.

---

## Casos raros

- **Estabilización**: «proceso de estabilización de empleo temporal» da plaza fija y llega. Es el caso que rompería una regla de palabras («temporal» en cualquier parte del texto); por eso la palabra solo se mira en el título de las ofertas de ePreselec.
- **Oposiciones que mencionan una bolsa**: muchas bases dicen «con quienes no obtengan plaza se formará una bolsa». Son oposiciones y llegan.
- **Méritos que hablan de temporalidad**: el BOE suele puntuar «servicios prestados como personal laboral temporal». No cuenta: la palabra no se busca en el texto.
- **El enricher caído** (como del 22 al 29/09): las ofertas de ePreselec temporales se siguen descartando por el título; un contrato temporal público suelto llegaría esos días sin filtrar, igual que hoy llega todo lo no resumido.
- **Consultora de selección para una empresa cliente**, con contrato fijo con esa empresa: llegaría. **ETT**: no (el enricher la clasifica como temporal). Hoy ninguna fuente trae ninguna de las dos.
- **SPMAS «Empresa cliente» que en realidad es personal de SPMAS destacado en la empresa**: el anuncio no lo dice y llega. Es lo que eligió Laureano; si no le gusta, se quita SPMAS con una línea.
- **SPMAS cambia el título de una oferta** (ya pasó: «– Madrid» y «– Madrid- Temporal»): si deja de decir «Temporal», llega como oferta nueva. Raro; se acepta.
- **Lo ya avisado**: no se reescribe. Las 55 ofertas temporales de SPMAS siguen en la base histórica del dashboard como estaban, pero el vigilante deja de mirarlas desde el primer daily y no vuelven a sonar.
- **vigia-docencia**: no cambia nada. Su perfil no excluye ningún tipo de proceso y no usa ePreselec.

## Requisitos

- **R-001**: El vigilante de cambios NUNCA DEBE vigilar enlaces de ePreselec.
- **R-002**: Una oferta de un tipo de proceso excluido por el perfil NUNCA DEBE llegar a Telegram ni generar recordatorios de cierre de plazo.
- **R-003**: Lo excluido por tipo de proceso DEBE quedar en el dashboard como descartado, con el motivo.
- **R-004**: Las ofertas de ePreselec con «temporal» en el título NO DEBEN llegar al enricher.
- **R-005**: Las oposiciones, los concursos de traslados, los procesos de estabilización, las bolsas y las interinidades públicas DEBEN seguir llegando.
- **R-006**: El núcleo no excluye ningún tipo de proceso por defecto ni filtra títulos de ePreselec por defecto: cada perfil decide los suyos.
- **R-007**: De SPMAS solo DEBEN pasar las ofertas «Empresa cliente»; Fraternidad-Muprespa NO DEBE leerse.

## Qué invariantes toca

| Invariante | Dónde está escrito | ¿Puede romperse en silencio? |
|---|---|---|
| **Una oposición, una estabilización o una bolsa pública no se descarta como temporal** | Esta spec (R-005) | **Sí, y es lo más grave**: simplemente no llegaría y nadie lo notaría. Test: con el perfil de enfermería, solo «temporal» se descarta; los demás tipos pasan |
| Los cambios al núcleo son aditivos y no rompen a los bots; suite en verde sin tocar los tests existentes | Reglas del núcleo, 6 | Sí: docencia podría empezar a descartar sus bolsas sin aviso. Test: un perfil sin lista de excluidos no descarta nada |
| Un proceso, un perfil: leer el perfil al usarlo, no al importarlo | Reglas del núcleo, 7 | Sí: la lista se quedaría con la del perfil por defecto. Test con un perfil distinto |
| Si lo arreglas en una fuente, búscalo en las hermanas | Reglas del núcleo, 4 | Sí: otra fuente cuyo enlace abra un listado repetiría H1. Revisado: las de enlace sintético ya se saltan; RTVE tiene un caso latente (supuestos) |
| Python 3.9 | Reglas del núcleo, 8 | No: lo pilla el CI |

## Revisión adversarial del plan

Lo que intenté romper antes de dar el plan por bueno, y qué cambió por ello.

| Ataque | Qué pasaría | Cómo queda el plan |
|---|---|---|
| Descartar todo lo que diga «temporal» | Caerían las estabilizaciones y las oposiciones del BOE que puntúan «servicios como personal temporal» | La palabra solo se mira en el **título** y solo en **ePreselec**; el resto va por el tipo de proceso |
| Usar la categoría «bolsa» que pone el clasificador de palabras | Ese clasificador marca como bolsa cualquier oposición cuyas bases mencionen una bolsa | No se usa; se usa el tipo de proceso del enricher, que lee la convocatoria |
| Confiar solo en el enricher | Si se cae, vuelven las ofertas temporales de ePreselec | Barrera en la fuente para lo privado |
| Decirle al enricher «descarta los servicios de prevención ajenos y las mutuas» (el plan inicial) | Tiraría las ofertas «Empresa cliente» de SPMAS que Laureano sí quiere; y su «en la duda, prioriza FALSE» se llevaría ofertas de empresa final dudosas | **Descartado tras la pregunta 2.** Lo privado solo entra por empresas de ePreselec elegidas a mano: la regla se aplica ahí. El criterio de relevancia del enricher no se toca |
| Excluir el tipo «interinidad» | Con la pregunta 1, las interinidades públicas deben llegar; pero el enricher llamaba «interinidad» también a una sustitución en una empresa | Solo se excluye «temporal», y el enricher pasa a llamar «temporal» a las sustituciones privadas |
| Quitar SPMAS ya arregla las repeticiones | No: volverían con Applus+ o con las «Empresa cliente» de SPMAS | H1 arregla el vigilante, independiente de qué empresas se lean |
| Filtrar «empresa cliente» con las mayúsculas y guiones de SPMAS | Escriben «Empresa cliente (Cee)», «empresa cliente Mungia», «Empresa cliente- Madrid y Guadalajara» | Se compara el título normalizado (sin acentos, mayúsculas ni signos). Test con esos títulos reales |
| Re-resumir el histórico para aplicar el criterio | ~25-30 $ por algo que ya no suena | No se re-resume: vale desde ahora |
| El modelo testigo de docencia mezcla dos respuestas | La exclusión podría aplicarse antes de mezclar | Se aplica al final, sobre el tipo de proceso ya decidido; y docencia no excluye nada |
| Lo descartado sigue vigilado | Cada cambio de la página de una bolsa pública excluida costaría una llamada al enricher, que la volvería a descartar | Se acepta (~1 al mes): cambiar el vigilante para eso tocaría a todos los bots |
| Recordatorios de lo descartado | Seguirían sonando | Se apoyan en «no relevante»: al marcarlo descartado, no hay recordatorio. Hoy no hay ninguna bolsa con plazo abierto |

## Criterios de éxito

- **E-001**: En la semana siguiente a publicarlo, 0 «actualizaciones» de ePreselec en Telegram, y de SPMAS solo ofertas «Empresa cliente».
- **E-002**: En el mes siguiente, 0 avisos de contratos temporales sueltos en Telegram.
- **E-003**: Las novedades del proceso de Enfermería del Trabajo de la Comunidad de Madrid siguen llegando (la última, el 15/12).
- **E-004**: Lo descartado por temporal se ve en el dashboard con su motivo.

## Supuestos

- **Mutuas fuera** aunque solo se nombró a Quirón: «le llegan avisos de mutuas y servicios de prevención» se lee como queja de las dos. Hoy afecta solo a Fraternidad-Muprespa, que no ha dado ningún aviso.
- **Applus+ se queda** como empresa final. Si resultara ser servicio para terceros, se quita con una línea.
- **No se reescribe el histórico** del dashboard. Se puede limpiar después si molesta.
- **El filtro de Madrid** para lo privado sigue igual.
- **No se re-resume el histórico** con el criterio nuevo del enricher (~25-30 $): vale para lo que llegue desde ahora.
- **RTVE** tiene un caso latente del fallo de H1: si una convocatoria suya no trae PDF de bases, su enlace es el listado. Hoy no pasa (sus enlaces son PDF) y no se toca.

## Respuestas de Laureano (18/12/2026)

1. **Bolsas públicas**: «Las bolsas públicas sí». Solo se quitan los contratos temporales sueltos; bolsas e interinidades públicas siguen avisando.
2. **SPMAS «Empresa cliente»**: «Sí, si no son temporales». SPMAS se sigue leyendo, solo para esas ofertas, en Madrid.
3. **Spec 002**: «Aparcarla». Sus tareas pendientes pasan al relevo del núcleo.
