# 005 · Panel para el móvil: procesos, no avisos

Encargo de Laureano (22/12/2026): mejorar el panel pensando primero en el teléfono, con una experiencia muy cuidada, efectos suaves y lentos, estilo hacker/Matrix, navegación intuitiva y que aporte valor. «Sé valiente, quiero efecto wow».

**Estado: publicado el 22/12/2026 en los dos bots (v0.22.3). Falta la semana de uso real.** Lo que cambió al construirlo: D109-D120 en [`DECISIONES.md`](../../DECISIONES.md). El detalle, lo que se pierde y la revisión adversarial están en [`plan.md`](plan.md); **si algo no cuadra, manda el plan**. A Laureano le gustaron las tres maquetas y pidió tres cosas (22/12): **un solo panel, igual en los dos bots**; que no se pierda la lluvia de fondo; y el texto que se teclea como en el panel actual, con el bloque verde en el hueco de la letra. La segunda maqueta ya lo lleva, con datos reales de enfermería y docencia, y la primera ronda sigue en otra página del mismo lienzo: <https://claude.ai/artifact/GZQgUrgdt38DomaQptDVXh> (privado, de Laureano).

## Qué falla hoy (panel de enfermería, medido el 22/12)
| Hallazgo | Medida |
|---|---|
| Enseña avisos, no procesos | 175 relevantes son 49 páginas distintas. La oposición libre de la Comunidad son 65 avisos: 31 de la ficha, 25 de la sede y 9 del BOCM |
| No dice qué se puede pedir | La primera pantalla son contadores y texto en inglés |
| Es larguísimo en el móvil | 18.010 px, unas 27 pantallas de un iPhone 13; el histórico es una tabla que se desplaza de lado |
| Etiquetas rotas | Las fuentes que `app.js` no conoce salen como `UNDEFINED` (ePreselec, entre otras) |

## Las tres propuestas
| | Idea | Lo mejor | Lo peor |
|---|---|---|---|
| **1. Radar** | Los procesos giran en un radar; cuanto más cerca del centro, antes vence | Se entiende de un vistazo; el más vistoso | Con muchas convocatorias se llena: docencia tiene 64 plazos abiertos |
| **2. La línea** | Un proceso por pantalla, deslizando; los avisos caen como lluvia y forman su línea de tiempo | Es lo que más valor da para seguir un proceso largo | No enseña todo a la vez |
| **3. El operador** | El panel habla: dice lo de hoy y se le pregunta con botones, sin escribir | El más fácil; vale igual para 7 procesos que para 64 | Hay que preguntar para ver el conjunto |

## El panel elegido: la mezcla, igual en los dos bots
Un solo código. Entre bots solo cambian los datos, el nombre y la pregunta de «¿Cuál me encaja?» (enfermería: si se tiene la especialidad; docencia: España, fuera u online).

| Pantalla | Qué hace |
|---|---|
| **Radar** (portada) | Cuanto más cerca del centro, antes cierra. Se toca un punto o se arrastra el dedo; abajo, qué es, cuántos días quedan y «Ver su historia» |
| **Lista** | Todo, por urgencia, con buscador y filtro por tipo. Los fijados, arriba |
| **Pregunta** | El Operador: responde con botones, sin escribir |
| **Su historia** | Al abrir un proceso desde cualquier pantalla: su línea de tiempo, lo que se espera después, fijar y enlace oficial |

**Con muchas convocatorias** (docencia: 63 avisos con plazo que, juntando repetidos, son 53 procesos, más los profesores visitantes, cuyo plazo hubo que calcular): cada punto se coloca solo; los importantes son más grandes y llevan nombre; los demás son puntos pequeños que muestran el suyo al tocarlos. Solo se pinta un nombre si cabe sin pisar otro.

## Reglas de diseño
- Todo en español. Se usa con el pulgar: botones de 44 px o más, lo importante abajo.
- Lo primero que se ve es qué está abierto y cuántos días quedan.
- Verde: se puede pedir. Ámbar: no lo sé. Gris: en marcha y por venir (cambiado con la spec 006, 23/12). Nunca solo el color: siempre con palabra.
- Efectos de 0,8 a 3 s, sin parpadeos. Nunca retrasan la lectura ni tapan un botón. Con «reducir movimiento» en el teléfono, todo quieto. Con la página en segundo plano, la animación se para.
- **La lluvia de fondo está en todas las pantallas**, muy tenue detrás del texto. Con «reducir movimiento» se ve quieta, no desaparece.
- **El texto se teclea con el bloque verde**: ocupa el hueco de la letra que viene y las recién escritas se apagan de verde claro a su color. El hueco del texto está reservado, así que nada salta. Solo en títulos y frases cortas. El nombre del bot conserva su errata y su corrección.
- Las respuestas del Operador las escribe el código con los datos del día: sin IA al abrir el panel y sin coste.

## Lo difícil: juntar los avisos de un mismo proceso
Por orden:
1. Misma dirección: junta las repeticiones de una página vigilada.
2. Misma convocatoria citada en el texto (orden, referencia o número): une los anuncios del BOCM con su ficha.
3. Lo que quede dudoso **no se junta**: es peor mezclar dos procesos que ver uno repetido. Ejemplo: el turno libre y la promoción interna de la Comunidad tienen títulos casi iguales y son procesos distintos.

## Qué no cambia
- La búsqueda ni la IA que decide qué se avisa. La ficha corta del panel es una llamada aparte (plan, 4.3). En Telegram solo cambia que la promoción interna deja de juntarse con el turno libre.
- `items.json` y los demás ficheros siguen igual: los bots no se rompen.
