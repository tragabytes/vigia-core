# Lo que decides tú, con ejemplos

**22/12: encendidas las cuatro primeras (v0.20.0); la 5 y la 6, para otra sesión.** Lo de abajo es la propuesta tal como se presentó. Los mensajes son reales, sacados de las bases de producción.

| | Qué | Dónde se enciende | Recomendación |
|---|---|---|---|
| 1 | Mensaje claro | `mensaje_claro=True` en el perfil de cada bot | **Sí, en los dos** |
| 2 | Convocatorias que nombran varias especialidades | `matching_amplio=True` (enfermería) | **Sí en enfermería, no en docencia** |
| 3 | Seguir un proceso cuando ya cerró el plazo | `seguir_tras_plazo_dias=365` (enfermería) | **Sí en enfermería, no en docencia** |
| 4 | Calendario del Canal de Isabel II | añadir `"canal_isabel_ii_calendario"` a `_SOURCES_ENABLED` | Sí |
| 5 | EGOA Sanidad y Consumo en el prompt | texto abajo | Sí, probándolo antes |
| 6 | Traslados de otras comunidades y avisos dudosos de RRHH (docencia) | texto abajo | Sí, probándolo antes |

El perfil de enfermería está en `vigia/_default_profile.py`; el de docencia, en `vigia_docencia/profile.py`.

## 1 · Mensaje claro

Enfermería, 12/12/2026. **Antes** (3 avisos del mismo hecho):

```
🔔 Vigilancia Enfermería del Trabajo — 12/12/2026

🟡 ACTUALIZACIÓN en CM_FICHA_ENFERMERIA: Publicada relación complementaria de aprobados; plazo de acreditación y elección de plaza del 14 al 28 de diciembre de 2026. — Comunidad de Madrid — Dirección General de Función Pública
Comunidad de Madrid — Ficha Diplomado en Enfermería del Trabajo [snapshot 3b82bdbb79]
📊 Oposición · 9 plazas
⏰ Cierre: 10/06/2025 (cerrado hace 550 días)
🪪 Fase: Propuesta de nombramiento
📋 Requisitos: Título de Graduado/Diplomado en Enfermería o título universitario habilitante para el ejercicio de la profesión de Enfermería · Título de especialidad de Enfermería del Trabajo · Acceso libre (1 plaza reservada cupo dis…
🎯 Acreditar requisitos y elegir destino en Sede Electrónica CM entre el 14 y el 28 de diciembre de 2026 (Ref. E5783).
CM — Oposición acceso libre Diplomado Enfermería del Trabajo (Grupo II, Nivel 8, Área D). 9 plazas (1 discapacidad). Ref. E5783. Fase actual: acreditación de requisitos y elección de destinos (14-28 dic 2026).
🔗 https://www.comunidad.madrid/empleo/diplomado-enfermeria-trabajo
📌 bolsa

🟢 NUEVO en BOCM — Comunidad de Madrid – Consejería de Economía, Hacienda y Empleo – Dirección General de Función Pública
– Resolución de 30 de noviembre de 2026, de la Dirección General de Función Pública, mediante la que se publica relación complementaria de personas aspirantes aprobadas del proceso selectivo para el acceso, por el sistema general de acceso libre, a plazas de carácter laboral de la categoría profesional de Diplomado en Enfermería Especialista, Especialidad Enfermería del Trabajo (Grupo II, Nivel 8,  Área D) de la Comunidad de Madrid, y se procede al requerimiento de acreditación de cumplimiento de requisitos y elección de destinos
📊 Oposición · 1 plazas
⏰ Cierre: 25/12/2026 (en 13 días) — fecha estimada
🪪 Fase: Propuesta de nombramiento
📋 Requisitos: Título de Graduado/Diplomado en Enfermería o título universitario habilitante para ejercer la profesión de Enfermería · Título de especialidad de Enfermería del Trabajo · Homologación de titulaciones extranjeras si proc…
🎯 Presentar documentación acreditativa y elección de plaza en sede.comunidad.madrid en 10 días hábiles desde 11/12/2026 (hasta aprox. 25/12/2026).
CM publica relación complementaria de aprobados en oposición libre de Enfermería del Trabajo (Grupo II, Nivel 8, Área D) para cubrir 1 plaza vacante. Se requiere acreditación de requisitos y elección de destino en 10 días hábiles desde publicación (11/12/2026).
🔗 https://www.bocm.es/bocm-20261211-11
📎 Bases: https://sede.comunidad.madrid/oferta-empleo/diplomado-enfermeria-trabajo
📌 oposicion

🟡 ACTUALIZACIÓN en COMUNIDAD_MADRID: Publicada relación complementaria de aprobados; plazo de acreditación y elección de plaza del 14 al 28 de diciembre de 2026. — Comunidad de Madrid – Dirección General de Función Pública
Proceso de acceso libre para Diplomado en Enfermería Especialista en Enfermería del Trabajo (2025) [snapshot 3dcfaeb61c]
📊 Oposición · 9 plazas · 41,18€ tasa
🪪 Fase: Propuesta de nombramiento
📋 Requisitos: Título de Graduado/Diplomado en Enfermería o título universitario habilitante para el ejercicio de la Enfermería · Título de especialidad de Enfermería del Trabajo · Nacionalidad española o de Estado miembro UE (u otros…
🎯 Si figurás en la relación complementaria de aprobados, acredita requisitos y elige plaza en sede CM del 14 al 28/12/2026.
Oposición libre Enfermería del Trabajo CM (2025). 9 plazas (8 generales + 1 discapacidad). Fase actual: relación complementaria aprobados; plazo acreditación requisitos y elección de plaza del 14 al 28/12/2026.
🔗 https://sede.comunidad.madrid/oferta-empleo/diplomado-enfermeria-trabajo
📌 oposicion


🛰️ Panel completo: https://tragabytes.github.io/vigia-enfermeria/
```

**Después** (lo que va entre corchetes son enlaces que se tocan):

```
🔔 Vigilancia Enfermería del Trabajo — 12/12/2026

🟢 Diplomado en Enfermería del Trabajo (Comunidad de Madrid)
🏛️ Comunidad de Madrid – Consejería de Economía, Hacienda y Empleo – Dirección General de Función Pública
🔄 Publicada relación complementaria de aprobados; plazo de acreditación y elección de plaza del 14 al 28 de diciembre de 2026.
⏰ Cierre: 25/12/2026 (en 13 días) — fecha estimada
🎯 Presentar documentación acreditativa y elección de plaza en sede.comunidad.madrid en 10 días hábiles desde 11/12/2026 (hasta aprox. 25/12/2026).
📊 Oposición · 1 plaza · Propuesta de nombramiento
📋 Título de Graduado/Diplomado en Enfermería o título universitario habilitante para ejercer la profesión de Enfermería · Título de especialidad de Enfermería del Trabajo · Homologación de titulaciones extranjeras si proc…
CM publica relación complementaria de aprobados en oposición libre de Enfermería del Trabajo (Grupo II, Nivel 8, Área D) para cubrir 1 plaza vacante. Se requiere acreditación de requisitos y elección de destino en 10 días hábiles desde publicación (11/12/2026).
🔗 [BOCM] · [Bases] · [Ficha de la Comunidad de Madrid]


🛰️ Panel completo: https://tragabytes.github.io/vigia-enfermeria/
```

El 25/12 lo calculó la IA y es festivo: el cierre real es el 28/12. Eso ya queda arreglado con la v0.19.0, enciendas esto o no.

Docencia, 04/11/2026: 15 avisos del mismo concurso de traslados pasan a ser uno.

```
🟢 Concurso de traslados estatal
🏛️ Dirección General de Recursos Humanos, Consejería de Educación de la Comunidad de Madrid
⏰ Cierre: 26/11/2026 (en 22 días)
🎯 Presentar solicitud de concurso de traslados (ref. E7825) en Administración Digital antes del 26/11/2026.
📊 Concurso traslados
Resolución 20/10/2026 (BOE/BOCM 4/11/2026): concurso de traslados estatal Cuerpos Secundaria, FP, EOI y Régimen Especial. Plazo 05-26/11/2026. Sin tasas. Plazas Madrid curso 2027-2028.
🔗 [Novedades de RRHH de la Comunidad] · [BOE] · [BOE] · [BOE] · [BOE] · y 10 más en el panel
```

Con todos los avisos relevantes de la base, por días:

| | Avisos | Bloques | Texto |
|---|---|---|---|
| Enfermería (71 días) | 148 | 126 | −38 % |
| Docencia (56 días) | 382 | 364 | −11 % |

**En contra:** si un día la página de la Comunidad y el BOCM dicen cosas distintas del mismo proceso, ves la del aviso con plazo abierto; las otras quedan como enlace. Y al agrupar los traslados, el resumen es el de una sola comunidad.

## 2 · Convocatorias que nombran varias especialidades

Hoy, si el texto menciona matronas o pediatría, se descarta entero aunque el título diga «Enfermería del Trabajo». Medido en 316 textos del BOE de octubre a diciembre: de 4 avisos a 6.

- **Defensa, BOE-A-2026-25212 (1/12)**: 1 plaza de Enfermería del Trabajo en el Hospital Gómez Ulla (Madrid), promoción interna. Perdida.
- BOE-A-2026-20998: lista de la AGE para Enfermería. Lo decidiría la IA.

**En docencia no**: del 26/11 al 21/12 pasaba de 32 a 64, y los 32 de más son plazas universitarias y convenios.

## 3 · Seguir un proceso cuando ya cerró el plazo

Hoy, en cuanto cierra la inscripción se deja de mirar la página: no te enteras de listas, exámenes ni resultados. Con 365 días, enfermería pasa de vigilar 4 páginas a 7 (entran la convocatoria 245 del Canal de Isabel II, una bolsa y unos traslados del SERMAS).

**En docencia no**: pasaría de 107 a 270 páginas, casi todas de ofertas ya cubiertas.

## 4 · Calendario del Canal de Isabel II

La fuente está escrita y con tests, pero **nunca se ha ejecutado**: falta en la lista de activas. Avisaría de cada cambio en el calendario de la convocatoria 245. Se abandona si en un mes solo trae cambios sin importancia.

De paso: el panel enseña como vigiladas cuatro fuentes que no leen nada por diseño (`metro_madrid`, `boam`, `ayuntamiento_madrid` y `administracion_gob`; lo suyo se busca en BOE, BOCM y datos.madrid.es). Convendría quitarlas del panel para no dar una seguridad falsa.

## 5 · EGOA Sanidad y Consumo

El perfil busca esta oposición a propósito (31 plazas del área de Enfermería, turno libre, 5 reservadas a discapacidad), pero la IA la descartó el 21/12 (BOE-A-2026-26700) porque su prompt no la nombra. Frase para el perfil objetivo del prompt de `_default_profile.py`:

> - Escala de Gestión de Organismos Autónomos, especialidad Sanidad y Consumo (EGOA): su turno libre tiene un área de Enfermería. ES relevante aunque no exija la especialidad de Enfermería del Trabajo.

## 6 · Prompt de docencia

- Traslados de otras comunidades: el 4/11 llegaron 13. Frase:

> - Los concursos de traslados convocados por OTRAS comunidades autónomas NO son relevantes, aunque el concurso sea de ámbito estatal. Solo el de la Comunidad de Madrid y el del Ministerio.

- Novedades de RRHH: casi cada semana avisa con «relevancia probable, sin confirmar». Propuesta: que la IA abra el PDF y diga que no si no aparecen las especialidades 590005 ni 592006.

**Los puntos 5 y 6, hechos y probados el 22/12** en el workflow `eval-enricher` (v0.21.0, D101-D104). En el de RRHH, los PDF los abre el código y no la IA, que recibe la página sin los enlaces.
