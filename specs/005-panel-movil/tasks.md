# Tareas — 005 Panel para el móvil

Spec: [`spec.md`](spec.md). Cada fase se puede parar sin dejar nada a medias.

## 0 · Elegir
- [x] Medir el panel actual y hacer tres maquetas con procesos reales
- [ ] Laureano elige una, o la mezcla recomendada

## 1 · Juntar avisos en procesos (núcleo)
Empieza después de leer los dailies del 23/12, para no mezclar fallos.
- [ ] `procesos.json`: título corto, organismo, plazas, estado, días, qué hacer ahora, pasos con fecha y enlace
- [ ] Tests con casos reales: los 65 avisos de la Comunidad dan un proceso; su promoción interna, otro
- [ ] Revisar a mano la lista completa de enfermería antes de seguir
- [ ] Suite en verde sin tocar los tests existentes

## 2 · El panel nuevo, al lado del actual (enfermería)
- [ ] Página aparte (`nuevo.html`, con su `.js` y su `.css` en `web/`, sin subcarpetas: el daily copia `web/*` sin entrar en ellas)
- [ ] Portada, detalle de proceso e histórico con buscador
- [ ] Fuentes y estado del bot, en una pantalla secundaria
- [ ] Probado a 360, 390 y 430 px, con «reducir movimiento» y con los datos de producción

## 3 · Cambio
- [ ] Una semana de uso real desde el móvil, y ajustes
- [ ] El nuevo pasa a la portada; el actual queda en `clasico.html`

## 4 · Docencia
- [ ] Misma base con su portada; medir antes que 64 plazos abiertos se manejan bien

## Después, si apetece
- [ ] Seguir un proceso: avisos de Telegram solo de los fijados (diseño en `historico/BACKLOG.md` de vigia-enfermeria)
