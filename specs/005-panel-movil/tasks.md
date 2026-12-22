# Tareas — 005 Panel para el móvil

Spec: [`spec.md`](spec.md) · Plan, pérdidas y revisión: [`plan.md`](plan.md). Cada fase se puede parar sin dejar nada a medias.

## 0 · Decidir
- [x] Medir el panel actual y hacer tres maquetas con procesos reales
- [x] Laureano elige: la mezcla, igual en los dos bots, con lluvia de fondo y texto con bloque verde
- [x] Segunda maqueta con datos reales de los dos bots
- [x] Plan detallado, lista de pérdidas y revisión adversarial con los datos de producción
- [x] Visto bueno a las pérdidas y a la ficha corta con IA (menos de 1 $ al mes)
- [ ] Leídos los dailies del 23/12 (Laureano pidió publicar sin esperar)

## 1 · Procesos (núcleo)
- [x] `procesos.py`: juntar por reglas del perfil, por centro y título, y por dirección y título (R4)
- [x] Separar promoción interna y turno libre en `mismo_proceso` (R5), también en Telegram
- [x] Estados según la fase, no solo el plazo (R2); «sin fecha de cierre» (R6); exclusiones del perfil (R7)
- [x] Fecha escrita antes que calculada, y exportar `deadline_estimated` (R9); fuera los cambios que se anulan (R10)
- [x] Bolsas siempre abiertas, declaradas en el perfil
- [x] Tests con los casos reales de la revisión; suite en verde sin tocar los existentes
- [x] Revisar a mano todos los procesos de enfermería y los vivos de docencia

## 2 · Fichas
- [x] `fichas.py` y su tabla, aparte del enricher; recurso sin IA
- [x] Probar con la IA real y leer las 55 fichas distintas que salieron
- [ ] Rellenar lo que ya hay: se paró al acabarse el saldo de la API; se rellenan solas cuando lo haya (40 por daily)
- [ ] Comprobar con la IA real el arreglo de Haiku (D114)

## 3 · El panel, los dos bots a la vez (sin pasar por `nuevo.html`, D109)
- [x] `vigia/panel/` en el núcleo, con la letra incluida, y el paso de copia en cada `daily.yml` (R17, R19)
- [x] Portada: con plazos, **sin plazos** (R1), con novedades y con aviso de lectura (R12)
- [x] Lista con buscador y cerradas; Pregunta con las cuatro preguntas; Detalle con tasa, requisitos, bases e inscripción
- [x] Direcciones por pantalla y botón «atrás» (R13); desplazamiento sobre el radar (R14); de 320 px a escritorio (R15)
- [x] Teléfonos bajos (Safari con sus barras): tarjeta y botón a la vista (v0.22.1)
- [x] Texto tecleado en 1,2 s como mucho (R16)
- [ ] Pruebas automáticas en el CI del núcleo: cinco anchos, tres días tipo, «reducir movimiento»
- [x] Las mismas pruebas, a mano, con el navegador emulando el teléfono
- [ ] Probado en un teléfono real

## 4 · Uso real
- [ ] Una semana en el teléfono de Laureano, y ajustes

## 5 · Cambio
- [x] El nuevo pasa a la portada; el actual queda en `clasico.html`

## 6 · Telegram
- [x] Cada aviso enlaza a su proceso en el panel
- [ ] Visto en el primer aviso real

## Después, si apetece
- [ ] Avisos de Telegram solo de lo fijado (diseño en `historico/BACKLOG.md` de vigia-enfermeria)
