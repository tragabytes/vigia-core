# Especificación: callar un proceso

**Carpeta**: `specs/008-callar-un-proceso/` · **Fecha**: 2026-12-29 · **Estado**: borrador, pendiente de Laureano. **Se propone aparcarla.** Nada construido.

**De dónde sale**: apartado 6 de la [spec 007](../007-proximas-mejoras/resultados.md). Laureano pidió esta spec el 29/12.

## Por qué se propone aparcarla
Se daba por confirmada porque 53 de los 80 avisos de enfermería en seis meses eran de la oposición de la Comunidad de Madrid. **Laureano ha decidido que esa se sigue avisando** (29/12). Lo que queda:

| Bot | Qué se podría callar | Avisos en seis meses |
|---|---|---|
| Enfermería | Todo lo demás: 27 avisos de más de una docena de procesos. El que más, la bolsa de la Comunidad, con 6 | 27 como mucho |
| Docencia | Los traslados de Secundaria de Madrid, solo para funcionarios de carrera | 24, en 6 días |

En enfermería es, como mucho, un aviso por semana. Los traslados forman parte del alcance que fijó Laureano, y la convocatoria ya ha cerrado.

**Se retoma si** alguien dice «esto ya no me interesa» de un proceso concreto.

## Qué haría
Laureano dice qué proceso callar y Claude lo apunta en el perfil del bot. Sin botones: eso sigue en la fase 5 de la [spec 006](../006-por-que-me-llega/tasks.md).

1. **Dado** un proceso callado, **cuando** sale una lista, una corrección o un cambio de su página, **entonces** no llega a Telegram y sí queda en el panel.
2. **Dado** un proceso callado, **cuando** se abre un plazo nuevo para apuntarse, **entonces** llega como siempre.
3. **Dado** un proceso callado con un plazo que solo es para quien ya está dentro, **entonces** no llega su recordatorio.
4. **Dado** un aviso que no se sabe de qué proceso es, **entonces** llega.
5. **Dado** un bot sin nada callado, **entonces** todo sigue igual que hoy.

## Cómo
- Un campo nuevo en `Profile`, vacío por defecto. Se filtra en `main.py`, donde se decide qué se notifica y en los recordatorios.
- **No vale apuntar el `id` del proceso**: es el de su aviso más antiguo y puede cambiar. Se apunta el enlace de uno de sus avisos, y se calla el proceso que lo contiene.
- **Riesgo principal**: que se junten por error dos procesos y se calle el que no es. Por eso el log diría cada día qué se ha callado.
- **Privacidad**: la lista sería pública. Solo el enlace, sin de quién ni por qué.
