# Tareas — 003 Solo trabajo fijo y, en lo privado, solo empresa final

Spec: [`spec.md`](spec.md). Preguntas respondidas por Laureano el 18/12/2026 («vamos a por ello» en el encargo).

## H1 · Cada oferta privada se avisa una sola vez
- [x] Test que reproduce el fallo: el vigilante de cambios vigila una oferta de ePreselec (falló antes del arreglo)
- [x] El vigilante deja de mirar ePreselec; el test pasa y las páginas públicas se siguen vigilando
- [x] **Parar y validar**: suite en verde

## H2 · Nada de contratos temporales sueltos
- [x] ePreselec: filtro de títulos excluidos que pone el perfil (vacío por defecto); test con «(Temporal)» y «- Temporal»
- [x] Perfil: lista de tipos de proceso excluidos (vacía por defecto); lo excluido queda «no relevante» con el motivo
- [x] Tests: con un perfil sin lista no se descarta nada (docencia); con la de enfermería solo «temporal», y oposición, bolsa, interinidad, concurso y otro pasan; la lista se lee del perfil activo al usarla; lo excluido no da recordatorios
- [x] Criterio del enricher de enfermería: estabilización = oposición; interinidad = solo la pública; sustitución o contrato temporal en empresa = temporal
- [x] **Parar y validar**: suite en verde

## H3 · En lo privado, solo empresa final
- [x] ePreselec: filtro por empresa «solo títulos con…» (vacío por defecto); test con los títulos reales de SPMAS («Empresa cliente (A Coruña)», «empresa cliente Mungia», «Empresa cliente- Madrid y Guadalajara»)
- [x] Perfil de enfermería: fuera Fraternidad-Muprespa; SPMAS solo «empresa cliente»; Applus+ igual; título con «temporal» fuera; la regla escrita junto a la lista
- [x] Test del perfil con un listado de SPMAS hecho con sus títulos reales: solo pasa «Empresa cliente» de Madrid no temporal, y el extractor la reconoce
- [x] **Parar y validar**: suite en verde

## Cierre
- [x] Suite completa en verde sin tocar tests existentes (614 passed, 2 skipped); suites de enfermería (11) y docencia (80) en verde con este núcleo; versión 0.17.0
- [x] DECISIONES (D40-D47), RELEVO del núcleo (una línea aquí y la 002 aparcada), MANTENIMIENTO (número de la suite)
- [x] PR del núcleo con CI en verde → **«sigue» de Laureano** → fusionar y etiqueta v0.17.0
- [x] vigia-enfermeria a v0.17.0: PR con CI en verde (instala la etiqueta, smoke y dry-run) → **«sigue»** → fusionar (luego v0.17.1 y v0.17.2)
- [x] Primer daily real: ninguna línea `DetailWatcher snapshot` de ePreselec; `ePreselec: … (2 empresas)`; ningún aviso temporal (comprobado el 21/12 en los dailies del 19/12 y el 21/12; el 19/12 SPMAS dio un anti-robots de un día)
- [x] Una semana después (hacia el 28/12): comprobar E-001 a E-004 en la base de producción y cerrar la spec. **Cerrada el 28/12**, con el visto bueno de Laureano y dos cosas por mirar. Mirado en la base tras el [daily del 28/12](https://github.com/tragabytes/vigia-enfermeria/actions/runs/52252615575):
  - **E-001, cumplido**: el último aviso de ePreselec es del 18/12, de antes de publicarlo. Tampoco ha habido ofertas «Empresa cliente», así que ese filtro no se ha visto con un caso real
  - **E-002, bien hasta hoy**: ningún contrato temporal suelto desde entonces. Su plazo es de un mes
  - **E-003, nada perdido**: la oposición no tiene novedades desde el 15/12, y su ficha se lee sin errores. Su recordatorio de cierre llegó el 28/12, y una bolsa de la Comunidad, el 22/12
  - **E-004, sin ningún caso**: aún no se ha descartado nada por temporal

## Por mirar hacia el 18/1/2027 (no reabre la spec)
- [ ] E-002: un mes sin avisos de contratos temporales sueltos
- [ ] E-004: si se ha descartado algo por temporal, que el panel lo enseñe con su motivo. Si sigue sin haber casos, decirlo y dejarlo

## Aprendido
- **Simulación con la base de producción** (avisos del 1/11 al 18/12): de 62 quedarían 9, todos actos de la oposición pública (Comunidad de Madrid, Getafe, Donostia). Se van los 53 de SPMAS: 48 repeticiones del vigilante y 5 ofertas, temporales o de su propia red.
- El portal de ePreselec bloquea las lecturas desde fuera de GitHub (405, anti-robots): desde local no se puede mirar qué publica cada empresa. Los títulos reales salen de lo que el vigilante guardó en producción.
- «Enfermero/a general o especialista del trabajo» (sin «enfermería») no lo reconoce el extractor. Solo se ha visto en SPMAS fuera de Madrid; no se toca.
