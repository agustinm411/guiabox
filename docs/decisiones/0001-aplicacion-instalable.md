# 0001. Aplicación instalable para Windows

Fecha: 2026-12-30
Estado: implementada

## Contexto

Hay que capturar una máquina virtual, enviarle teclas y hablar con NVDA, todo en el mismo equipo.

## Alternativas

- **Script de consola:** simple, pero incómodo para recorrer una pantalla y para principiantes.
- **Página web o PWA:** no puede ejecutar VirtualBox, hablar con NVDA ni guardar claves en Windows.
- **Solo un complemento de NVDA:** excluye a quien no usa NVDA y obliga a meter OCR e internet dentro del lector.
- **Aplicación con complemento opcional:** más piezas, pero cada una hace lo suyo.

## Decisión

Aplicación en Python con wxPython, que usa controles nativos, más un complemento que solo envía órdenes.

## Consecuencias

Hay que mantener un instalador y su firma. El recorrido automático comprueba los controles con NVDA; falta la revisión de una persona y la de Narrador.
