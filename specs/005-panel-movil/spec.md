# 005 · Panel para el móvil: procesos, no avisos

Encargo de Laureano (22/12/2026): mejorar el panel pensando primero en el teléfono, con una experiencia muy cuidada, efectos suaves y lentos, estilo hacker/Matrix, navegación intuitiva y que aporte valor. «Sé valiente, quiero efecto wow».

**Estado: propuesta.** Falta que Laureano elija. Las tres maquetas se pueden tocar en <https://claude.ai/artifact/GZQgUrgdt38DomaQptDVXh> (privado, de Laureano).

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

**Recomendación:** en enfermería, el Radar de portada y La línea al abrir un proceso, con la pregunta «¿Cuál me encaja?» del Operador. Docencia, después y con el Operador de portada, porque el radar se le llena.

## Reglas de diseño, valen para las tres
- Todo en español. Se usa con el pulgar: botones de 44 px o más, lo importante abajo.
- Lo primero que se ve es qué está abierto y cuántos días quedan.
- Verde: se puede pedir. Ámbar: en marcha. Gris: por venir. Nunca solo el color: siempre con palabra.
- Efectos de 0,8 a 3 s, sin parpadeos. Nunca retrasan la lectura ni tapan un botón. Con «reducir movimiento» en el teléfono, todo quieto. Con la página en segundo plano, la animación se para.
- Las respuestas del Operador las escribe el código con los datos del día: sin IA al abrir el panel y sin coste.

## Lo difícil: juntar los avisos de un mismo proceso
Las tres lo necesitan. Por orden:
1. Misma dirección: junta las repeticiones de una página vigilada.
2. Misma convocatoria citada en el texto (orden, referencia o número): une los anuncios del BOCM con su ficha.
3. Lo que quede dudoso **no se junta**: es peor mezclar dos procesos que ver uno repetido. Ejemplo: el turno libre y la promoción interna de la Comunidad tienen títulos casi iguales y son procesos distintos.

## Qué no cambia
- La búsqueda, los avisos de Telegram ni la IA. Es un fichero de datos más (`procesos.json`) y otra página.
- `items.json` y los demás ficheros siguen igual: los bots no se rompen.
