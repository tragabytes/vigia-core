# Especificación: lo que no encaja, en una línea

**Carpeta**: `specs/010-lo-que-no-encaja/` · **Fecha**: 2026-12-29 · **Estado**: aprobada por Laureano el 29/12 («construye las dos mejoras hasta el final») y publicada en la v0.28.0. Encendida en docencia ese mismo día.

> **Cambio del 29/12**: la lista iba a ir en un secreto de GitHub. Laureano prefirió ponerla en el repo, a la vista: está en `VIGIA_NO_ENCAJA`, en el `daily.yml` de docencia (D166). Lo que sigue sobre el secreto vale si algún día vuelve a ser privada; el código no cambia.

**De dónde sale**: apartado 2 de la [spec 007](../007-proximas-mejoras/resultados.md). Las preguntas ya están contestadas. **Las respuestas no están aquí ni deben estarlo: el repo es público.**

## El problema
Docencia recibe ofertas de español de todo el mundo, y muchas exigen algo que quien las lee no tiene. Hoy ocupan lo mismo que las que sí puede pedir.

## Qué haría
Lo que encaja sale primero y entero. Lo que no, al final del mensaje, en una línea con el motivo y el enlace:

> **No encajan del todo**
> · Assistant Professor of Spanish (Union College) — piden doctorado · enlace

1. **Dado** un requisito obligatorio que está en su lista, **entonces** la oferta sale en una línea, con el motivo.
2. **Dado** un requisito «valorado», «preferible» o «deseable», **entonces** sale entera.
3. **Dado** «o equivalente», **entonces** sale entera: no se sabe, y manda la duda.
4. **Dado** una oferta que no dice sus requisitos, **entonces** sale entera.
5. **Dado** una convocatoria pública, **entonces** no se toca nunca.
6. **Dado** que falta la lista o está mal escrita, **entonces** todo sale como hoy.
7. **Nada se descarta.** El panel no cambia y no dice qué encaja.

## Qué se reconoce
Una lista cerrada, igual para cualquiera: habilitación británica, certificado de un estado de EE. UU., habilitación alemana, doctorado, permiso de trabajo sin patrocinio, nacionalidad, y dar clase de otro idioma o tener un nivel concreto. Cuáles cuentan es lo privado.

## Cómo
- **Sin IA ni gasto nuevo**: reglas en código sobre los requisitos que la IA ya saca hoy (`requisitos_clave`).
- **La lista privada va en un secreto de GitHub** de docencia, `VIGIA_NO_ENCAJA`, que crea Laureano.
- El código está en `vigia/no_encaja.py`. Códigos, separados por comas:

| Código | Qué quiere decir |
|---|---|
| `doctorado` | exigen doctorado |
| `qts` | exigen la habilitación británica |
| `sin-visado` | Reino Unido o EE. UU., y no ayudan con el permiso |
| `certificado-eeuu` | exigen el certificado de Nueva Jersey o Nueva York |
| `habilitacion-alemana` | exigen el Staatsexamen |
| `nacionalidad` | exigen ser de Reino Unido o EE. UU. |
| `idioma:frances` | también hay que dar o dominar ese idioma. Vale con `aleman`, `italiano`, `portugues` y `catalan` |
| `ingles:c1`, `ingles:c2` | exigen ese nivel |

Un código mal escrito apaga la función entera, y el log lo dice sin copiar cuál.

## Por dónde se podría escapar lo privado
| Sitio público | Qué se hace |
|---|---|
| Perfil, specs, tests | Los tests usan una lista inventada |
| Registro de cada ejecución | No escribe ni el motivo ni cuántas no encajan |
| Base de datos | No guarda si encaja. **Ojo**: los mensajes que Telegram no acepta se guardan enteros en la base (`pending_messages`). En ese caso se guarda la versión sin separar |
| Panel | Sin cambios |

## Cómo se comprueba antes de publicar
**Hecho el 29/12**, fuera del repo, con las 282 ofertas útiles recibidas desde el 16/10. El primer ensayo separaba mal tres; corregidas, ninguna. La regla: revisadas una a una, ninguna que se pueda pedir debe acabar en una línea. Ese es el fallo grave; el contrario solo deja el mensaje como hoy.
