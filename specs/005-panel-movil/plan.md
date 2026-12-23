# Plan detallado — 005 Panel para el móvil

Spec: [`spec.md`](spec.md) · Estado de cada tarea: [`tasks.md`](tasks.md). Escrito el 22/12/2026, contrastado con las bases de datos de producción de ese día. **Construido y publicado ese mismo día**; lo que salió distinto está en D109-D120 de [`DECISIONES.md`](../../DECISIONES.md).

## 1. Qué se pierde del panel actual
Nada se borra: el panel actual se queda entero en `clasico.html`, con sus datos, hasta que Laureano diga.

### Se podría echar de menos
| Hoy | En el nuevo |
|---|---|
| Ver cada aviso suelto, con su fecha de detección | Se ve el proceso. Los avisos sin cambio de fondo desaparecen; los que cuentan algo son un paso de su historia |
| Filtrar por fuente, categoría y rango de fechas; ordenar por columnas; «N de M» | Un buscador y el filtro por tipo |
| Ver los descartados y por qué (15 en enfermería, 470 en docencia) | Solo en el clásico |
| Los organismos vigilados, también los que no tienen nada (43 y 25) | Solo los que tienen algún proceso, al buscarlos |
| Tabla de fuentes: dirección, código HTTP, hora de comprobación y total de avisos de cada una | Solo si se ha leído todo hoy y, si no, qué falta y desde cuándo |
| Cómo suscribirse al Telegram (escribir al responsable con el `chat_id`) | Fuera. Si alguien más llega al bot por ahí, hay que decirlo |

### Se va sin sustituto, porque no ayuda a decidir nada
- Barra de arriba: «SYSTEM ONLINE» (texto fijo: lo diría aunque el bot llevara un mes parado), reloj UTC, próxima ejecución.
- Portada: nodo, versión, commit, texto en inglés y los tres contadores (días vigilando, avisos guardados, fuentes en línea).
- Gráficos de avisos por fuente y por categoría.
- En cada aviso: `id_hash`, retraso de detección, modelo de IA.
- La terminal de suscripción: es un simulacro, no conecta con nada.
- El diagrama de funcionamiento, los últimos commits y el pie.
- Panel de ajustes oculto (parpadeo, densidad, sonido) y `?debug`.

### Se conserva, con otra forma
| Hoy | En el nuevo |
|---|---|
| Lo de hoy | «Nuevo desde tu última visita»: sirve también si se entra el lunes o tras una semana |
| Campana de urgentes (7 días) | El titular y el centro del radar |
| Plazas, plazo, tasa, fase, resumen de la IA, enlace oficial y bases | En la historia del proceso. **La maqueta no enseñaba la tasa, las bases, los requisitos ni la inscripción: se añaden** |
| Histórico | «Cerradas», al final de la Lista, y en el buscador |
| Copiar enlace | «Compartir», con el menú del teléfono |
| Aviso de fuentes con fallos | Una línea en la portada, solo si afecta: ver 3.2 |

## 2. Revisión adversarial
Hecha contra los datos reales, intentando romper el plan y la maqueta. Repetible: las cifras salen de las ramas `state` del 22/12.

### Graves: obligan a cambiar el plan
| # | Hallazgo | Prueba | Cambio |
|---|---|---|---|
| R1 | **La portada de enfermería saldría vacía casi siempre** | 138 de los últimos 240 días sin ningún plazo abierto, y nunca más de 2 a la vez. Hoy, ninguno. Subirá algo: desde el 22/12 entran plazas sin especialidad | Diseñar primero el día sin plazos (3.2), que es el normal |
| R2 | **«Tiene plazo» no es «se puede pedir»** | El único plazo vivo hoy en enfermería (25/12) es para que elijan destino los que ya aprobaron | Verde solo si la fase es de convocatoria. Los demás plazos, en ámbar y diciendo para quién son |
| R3 | **La maqueta llevaba cosas escritas a mano** que los datos no traen: nombre corto, lugar, a quién le encaja, «se espera» y «abierta de forma permanente» | Con reglas automáticas, Getafe sale como «Convocatoria para proveer una plaza.»; 105 de 328 títulos pasan de 60 letras | La IA escribe una ficha corta por proceso (4.3). «Se espera» sale de una tabla fija, y solo en oposiciones |
| R4 | **Juntar por dirección mezcla procesos** | `codem.es/Canales/Ficha.aspx` tiene dos noticias distintas; un listado de interinos, 7 títulos | Dirección **y** título sin el sufijo `[snapshot]` |
| R5 | **La regla que ya usa Telegram mezcla promoción interna y turno libre** | `mismo_proceso` junta 3 avisos de promoción interna con los de la oposición libre | Se separan. Arregla también el mensaje de Telegram |
| R6 | **Faltaban ofertas en la maqueta de docencia** | 33 ofertas recientes sin fecha de cierre, 28 de ellas de TES | Grupo propio, «Sin fecha de cierre»: ni «abierta» ni escondida |
| R7 | **Saldrían ofertas que Laureano ya excluyó** | 55 avisos de contratos temporales anteriores a la regla siguen como relevantes | El panel aplica las exclusiones del perfil al enseñar |

### Importantes
| # | Hallazgo | Cambio |
|---|---|---|
| R8 | El «qué hacer» de la IA caduca: el 16/11 decía «proceso concluido» y el 12/12 se movió | La frase la escribe el código con la fase y las fechas de hoy. La de la IA solo se usa en procesos abiertos |
| R9 | Dos fechas para lo mismo: 25/12 calculada, 28/12 en la ficha oficial | Manda la escrita; la calculada se marca «calculada». Ese dato (`deadline_estimated`) hoy no se exporta |
| R10 | Los cambios que se deshacen solos ensucian la historia («el calendario retrocede») | Solo entran cambios de fondo; dos que se anulan no salen |
| R11 | Los días se calcularían al exportar: el domingo dirían los del viernes | Los calcula el teléfono, con fecha de Madrid |
| R12 | Si el bot se para, el panel seguiría tan tranquilo | Si falta el daily de un día laborable, lo dice en ámbar en la portada |
| R13 | En Android, «atrás» se saldría del panel en vez de cerrar la ficha | Cada pantalla y proceso con su dirección (`#p/…`). De paso, se pueden compartir |
| R14 | El radar ocupa media pantalla y no deja desplazarse | Arrastrar de lado explora; de arriba abajo desplaza |
| R15 | La maqueta es de 390×844 fijos | De 320 px a escritorio (dos columnas desde 900 px) |
| R16 | Teclear el titular retrasa el dato principal más de 2 s cada vez que se entra | Máximo 1,2 s, se completa al tocar y solo la primera vez de cada visita. Las cifras salen al instante |
| R17 | Dos copias del panel acaban siendo distintas: a la de docencia ya le faltan dos arreglos | Un solo panel dentro del núcleo; los bots lo copian al publicar (4.4) |
| R18 | El panel de docencia descarga 1,4 MB (250 KB comprimidos) cada vez | `procesos.json`, menos de 60 KB comprimido; el detalle de lo cerrado, aparte y solo al buscarlo |
| R19 | La letra se pide a Google en cada visita | Se sirve desde el propio panel |
| R20 | Fijar solo se guarda en ese teléfono y no avisa de nada | Se queda, sin prometer más |

### Lo que aguanta
- Juntar TodoELE y TES por centro, puesto y título funciona: 404 avisos dan unos 295 procesos, y no mezcla los dos puestos distintos de Boston College.
- 54 puntos caben en el radar.
- La lluvia, el bloque verde y las tres pantallas se quedan.

## 3. El panel

### 3.1 Regla para los textos
Un texto se queda solo si responde a una de estas: **¿puedo pedirla?, ¿cuánto me queda?, ¿qué tengo que hacer?, ¿me sirve?, ¿qué ha cambiado?** Criba de la maqueta:

| Texto | Qué se hace |
|---|---|
| «El bot ha mandado 1 aviso» / «Aquí se han juntado 65 avisos» | Fuera |
| «Cuando se apruebe una plaza… aparecerá aquí» | Fuera, y el filtro también: con 0 no se enseña |
| «Leído a las 9:12» | Fuera si hoy se leyó todo. Sale en ámbar cuando no |
| «> No la tengo» (repite lo que se acaba de tocar) | Fuera: queda marcado el botón |
| «Ver su historia» | «Ver detalles»: ahí están también la tasa, los requisitos y las bases |
| «Abiertas 3», «En marcha 3» | Se quedan: dicen cuánto hay y filtran |
| «Ya no se piden, pero se siguen» | Fuera. En su lugar, el último movimiento |
| «Vale con el título de Enfermería» | Se queda: es lo que decide |
| Resumen de la IA | Solo lo que no esté ya en el título, la cifra o los requisitos |

### 3.2 Pantallas
**Radar (portada).** Un titular, el radar y la ficha del elegido.
- *Con plazos*: «2 abiertas. San Fernando cierra en 19 días.»
- *Sin plazos*: «Nada que pedir hoy.» y el último movimiento de lo que sigue en marcha. El radar enseña lo que está en marcha en ámbar y la ficha se abre en lo último que cambió.
- *Con novedades*: esos puntos laten y la ficha empieza por ellos.
- Una línea de aviso, solo si una fuente lleva 3 días sin leerse o si hoy no hubo lectura.
- El ángulo significa algo: cada sector es un tipo (docencia: España, online y fuera; enfermería: fijas y bolsas). Se prueba con los 54 puntos; si apelotona, se vuelve al reparto actual.

**Lista.** Por urgencia: fijadas, esta semana, este mes, más adelante, sin fecha de cierre, en marcha, por venir y cerradas (plegadas). Buscador sin tildes ni mayúsculas.

**Pregunta.** Solo lo que las otras dos no contestan:
1. «¿Qué ha cambiado desde mi última visita?»
2. «¿Cuál me encaja?» La respuesta se recuerda y marca los puntos del radar y la lista.
3. «¿Qué se mueve pronto?» Fechas ya publicadas de lo que está en marcha.
4. «¿Se ha leído todo?» Fuentes que fallan y desde cuándo.

«¿Qué puedo pedir?» se quita: es la portada.

**Detalle.** Por orden: cuánto queda, qué hacer, si te sirve (requisitos, tasa y plazas), enlaces (inscripción, bases y convocatoria) y la línea de tiempo con lo que cambió en cada fecha. Botones: Fijar, Compartir y el enlace principal, que es la inscripción si existe.

### 3.3 Efectos
| Efecto | Cuándo | Cuánto |
|---|---|---|
| Lluvia | Siempre, detrás de todo; sopla al cambiar de pantalla | 20 imágenes por segundo; se para con la pantalla apagada |
| Bloque verde con estela | Titular y nombre del proceso | 1,2 s como mucho |
| Barrido del radar | Portada; cada punto brilla al pasar | Una vuelta cada 10 s |
| Cambios que caen y se posan en la línea de tiempo | Al abrir un detalle: **una gota por cada cambio de verdad** | 2,5 s |
| Paso entre pantallas | Al tocar | 0,6-1 s, y se puede usar desde el primer instante |

Todo toque responde en menos de 0,1 s. Con «reducir movimiento», todo quieto y completo.

## 4. Los datos

### 4.1 Juntar (`vigia/procesos.py`)
Por orden: reglas del perfil (`mismo_proceso`, corregidas) → centro, puesto y título en los portales de ofertas → dirección y título. Si hay duda, no se junta. El identificador es el del aviso más antiguo, para que lo fijado y los enlaces sigan valiendo; si dos procesos se unen, el viejo queda como alias.

### 4.2 Estado
| Estado | Cuándo |
|---|---|
| Abierta (verde) | Fase de convocatoria y plazo sin vencer; o bolsa que el perfil declara siempre abierta |
| Sin fecha de cierre (verde, sin cifra) | Oferta vista hace menos de 45 días y sin plazo |
| En marcha (gris desde la spec 006; antes, ámbar) | Proceso público con algún movimiento en 120 días |
| Por venir (gris) | Plaza aprobada sin convocatoria |
| Cerrada | El resto |

### 4.3 Ficha corta (`vigia/fichas.py`)
Una llamada corta a la IA por proceso nuevo o con cambio de fondo: título de hasta 45 letras, nombre de hasta 14, lugar y a quién le sirve. **Va aparte del enricher**: no toca el prompt que decide qué se avisa. Se guarda en una tabla nueva. Si falla, se usan el título recortado y el organismo.
- Coste estimado con Sonnet 4.6 y los precios de la spec 002: unos 0,004 $ por proceso. Son **menos de 1 $ al mes** y unos 1,5 $ una vez para lo que ya hay.
- «Se espera», por tabla: convocatoria → lista de admitidos → examen → notas → destino. Solo en oposiciones.

### 4.4 Dónde vive
- `vigia/panel/` en el núcleo: `nuevo.html`, `.css`, `.js` y la letra. Va en la etiqueta, como el resto.
- Un paso nuevo en el `daily.yml` de cada bot los copia antes de publicar. Lo propio (nombre, tipos, pregunta) está en el perfil y sale en `panel.json`.
- Si algo del panel falla, el daily sigue: ni la búsqueda ni Telegram dependen de él.

## 5. Fases
Cada una se puede parar sin dejar nada a medias. Empieza tras leer los dailies del 23/12.

| Fase | Qué | Se pasa a la siguiente si |
|---|---|---|
| **1 · Procesos** | `procesos.py`, estados, `procesos.json`, R4-R11 | Suite en verde sin tocar los tests que hay; revisados a mano los ~33 procesos de enfermería y todos los vivos de docencia: **ninguna mezcla** |
| **2 · Fichas** | `fichas.py` y la tabla | Leídas todas las de procesos vivos: ningún dato inventado; coste medido |
| **3 · Panel en `nuevo.html`** | Las tres pantallas y el detalle, en los dos bots a la vez | Pruebas a 320, 360, 390, 430 y 1280 px sin errores, con día vacío, día normal y 54 abiertas; menos de 150 KB en total y legible en 1,5 s con 4G |
| **4 · Uso real** | Una semana en el teléfono de Laureano | Encuentra lo abierto en 5 s y nada de lo perdido le hace falta |
| **5 · Portada** | El nuevo pasa a `index.html`; el actual, a `clasico.html` | — |
| **6 · Telegram** | Cada aviso enlaza a su proceso en el panel | — |

**Marcha atrás**: hasta la fase 5 el panel actual no se toca. Después, es cambiar un fichero por otro.

**No entra**: avisos solo de lo fijado, cuentas de usuario ni sincronizar entre teléfonos.
