# 0004. Ante la duda, preguntar

Fecha: 2026-12-30
Estado: probada con simulación y con NVDA

## Contexto

Una tecla puede borrar un disco y el reconocimiento de texto puede fallar.

## Decisión

- Intro, Espacio, F8, F10, los atajos con Alt o Control y los clics se consideran teclas que confirman.
- Antes de enviarlas se vuelve a leer la pantalla. Se pregunta si hay palabras de riesgo o si no se pudo leer nada.
- La respuesta inicial es «No enviar», y los botones no tienen letra de acceso.
- Si la pantalla cambió mientras se decidía, no se envía.

## Consecuencias

Hay preguntas de más, por ejemplo en el menú principal de Debian, que nombra el particionado. Se prefiere eso a callar un riesgo.
