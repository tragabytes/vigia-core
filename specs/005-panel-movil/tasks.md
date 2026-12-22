# Tareas — 005 Panel para el móvil

Spec: [`spec.md`](spec.md). Cada fase se puede parar sin dejar nada a medias.

## 0 · Elegir
- [x] Medir el panel actual y hacer tres maquetas con procesos reales
- [x] Laureano elige: la mezcla, igual en los dos bots, con lluvia de fondo y texto con bloque verde
- [x] Segunda maqueta con datos reales de los dos bots
- [ ] Visto bueno para construir

## 1 · Juntar avisos en procesos (núcleo)
Empieza después de leer los dailies del 23/12, para no mezclar fallos.
- [ ] `procesos.json`: título corto, nombre corto para el radar, tipo, importancia, organismo, plazas, estado, días, qué hacer ahora, pasos con fecha y enlace
- [ ] Tests con casos reales: los 65 avisos de la Comunidad dan un proceso; su promoción interna, otro
- [ ] Revisar a mano la lista completa de enfermería antes de seguir
- [ ] Suite en verde sin tocar los tests existentes

## 2 · El panel nuevo, al lado del actual (enfermería)
- [ ] Página aparte (`nuevo.html`, con su `.js` y su `.css` en `web/`, sin subcarpetas: el daily copia `web/*` sin entrar en ellas)
- [ ] Radar, lista con buscador, pregunta e historia de cada proceso
- [ ] Lo propio de cada bot (nombre, pregunta), en un único bloque de configuración, para que el resto se copie sin tocar
- [ ] Histórico: decidir cómo se llega a los procesos ya cerrados (la maqueta no lo enseña)
- [ ] Fuentes y estado del bot, en una pantalla secundaria
- [ ] Probado a 360, 390 y 430 px, con «reducir movimiento» y con los datos de producción

## 3 · Cambio
- [ ] Una semana de uso real desde el móvil, y ajustes
- [ ] El nuevo pasa a la portada; el actual queda en `clasico.html`

## 4 · Docencia
- [ ] Los mismos ficheros con su configuración; comprobar con sus datos de producción (más de 50 plazos abiertos)
- [ ] Juntar la misma oferta cuando llega por TodoELE y por TES

## Después, si apetece
- [ ] Seguir un proceso: avisos de Telegram solo de los fijados (diseño en `historico/BACKLOG.md` de vigia-enfermeria)
