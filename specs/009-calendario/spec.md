# Especificación: calendario de lo que no se puede vigilar

**Carpeta**: `specs/009-calendario/` · **Fecha**: 2026-12-29 · **Estado**: aprobada por Laureano el 29/12 y publicada en la v0.28.0. El primer aviso sale el 1/9/2027.

**De dónde sale**: apartado 7 de la [spec 007](../007-proximas-mejoras/resultados.md) y tarea H4 de la spec 001 de docencia. Laureano pidió esta spec el 29/12.

## El problema
Hay convocatorias que salen cada año y que ninguna fuente trae. El caso comprobado son los lectores de español de Fulbright: hasta 10 plazas, abiertas del 10/9 al 14/10/2026, y el bot no avisó.

## Qué haría
Una lista corta en el perfil de docencia. Cuando llega el día, un aviso:

> 📅 **Suele abrir ahora: lectores de español en EE. UU. (Fulbright)**
> El año pasado abrió el 10 de septiembre y cerró el 14 de octubre. No sé si ya está abierta: compruébalo.
> 🔗 enlace

1. **Dado** el día apuntado, **cuando** corre el daily, **entonces** llega un aviso, uno solo ese año.
2. **Dado** que ese día no hay daily o falla, **entonces** llega en el siguiente.
3. **Dado** un día sin ninguna otra novedad, **entonces** el aviso llega igual.
4. **Dado** que Telegram no contesta, **entonces** no se da por avisado hasta que sale o queda guardado para reenviarse.
5. **Dado** el bot de enfermería, sin lista, **entonces** todo sigue igual que hoy.
6. El aviso **nunca dice que está abierta**: dice cuándo abrió la última vez.

## La lista

| Qué | Cuándo avisar | Estado |
|---|---|---|
| Fulbright, lectores de español | 1 de septiembre | Fechas de 2026 comprobadas |
| PADI, Talento ECM | — | **Fuera**: no abren en una fecha. Una es una aplicación en la que entrar y la otra, un currículum que mantener |

**Requisitos.** La web oficial pide nacionalidad española y residencia en España, un grado y un examen de inglés (IELTS 6.5, TOEFL 86 o Duolingo 110). Las [bases de 2026](https://fulbright.es/files/ConvocatoriaAttachments/attachments_6a993d6c-ef84-4fad-93f9-47342e697a2b.pdf) añaden dos límites: el título, de entre junio de 2020 y octubre de 2026, y el examen, posterior al 1/9/2024. **La pregunta de si merece la pena está contestada (29/12): sigue adelante.**

## Cómo
- Campo nuevo en `Profile`, vacío por defecto: qué, día y mes, enlace y fechas de la última vez.
- Lo ya avisado se apunta en la base, por entrada y año. La primera vez que corra no debe soltar lo de meses pasados: solo cuentan los últimos 30 días.
- Sale en el mismo mensaje que los recordatorios. No pasa por la IA: no cuesta dinero.
- **Riesgo**: las fechas envejecen. Cada aviso es el momento de corregir las suyas.
- **Plazo**: tiene que estar antes del 1/9/2027. No hay prisa.

## Fuentes
[Fulbright, convocatoria oficial](https://fulbright.es/programas-y-becas/convocatorias/lectorados-de-espanol/2027/2000/) · [resumen con las fechas](https://www.becas.com/fulbright/becas-fulbright-lectorados-espanol)
