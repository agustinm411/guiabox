# Programas de terceros

GuíaBox se distribuye con la licencia GPL, versión 2 o posterior. El conjunto instalado incluye piezas con licencia Apache 2.0, compatible con la versión 3 de la GPL. Por eso el paquete completo se distribuye bajo la GPL versión 3, opción que permite «o posterior».

| Componente | Uso | Licencia |
|---|---|---|
| Python | Lenguaje | PSF |
| wxPython y wxWidgets | Ventana | wxWindows Library Licence |
| NumPy | Análisis de imagen | BSD de 3 cláusulas |
| Pillow | Imágenes | MIT-CMU |
| anthropic y sus dependencias | Descripción con IA | MIT, BSD y Apache 2.0 |
| pywin32 | Funciones de Windows | PSF |
| PyWinRT | OCR de Windows | MIT |
| Tesseract | Reconocimiento de texto, como programa aparte | Apache 2.0 |
| Modelo `spa` de tessdata_fast | Español para Tesseract | Apache 2.0 |
| Bibliotecas que acompañan a Tesseract | Leptonica, libpng, libtiff, ICU, OpenSSL, GCC y otras | BSD, libpng, libtiff, Unicode, Apache 2.0, GPL con excepción y LGPL |
| Cliente de NVDA, `nvdaControllerClient.dll` | Voz y braille con NVDA | LGPL 2.1 |
| Plantilla de complementos de NV Access | Compilar el complemento | GPL 2 |
| DejaVu Sans | Solo en las pruebas | Licencia Bitstream Vera |

VirtualBox no se incluye ni se copia. GuíaBox ejecuta su programa `VBoxManage` y, para el ratón, usa su interfaz de programación.

Las capturas de `pruebas/capturas` muestran el instalador de Debian, que es software libre.

Tesseract y sus bibliotecas vienen del instalador oficial 5.5.0: <https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.0>. El código del cliente de NVDA está en <https://github.com/nvaccess/nvda>.
