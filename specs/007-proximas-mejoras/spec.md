# 007 · Próximas mejoras: investigación previa

**Carpeta**: `specs/007-proximas-mejoras/` · **Fecha**: 2026-12-28 · **Estado**: utilidad medida el 28/12 en [`resultados.md`](resultados.md); falta que Laureano elija. **Nada construido.**

> **Si algo no cuadra, mandan los resultados.** Esto es la investigación previa, y la medida corrige dos cosas: la EMT no compensa y a TES no hace falta abrirle ofertas a mano.

**Lo que se pidió** (Laureano, 28/12/2026): «Apúntalo todo como pendiente para que lo analicemos más adelante. Haz una pequeña investigación funcional y técnica y guárdalo».

**Cómo se ha mirado**: las bases y los paneles de producción tras los dailies del 28/12, el código del núcleo y una petición normal a cada web. Las webs se han probado **desde la nube de Claude, no desde GitHub**, que es donde corre el bot y a quien bloquean algunas (Colejobs, Workday, ISCIII). Ninguna fuente está validada hasta leerla desde Actions.

## Resumen

| # | Mejora | Bot | Tamaño | Qué falta para empezar | Impresión |
|---|---|---|---|---|---|
| 1 | Empresas finales | enfermería | pequeño por portal | La lista de empresas | Empezar por aquí, con criterio de abandono |
| 2 | Ordenar las ofertas de español | docencia | medio | Seis respuestas de quien recibe los avisos | La que más cambia el día a día |
| 3 | Bolsas de otras comunidades | docencia | medio cada una | Saber si le interesan | Preguntar antes de medir |
| 4 | Organismos sin fuente propia | enfermería | pequeño (EMT) a medio | Nada | Solo EMT parece clara |
| 5 | InfoJobs | los dos | medio | Clave y decisión sobre las condiciones | Para docencia, sí; para enfermería, menos de lo que parecía |
| 6 | Seguir u olvidar | los dos | grande | La respuesta del 31/12 | Ya diseñada en la spec 006 |
| 7 | Calendario de lo que no se vigila | docencia | pequeño | El visto bueno | Barata y segura |
| 8 | TES, se queda o no | docencia | pequeño | Mirar una muestra a mano | Con fecha: **8/1/2027** |

## 1 · Enfermería: empresas finales

**Para qué.** Desde que se quitó lo temporal (18/12) hay cinco avisos útiles nuevos, todos públicos. De ePreselec salieron 56 avisos desde el 16/10: 55 llevaban «temporal» en el título y ninguno era de «empresa cliente».

**Qué haría.** Añadir portales de empresas grandes que contraten su propia enfermería del trabajo, solo en Madrid y con las reglas de la spec 003: fijo y nunca un servicio de prevención ajeno.

**Lo comprobado**, con el lector `sap_successfactors` del núcleo tal como está:

| Portal | ¿Lo lee? | Enfermería hoy |
|---|---|---|
| ILUNION | sí | 5 ofertas, todas de residencias o centros de día: fuera del perfil |
| MAPFRE | sí, 65 de 80 ofertas | ninguna |
| Telefónica | en parte, 55 de 178 | ninguna |

- **Hace falta un cambio**: el lector mira cinco páginas de diez en diez y se queda corto en portales grandes. Pedir solo Madrid (`?locationsearch=Madrid`) tampoco lo arregló en Telefónica. Habría que poder subir el tope por empresa, sin tocar a las demás.
- **ILUNION da la fecha de hoy a todo**: su listado no la trae donde el lector la busca. Sin arreglarlo, no se sabe qué es nuevo.
- **Con menos opciones**: Airbus y Repsol usan Workday, que bloquea a GitHub (D63). Iberia y Mercadona contestan 403 y no se fuerzan. El Corte Inglés abre, pero con un sistema propio.
- **Sin respuesta en la dirección probada**, que era supuesta: Acciona, Naturgy, Enagás, Indra, Mahou y Prosegur. No quiere decir que bloqueen; hay que buscar la buena.

**Lo que no se sabe**: qué empresas tienen enfermería propia. La búsqueda no dio ninguna lista fiable. Que un portal se lea no significa que publique estas plazas.

**Primer paso**: sacar la lista de ofertas reales antiguas y de quien trabaja en ello, no de suposiciones. **Abandono propuesto**: si en tres meses ningún portal da una oferta útil, se quitan.

## 2 · Docencia: ordenar las ofertas de español

**Para qué.** Desde el 16/10, 382 de 450 avisos útiles son de español para extranjeros. De los 143 procesos abiertos del panel, 114 son solo de fuera de España.

**Lo que ya hay en los datos** (143 abiertos; contado por palabras, aproximado):

| Dato | Cuántos lo dicen |
|---|---|
| Lugar | 140; el mismo país sale escrito de varias maneras («EAU», «Emiratos Árabes Unidos», «Abu Dhabi (EAU)») |
| Algún requisito | 103; los otros 40 no dicen nada, casi siempre porque TES no se deja leer |
| Certificado o licencia del país | 26 |
| Habilitación británica (QTS o PGCE) | 19 |
| Francés, para dar clase o como requisito | 16 |
| Doctorado | 11 |
| Permiso de trabajo o visado | 8 |

**Qué haría.** No descartar nada: lo que encaja sale primero y entero; lo que pide algo que no tiene, en una línea al final o solo en el panel, con el motivo. Lo que no se sabe se trata como posible.

**Cómo.** Normalizar el país en código, sin IA. Para los requisitos, un dato nuevo de la IA con valores cerrados (habilitación, idioma, visado, doctorado), solo desde ese día: repasar lo guardado cuesta dinero. El orden, en `mensaje_claro.py` y en el panel.

**Cuidado con la privacidad.** Los tres repositorios, sus bases y sus paneles son **públicos**. Lo que conteste (títulos, idiomas, países) no puede ir al perfil ni a la base: iría en un secreto de GitHub y, en el panel, guardado en su teléfono. Ojo también con el motivo: «te falta el QTS», publicado, dice qué no tiene. Tendría que salir solo en Telegram.

**Preguntas para quien recibe los avisos**
1. ¿A qué países irías, y a cuáles no?
2. ¿Qué títulos tienes para dar clase, y tienes QTS u otra habilitación extranjera?
3. ¿Darías clase también de francés, inglés u otra materia? ¿En qué idiomas te defiendes?
4. ¿Podrías empezar a mitad de curso o solo en agosto o septiembre?
5. ¿Universidad, colegio, academia, online? ¿Alguno no?
6. ¿Lo que no encaja lo quieres ver en una línea o solo en el panel?

## 3 · Docencia: bolsas de otras comunidades

**Para qué.** El BOE trae las oposiciones y los traslados de todas. Las bolsas y listas de interinos pueden salir solo en el boletín o en la web de cada una. Aún **no se ha medido** cuántas se pierden de Geografía e Historia (0590-005) o de Español en las escuelas de idiomas (0592-006).

| Comunidad | Lo comprobado |
|---|---|
| Castilla y León | El BOCYL tiene RSS y abre, pero trae una entrada por boletín, no por anuncio. Educación tiene páginas propias de interinos y de «listas dinámicas». La de agosto de 2026 abría Latín, Portugués, Informática…; en lo leído no salía Geografía e Historia |
| Castilla-La Mancha | La portada del DOCM abre y enlaza los PDF del día; la dirección de RSS probada da error. Educación publica llamamientos telemáticos (11/2 y 27/5/2026) |
| Extremadura | El DOE abre y tiene RSS por secciones |
| Andalucía | El BOJA no contestó a la prueba |

**Primero, la pregunta**: ¿trabajaría de interino fuera de Madrid? **Sí** (Laureano, 28/12). Queda contar a mano un año de una sola comunidad y construir solo si salen al menos dos convocatorias útiles.

## 4 · Enfermería: organismos sin fuente propia

Hoy se ven si publican en el BOE o en el BOCM.

| Organismo | Lo comprobado | Impresión |
|---|---|---|
| **EMT** | Página clara: una línea por convocatoria, con fecha y enlace propio. Una de «PRL y Salud Laboral» en julio de 2026; ninguna de enfermería | La mejor candidata. Un lector pequeño |
| **FNMT** | Abre; páginas de empleo fijo y de bolsas. Hoy, nada de enfermería | Posible, después de la EMT |
| **Majadahonda, Pozuelo** | Abren; hoy, nada de enfermería. Desde la v0.19.0 el BOCM ya abre los anuncios de los ayuntamientos | Solo si se demuestra que algo no pasa por el BOCM |
| **Alcobendas, Móstoles** | 403 | No se fuerza |
| **Paradores, INIA** | No contestaron a la prueba | Repetir antes de descartar |

## 5 · InfoJobs

**Técnica.** La API oficial sigue viva: sin clave contesta 401. Tiene página para registrar una aplicación. La clave es de una cuenta de InfoJobs, así que la tiene que sacar Laureano, y va en los secretos de GitHub.

**La pega.** Según lo mirado el 16/10, sus condiciones prohíben «almacenar o exportar» los datos y crear «otro portal de empleo». El 28/12 no se ha encontrado la página para releerlas. Aquí la base y el panel son públicos, así que guardar siquiera título y enlace choca. La salida más prudente: avisar solo por Telegram y guardar un número que evite repetir, sin panel. **Eso no lo hace legal por sí solo**: hay que leer las condiciones al sacar la clave.

**Qué daría**
- **Docencia**: allí publican colegios que hoy no se ven, como Gredos San Diego.
- **Enfermería**: menos de lo que parecía. En una búsqueda del 28/12, casi todo lo de Enfermería del Trabajo en Madrid lo publicaban servicios de prevención, justo lo que se quitó en la spec 003. Es una búsqueda suelta, no una medida.

## 6 · Seguir u olvidar una convocatoria

Es la fase 5 y 6 de la [spec 006](../006-por-que-me-llega/tasks.md): el diseño, los riesgos (R10-R12, R25-R28, R32, R37-R38) y las tareas ya están allí. **No se repite aquí.**
- Hoy el bot solo envía: no hay código que recoja toques. Telegram los guarda 24 horas y el daily no corre en fin de semana, así que haría falta una recogida corta cada día.
- Lo que elija cada uno no puede acabar en la base pública.
- **Alternativa barata**: marcar «me interesa» solo en el panel, guardado en el teléfono. No cambia los avisos.

## 7 · Docencia: calendario de lo que no se puede vigilar

**Para qué.** Hay cosas con fecha que ninguna fuente trae. La más clara, los lectores de español de Fulbright: la última convocatoria abrió el 10/9/2026 y cerró el 14/10/2026, y no sale en el BOE.

**Qué haría.** Una lista corta en el perfil (qué, cuándo mirar, enlace) y un aviso al llegar el día: «Suele abrir ahora; compruébalo», sin afirmar que está abierto. Candidatas, del [catálogo de docencia](https://github.com/tragabytes/vigia-docencia/blob/main/specs/001-buscar-fuentes-docencia/catalogo.md): Fulbright (1 de septiembre), y repasar PADI, Talento ECM y la lista de Español en escuelas de idiomas de Madrid, que el 16/10 constaba abierta de forma permanente.

**Cómo.** Vacía por defecto en `Profile`, para no tocar a enfermería. Se apunta lo ya avisado por año. Si el daily falla ese día, sale al siguiente. Cierra la tarea H4 de la spec 001 de docencia.

## 8 · Docencia: ¿se queda TES?

A prueba hasta el **8/1/2027** (D56-D59): se va si menos de la mitad de sus avisos son de verdad para el perfil.
- Desde el 19/12: 42 ofertas nuevas, y la IA dio por buenas 38. Pero decide casi solo con el título, así que **ese 90 % no sirve como prueba**.
- De esas 38, 18 tienen plazo y 5 dicen el colegio.
- **Cómo decidir**: abrir a mano unas 15 en un navegador y contar cuántas valen.

## Orden propuesto

1. **Antes del 8/1**: la muestra de TES (8) y las preguntas (2 y 3). No hay que programar.
2. **La 7**, por barata, y **la EMT** de la 4.
3. **La 2**, en cuanto haya respuestas.
4. **La 1**, con la lista de empresas hecha.
5. **La 5**, solo si las condiciones lo permiten. **La 6**, según lo que salga el 31/12.
