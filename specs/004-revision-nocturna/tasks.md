# Tareas — 004 Revisión nocturna

Spec: [`spec.md`](spec.md).

## A y B · El BOCM se lee entero y se entiende (v0.19.0)
- [x] Test con el caso real de Getafe; los anuncios municipales que no son de empleo no se abren
- [x] Sábados, «ayer» con su fecha, día sin boletín, dirección que deja de valer, PDF ilegible como error, reintento
- [x] `x_tolerance` medido en 18 PDF; los 17 avisos del BOCM de la base siguen saliendo
- [x] Probado contra la web real: el 22/10 avisa de Getafe con 0 errores
- [x] Primer daily (22/12): enfermería, 2 PDF sin leer por cortes; docencia, 0 errores. Se esperaba: `bocm … 0 errores` (o `N de M PDFs sin leer` con N pequeño) y ningún `sin edición` en día laborable

## E y G · Ningún aviso se pierde por el camino (v0.19.0)
- [x] Avisos apuntados hasta que Telegram los acepta; texto plano si rechaza el formato
- [x] Un «no» de la IA sin abrir la página no cuenta
- [x] Primer daily (22/12): ninguna línea de avisos recuperados de más

## F · Averías largas (v0.19.0)
- [x] Racha de días sin leer por fuente, en la base y en el dashboard; issue asignada a los 3 días
- [x] Primera avería real: llega el correo de GitHub. El 25/12 se abrió la [#76 de enfermería](https://github.com/tragabytes/vigia-enfermeria/issues/76) (el ISCIII, tres días), asignada a Laureano, y el correo llegó (comprobado el 26/12). Ni el asunto, «Fuentes averiadas (1)», ni el texto dicen qué fuente es
- [x] La issue de salud, solo a los 3 días seguidos y sin contar el probe si ese día se leyó algo (v0.21.0, D99)
- [x] Primer daily con v0.21.0: las issues #58 (enfermería) y #64 (docencia) se cierran solas (22/12, a las 15:39 y 15:23 UTC)

## H · Plazos en días hábiles (v0.19.0)
- [x] `vigia/plazos.py`, contrastado con 483 lecturas del BOE de octubre a diciembre (103 con plazo claro)
- [x] Primera convocatoria con plazo relativo: comparar a mano la fecha (23/12, la EGOA: BOE del 21/12, veinte días hábiles desde el siguiente → 21/1/2027, igual que el bot; la IA decía el 22)

## C, D y mensajes · Construido y apagado, o propuesto
- [x] `matching_amplio`, `seguir_tras_plazo_dias`, `mensaje_claro`, con ejemplos en [`ejemplos.md`](ejemplos.md)
- [x] Laureano enciende las cuatro primeras (22/12, D94)
- [x] Cambios de prompt (EGOA, traslados de otras comunidades, RRHH), probados en `eval-enricher` (D101-D104)
- [x] Llega el aviso de la EGOA (23/12: 31 plazas, cierra el 21/1/2027, `mensaje enviado a 2/2`)

## Publicar
- [x] Fusionar vigia-core#78 y comprobar la etiqueta v0.19.0
- [x] CI en verde y fusión en los dos bots
- [x] Primer daily de cada bot leído (D92)
- [x] v0.20.0 (D93-D98): núcleo #79, docencia #65 y enfermería #64 fusionados
- [x] v0.21.0 (D99-D108): publicada en el núcleo y en los dos bots el 22/12, sin esperar a los dailies
- [x] Leer los dailies del 23/12 (runs 51281687293 y 51282529570, los dos bien; resultado en `RELEVO.md`)
- [x] Daily del 24/12 con la v0.23.0: las 18 ofertas de TES, con su plazo en el panel (D121, D122). Comprobadas las 18 el 25/12
