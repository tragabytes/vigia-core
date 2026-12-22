# 004 · Revisión nocturna: que no se pierda ningún aviso

Encargo de Laureano (22/12/2026): investigar el proyecto de noche en busca de optimizaciones, errores que anticipar, supervisión de las fuentes («¿estamos mirando en el sitio correcto?») y mejoras para quien recibe los mensajes; ordenar por impacto, planificar, revisar en contra y hacerlas de una en una.

## Límites acordados antes de empezar
- **Se fusiona** lo que sea arreglo o mejora interna, con la suite y el CI en verde y fácil de deshacer.
- **Se queda en un PR sin fusionar, con ejemplo**, lo que cambie qué se avisa o cómo se ve el mensaje.
- **Una fuente nueva se activa** solo si está medida, con criterio de abandono.
- No se reabre lo ya decidido, ni se toca el alcance de los perfiles.

## Cómo se investigó
- 45 dailies de cada bot (21/10 a 21/12): logs, bases de datos y dashboards de producción.
- Las ediciones del BOCM de 2026 (unas 300) y los BOE de octubre a diciembre, pasados por el código real.
- Tres revisiones independientes: cobertura de enfermería, cobertura de docencia y salud de los dailies.

## Hallazgos, por impacto
| | Hallazgo | Prueba | Qué se hace |
|---|---|---|---|
| A | **El BOCM de los ayuntamientos no se abría nunca.** El sumario dice «GETAFE» y se buscaba «ayuntamiento de getafe» | 0 de 5.051 anuncios municipales abiertos en 2026. Plaza fija de Enfermero/a del Trabajo de Getafe (22/10) avisada el 11/11 por el BOE | Arreglo |
| B | **Los PDF del BOCM se leían con las palabras pegadas** («ENFERMERO/ADELTRABAJO»); los patrones esperan espacios | 368 de 403 PDF municipales | Arreglo |
| C | **Una convocatoria con varias especialidades se descarta entera** si menciona matronas, pediatría o auxiliares | Defensa, BOE-A-2026-25212 (1/12): nombra Enfermería del Trabajo en el título. En docencia, 4 del BOE por «educación infantil» en un anexo | PR sin fusionar |
| D | **La IA descarta lo que el perfil busca a propósito** | Gestión de Organismos Autónomos, Sanidad y Consumo (BOE-A-2026-26700, 21/12): 31 plazas del área de Enfermería | PR sin fusionar |
| E | **«No he podido abrir la página» se guardaba como «no interesa»** | Policía Nacional (BOE-A-2026-795) y Elche (BOE-A-2026-10472) | Arreglo |
| F | **Las averías largas se detectan, pero nadie se entera** | Workday 34 días, TES 30, CODEM 5 | Arreglo |
| G | **Un aviso se da por enviado antes de enviarlo**; si el run se cae o Telegram lo rechaza, se pierde | Lectura del código; docencia perdió 3 trozos el 19/10 | Arreglo |
| H | **Los plazos «N días hábiles desde…» no se calculan en docencia** | 0 plazos estimados en toda su base; profesores visitantes en EE. UU. (cierra el 28/12) sin recordatorio | PR sin fusionar |

El estado de cada uno está en [`tasks.md`](tasks.md); las decisiones, en `DECISIONES.md` desde la D78.
