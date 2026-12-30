# Informe de comprobaciones

Versión 0.1.0. 30 de diciembre de 2026.

Este informe separa lo comprobado de lo que falta. Las pruebas automáticas no reemplazan a una persona ciega usando el programa.

## Dependencias elegidas

* **OCR:** Tesseract con el modelo `spa`. El de Windows queda como alternativa.
* **Control de VirtualBox:** VBoxManage. COM solo para el ratón.
* **Ventana:** wxPython, con controles nativos.

## VirtualBox real

Recorrido en GitHub Actions, con VirtualBox 7.2.24 sobre Ubuntu 24.04 y la imagen de Debian 13.8.0.

| Medida | Mediana |
|---|---|
| Capturar la pantalla | 53 a 62 ms |
| Enviar una tecla | 62 a 66 ms |
| Leer la memoria de texto (`vgatext`) | 42 a 44 ms |
| Consultar el estado | 74 a 89 ms |
| De la flecha al anuncio de la opción nueva | 1,2 a 1,4 s, una sola medición por recorrido |

No se midió la interfaz COM, porque estas órdenes bastan: el mayor retraso está en el OCR.

GuíaBox leyó el menú de arranque, anunció el foco en «Install», inició el instalador en modo texto, siguió el foco en la lista de idiomas y en el botón, y avisó la pausa, la reanudación y el apagado.

### `vgatext` y `vga` en cada pantalla

| Pantalla | Resultado |
|---|---|
| Mensaje de arranque del BIOS | Texto exacto y posición del cursor |
| Menú de arranque de Debian | Es gráfico: se usa OCR |
| Instalador de Debian en modo texto | Usa video gráfico: se usa OCR |
| Windows 11 | Sin probar |

## OCR

Capturas reales del instalador de Debian en español, tomadas en una máquina emulada con QEMU.

| Ajuste de Tesseract | Error de caracteres |
|---|---|
| `spa`, ampliado al doble, bicúbico (elegido) | 0,3 % |
| `spa`, ampliado al doble, Lanczos | 1,5 % |
| `spa+eng`, ampliado al doble, bicúbico | 0,5 %, y tarda la mitad más |

La medición usó cinco pantallas y tardó entre 0,2 y 0,9 segundos en cada una.

**Foco probable:** acierta en las 15 capturas etiquetadas y en los 7 cambios tras una tecla de las pruebas. El algoritmo se ajustó con estas mismas capturas, así que en pantallas nuevas puede acertar menos.

**OCR de Windows:** la prueba lee un menú en inglés en un Windows real. No se comparó su acierto en español.

## Programa instalado y NVDA

En un Windows de GitHub Actions se construyó el instalador, se instaló en silencio, se autocomprobó, se recorrió con un NVDA portátil y teclas reales, y se desinstaló. VirtualBox se reemplazó por un programa que muestra capturas reales. Se revisó el registro de voz de NVDA, no el sonido.

## Requisitos del plan y su estado

| Criterio de aceptación | Estado |
|---|---|
| 1. Instalar Debian y Windows 11 sin ayuda visual | Sin probar por personas |
| 2. Lo logran una persona principiante y una con experiencia | Sin probar |
| 3. Ninguna acción de riesgo sale sin confirmación | Pasa en pruebas automáticas. No es una garantía: depende de reconocer el riesgo en el texto y queda un margen de décimas de segundo entre la última comprobación y el envío |
| 4. Manejo completo con teclado y NVDA | Pasa un recorrido automático con NVDA 2026.3.3: lista, lectura, modo control, diálogo de riesgo, ayuda, menú y cierre. Falta una persona |
| 5. Releer y salir del modo control en todo momento | Pasa en pruebas automáticas |
| 6. El complemento funciona con la aplicación abierta | Pasa con NVDA 2026.3.3: estado, leer, nivel e IA sin permiso, y el aviso con la aplicación cerrada. No se probó la versión mínima declarada, 2026.1 |
| 7. Funciona sin complemento y sin NVDA | Lógica probada. Falta oír la voz de Windows: el equipo de pruebas no tiene audio |

## Falta comprobar

* Todo lo anterior con una persona usuaria de NVDA, y con el visor de braille.
* Narrador.
* Windows 11 y Ubuntu como sistemas invitados. Sus perfiles se escribieron sin capturas reales; las pruebas de foco con marco usan una imitación dibujada.
* VirtualBox sobre Windows como anfitrión. El recorrido fue sobre Linux, con las mismas órdenes.
* El clic por COM en una máquina real.
* Una descripción con una clave real: tiempo, acierto y costo. Los fallos se probaron con respuestas simuladas.
* Discos físicos y carpetas compartidas en una máquina real.
* Una actualización desde una versión anterior del instalador.

## Licencias

* El OCR de Windows es parte del sistema y se usa por su interfaz pública. GuíaBox no lo distribuye.
* VBoxManage se ejecuta como programa aparte. No se incluye código de VirtualBox.
* El resto está en [programas de terceros](terceros.md).

Requiere revisión legal si el proyecto se comercializa.
