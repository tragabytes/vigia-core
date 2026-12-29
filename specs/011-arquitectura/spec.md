# 011 · ¿Es óptima la arquitectura? Errores, bloqueos y acierto

**Estado (29/12/2026)**: construidas las opciones 1 y 2, en la v0.29.0 («Adelante con la 1 y la 2», Laureano; [`tasks.md`](tasks.md)). Las demás, sin decidir. El análisis lo pidió Laureano: «si la arquitectura es óptima en cuanto a reducir el número de errores, bloqueos a bots, y precisión […] o si habría resultados mejorables aunque sea pagando».

**Respuesta corta**: es buena guardando y avisando; no lo es en desde dónde lee ni en cuánto ve. Lo que más falta no lo arregla un modelo de IA mejor.

## Cómo se ha medido
102 dailies (50 de docencia y 52 de enfermería, del 27/10 al 29/12), las dos bases de producción tras el daily del 29/12, una muestra al azar de 45 «sí» y 45 «no» de docencia juzgada por Claude leyendo título y resumen, y tres peticiones normales a cada web que falla, desde una nube en EE. UU. que no es la de GitHub.

## 1 · Errores
| Fuente | Dailies con algún error |
|---|---|
| Colejobs (desactivada) | 7 de 7, bloqueo |
| Workday (desactivada) | 26 de 38, bloqueo desde el 16/11 |
| BOCM | 10 de 50 y 12 de 52 |
| ISCIII (desactivada) | 11 de 49 |
| CODEM (ya arreglada) | 7 de 52 |
| Universidades de Madrid | 7 de 52 |
| Las demás | del 0 % al 5 % |

- Los cortes del BOE y del BOCM **retrasan, no pierden**: desde el 24/12 se vuelven a pedir, y solo queda pendiente el BOCM del 29/12 en docencia.
- **Las 124 ejecuciones miradas salieron de EE. UU.** Es la región que apunta GitHub en cada registro.

## 2 · Bloqueos: dependen de desde dónde se pregunta
| Web | GitHub | Otra nube en EE. UU. (29/12) | Ordenador normal |
|---|---|---|---|
| Workday (CEU, ISP) | rechaza | unas veces responde y otras rechaza | sin mirar |
| ISCIII | rechaza | rechaza | responde (26/12) |
| Colejobs | rechaza | rechaza | responde (16/10) |
| BOE | 1-2 cortes de 50 | se corta, 3 de 3 | sin mirar |
| BOCM | 1 de cada 5 | responde, 3 de 3 | sin mirar |

Que España vaya mejor es lo probable, **no está probado**. Y menos con Workday: aquí ponía «responde» por las primeras peticiones del 29/12, pero ese mismo día, y desde la misma nube, rechazó después cinco de seis.

## 3 · Acierto de la IA
- **«No»**: 44 de 45 bien y uno dudoso. Ninguna oferta clara perdida.
- **«Sí»**: unos 40 de 45 bien. Lo que sobra: traslados de otras comunidades, promoción interna y Lengua para nativos.
- **Plazo de TodoELE**: igual que el campo «Fecha límite» de la web en 232 de 240. De los otros ocho, cuatro son cambios posteriores de la web que el bot ya tiene en un aviso más nuevo, y **cuatro son errores**: tres vacíos y uno con un día de más.
- **Los 17 concursos de traslados del 4/11** son casi el mismo texto: 13 «sí» y 4 «no». Es pedirle a la IA lo que resuelve una regla. **Ya se le explicó en sus instrucciones el 22/12**, y desde entonces no ha salido ninguno con que probarlo.
- **Segundo modelo en docencia**: discrepa en 62 de 555. En 28 añade avisos; buena parte son esos traslados y listas de interinos.
- **TES**: desde el 19/11 solo se conoce el título. Ningún modelo arregla un texto que no llega.

## 4 · Lo que no se ve
- De 451 avisos de docencia desde el 16/10, 382 son de TodoELE y TES. **De Historia en colegios de Madrid, cinco ofertas distintas en diez semanas** (10 avisos).
- **Una perdida por el bloqueo**: «Teacher of Spanish and French», The Aquila School (Dubái), de ISP, hacia el 11/12.
- **Una perdida por otra causa**: la bolsa 26/27 de Sociales y Humanidades del CEU en Madrid, abierta desde el 16/9. Workday se encendió el 19/10 y solo miraba lo nuevo. **Una fuente recién activada no ve lo que ya estaba abierto.**
- Una búsqueda en internet enseña más ofertas de Historia en colegios de Madrid que no están en la base, sin fecha fiable.

## 5 · Opciones, por orden
| | Qué | Coste | Qué arregla | Prueba antes de decidir |
|---|---|---|---|---|
| 1 | Reglas donde la web ya da el dato: «Fecha límite» de TodoELE; traslados, solo Madrid | 0 | Plazos vacíos y avisos de sobra | Repetir sobre la base |
| 2 | Al activar una fuente, repasar lo que ya está abierto | 0 | Ofertas como la del CEU | CEU e ISP |
| 3 | Leer desde un servidor en España | unos 5 €/mes | Cortes y bloqueos por origen | Una semana en paralelo, sin avisar |
| 4 | Buzón propio con las alertas de los portales | 0 | InfoJobs, LinkedIn, Indeed: lo mandan ellos | Dos semanas: cuántas nuevas trae |
| 5 | Repaso semanal con búsqueda de Claude | 1-2 $/mes (estimado) | Dice qué se escapa | Cuatro semanas |
| 6 | Agregador de pago (TheirStack) | 350 anuncios/mes gratis; 1.500 por 19 $ | Lo mismo que 4 | Con lo gratis |
| 7 | Modelo mejor | de unos 6 a unos 10-12 $/mes (estimado) | Poco | Banco de pruebas, 1-4 $ |

**No se propone**: servicios de pago para saltarse el anti-robots (regla 9), ni un ejecutor propio de GitHub en repos públicos (GitHub lo desaconseja por seguridad).

**Ojo con la regla 9 en la opción 3**: leer desde un servidor normal no es disfrazarse, pero si la web también lo rechaza ahí, se deja. Lo confirma Laureano antes de reactivar Workday, ISCIII o Colejobs.

## Límites
- La muestra la juzga Claude, no quien recibe los avisos, y con 45 casos el margen es de varios puntos.
- El coste de la IA sale de los registros y no cuenta las fichas del panel.
- De las alertas por correo solo se han confirmado LinkedIn (diarias, hasta 20) e Indeed.
