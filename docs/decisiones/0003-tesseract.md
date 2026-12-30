# 0003. Tesseract como motor inicial

Fecha: 2026-12-30
Estado: probada

## Contexto

El OCR de Windows depende de los idiomas instalados. Tesseract va incluido y lee español siempre.

## Decisión

Tesseract con el modelo `spa` de tessdata_fast; el de Windows queda como alternativa en Ajustes y como respaldo.

La opción resaltada de un menú era justo lo que el OCR perdía. Por eso GuíaBox detecta las franjas de color y las redibuja con el contraste de su entorno antes de leer.

## Consecuencias

El instalador crece. El español también lee bien los menús en inglés, así que no se incluye otro idioma.
