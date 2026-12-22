# Tareas — 004 Revisión nocturna

Spec: [`spec.md`](spec.md).

## A y B · El BOCM se lee entero y se entiende (v0.19.0)
- [x] Test con el caso real de Getafe; los anuncios municipales que no son de empleo no se abren
- [x] Sábados, «ayer» con su fecha, día sin boletín, dirección que deja de valer, PDF ilegible como error, reintento
- [x] `x_tolerance` medido en 18 PDF; los 17 avisos del BOCM de la base siguen saliendo
- [x] Probado contra la web real: el 22/10 avisa de Getafe con 0 errores
- [ ] Primer daily: `bocm … 0 errores` (o `N de M PDFs sin leer` con N pequeño) y ningún `sin edición` en día laborable
