# Manual de GuíaBox

Versión 0.1.0. Diciembre de 2026.

GuíaBox lee en voz alta la pantalla de una máquina virtual de VirtualBox y te permite manejarla con el teclado. Está pensado para que una persona ciega instale un sistema operativo sin ayuda visual.

## Lo que debes saber antes de empezar

* GuíaBox reconoce el texto a partir de la imagen. Puede equivocarse o saltarse algo.
* Cuando deduce qué opción está activa, dice «probablemente». Es una ayuda, no una certeza.
* Esta versión lee solo la imagen de la pantalla. No usa el puerto serie virtual.
* GuíaBox nunca decide por ti. En las pantallas donde podrías borrar datos, pide tu confirmación.
* No reconoce todas las pantallas de riesgo: depende de leer bien el texto. Antes de borrar un disco, lee la pantalla completa.

## Requisitos

* Windows 10 versión 1809 o posterior, o Windows 11, de 64 bits.
* VirtualBox. GuíaBox se prueba con la serie 7.2.
* Recomendado: NVDA. Sin NVDA, GuíaBox habla con la voz de Windows.

## Instalar GuíaBox

1. Abre el archivo `GuiaBox-0.1.0-instalador.exe`.
2. Si Windows muestra un aviso de protección, es porque el instalador no está firmado. Continúa solo si lo bajaste del sitio oficial del proyecto: elige Más información y luego Ejecutar de todas formas.
3. Acepta la licencia y sigue con el botón Siguiente.

No necesitas permisos de administrador.

## Preparar una máquina en VirtualBox

GuíaBox no crea máquinas. Créala en VirtualBox y revisa estos puntos:

* La imagen de instalación, un archivo ISO, está puesta en la unidad óptica.
* Para hacer clic desde GuíaBox, el dispositivo apuntador es «Tableta USB».
* Para usar la voz propia de un instalador, la máquina tiene audio.
* La máquina no tiene conectados discos físicos ni carpetas de tu equipo, salvo que los necesites. GuíaBox te avisa si los hay.

## Encender una máquina y conectarte

1. Abre GuíaBox. El foco queda en la lista Máquinas virtuales.
2. Elige una máquina con las flechas.
3. Pulsa Intro, o el botón Encender y conectar. Si ya estaba encendida, el botón se llama Conectar.

GuíaBox anuncia que la máquina se inició y lee la primera pantalla. La máquina se enciende sin ventana propia, así nada le quita el teclado a GuíaBox. Si alguien que ve quiere mirar la pantalla, puede abrirla desde VirtualBox con el botón Mostrar.

## Los dos modos

**Modo lectura.** Es el modo inicial. Las flechas recorren el texto de la pantalla por líneas, palabras y letras. Nada de eso llega a la máquina.

**Modo control.** Lo que pulsas va a la máquina: Tab, flechas, Espacio, Intro y el texto que escribes.

F12 cambia de un modo al otro. Esa tecla nunca se envía a la máquina. Al salir del modo control, GuíaBox suelta todas las teclas en la máquina.

## Teclas

Estas teclas funcionan en los dos modos y nunca se envían a la máquina.

| Tecla | Qué hace |
|---|---|
| F12 | Cambia entre lectura y control |
| Control + Mayúsculas + L | Lee la pantalla completa |
| Control + Mayúsculas + U | Relee lo último que cambió |
| Control + Mayúsculas + O | Dice la opción probablemente activa |
| Control + Mayúsculas + E | Deletrea la palabra del cursor |
| Control + Mayúsculas + R | Repite el último anuncio |
| Control + Mayúsculas + D | Pide una descripción con IA |
| Control + Mayúsculas + P | Activa o desactiva el modo privado |
| Control + Mayúsculas + N | Cambia el nivel de detalle |
| Control + Mayúsculas + S | Dice el estado de la máquina |
| Control + Mayúsculas + C | Hace clic en la palabra del cursor |
| Control + Mayúsculas + H | Abre la lista de teclas |

En modo lectura, F1 también abre la lista de teclas.

### Enviar teclas especiales

Windows se queda con algunas teclas. Para enviarlas a la máquina, abre el menú Máquina, Teclas especiales. Ahí están Control+Alt+Suprimir, la tecla Windows, F12, Alt+Tab y otras.

## Nivel de detalle

* **Guiado.** Es el inicial. Anuncia la pantalla nueva, sus opciones y botones, explica el paso y da pistas de teclas.
* **Breve.** Anuncia el título, el contenido y la opción activa, sin explicaciones.

Cámbialo con Control + Mayúsculas + N o en Herramientas, Ajustes.

## Instalar Debian en modo texto

1. Conéctate a la máquina con la imagen de Debian.
2. Pulsa F12 para entrar en modo control. Hazlo pronto: si no pulsas nada, el menú de arranque inicia solo una instalación con voz.
3. Baja con la flecha hasta «Install» y pulsa Intro. «Graphical install» se maneja peor con teclado.
4. En cada pantalla, recorre la lista con las flechas y pulsa Intro. Tab pasa a los botones. Espacio marca las casillas.
5. En las pantallas de disco, GuíaBox te lee el contenido y pide confirmación antes de enviar Intro o Espacio.
6. En «¿Desea escribir los cambios en los discos?», la respuesta inicial es No. Pasa a Sí con Tab, comprueba que GuíaBox lo diga y pulsa Intro.

Si una pantalla pide una contraseña, activa antes el modo privado.

## Instalar Windows 11

El instalador de Windows es gráfico. GuíaBox usa el mismo método, pero esta versión no se ha probado con una instalación completa de Windows 11.

1. Al encender, algunas imágenes piden pulsar una tecla para arrancar desde el disco. Entra en modo control y pulsa Espacio.
2. Usa Tab para pasar entre controles, las flechas para elegir y Espacio para marcar.
3. Si un control no responde al teclado, vuelve a modo lectura, lleva el cursor a su texto y pulsa Control + Mayúsculas + C para hacer clic.
4. La máquina se reinicia sola varias veces. GuíaBox avisa cuando reconoce un reinicio.

El Narrador de Windows también funciona durante la instalación si la máquina tiene audio. Actívalo desde Máquina, Teclas especiales, Control+Windows+Intro.

## Confirmar una acción de riesgo

Si la pantalla habla de borrar, formatear o particionar, GuíaBox no envía de inmediato las teclas que confirman. Vuelve a leer la pantalla y abre un diálogo con su contenido, la opción probablemente activa y dos botones:

* **No enviar.** Es la respuesta inicial.
* **Enviar a la máquina.**

También pregunta cuando:

* no pudo leer la pantalla;
* la pantalla no deja de cambiar;
* la tecla anterior todavía no produjo ningún cambio visible.

Al abrirse, el diálogo ignora durante un instante lo que ya venías escribiendo. Espera a oírlo antes de responder. Si la pantalla cambia mientras decides, GuíaBox no envía la tecla y te avisa.

Queda un margen de décimas de segundo entre la última comprobación y el envío. En una pantalla que cambia sola, espera a que se detenga.

## Modo privado

Actívalo con Control + Mayúsculas + P antes de escribir una contraseña. Mientras está activo:

* GuíaBox no anuncia lo que escribes. De un campo ya escrito dice solo «Campo de texto». Sí anuncia los botones, las opciones y las pantallas nuevas.
* No se envía ninguna captura a la IA.

Las órdenes de lectura siguen funcionando, porque las pides tú. Si la contraseña está a la vista, leer la pantalla completa la dirá.

## Describir la pantalla con IA

Sirve para las pantallas sin texto reconocible. Es opcional y usa tu propia cuenta de Anthropic, que es un servicio pagado.

1. En el menú Inteligencia artificial, elige Configurar la clave. Un asistente explica cada paso.
2. Pulsa Control + Mayúsculas + D. La primera vez, GuíaBox te dice qué se envía y pide tu permiso.
3. Sigue leyendo mientras llega la respuesta. Empieza con «Descripción de IA, puede contener errores».

GuíaBox no usa esa descripción para confirmar acciones de riesgo.

Para borrar la clave, elige Borrar la clave en el mismo menú. Para retirar el permiso, desmarca la casilla en Herramientas, Ajustes.

## Pausar, apagar y desconectar

En el menú Máquina:

* **Desconectar** deja la máquina encendida y vuelve a la lista.
* **Reanudar si está en pausa** la pone en marcha otra vez.
* **Pulsar el botón de encendido** pide un apagado normal. Muchos instaladores no lo atienden.
* **Cortar la energía** equivale a desenchufar el equipo. Pide confirmación.

Si cierras GuíaBox, la máquina sigue encendida.

## Ajustes

En Herramientas, Ajustes: nivel de detalle, idioma, voz, velocidad de la voz de Windows, reconocimiento de texto, segundos sin cambios antes de avisar, registro de errores y permiso para la IA.

## Usarlo desde otras ventanas con NVDA

El complemento de NVDA «GuíaBox» lee la pantalla, repite el último anuncio y más, desde cualquier ventana. Sus órdenes vienen sin gesto: asígnalos en NVDA, Preferencias, Gestos de entrada, categoría GuíaBox.

## Tus datos

* Las capturas se leen en tu equipo y no se guardan.
* Lo que escribes no se guarda.
* Los ajustes están en la carpeta `%APPDATA%\GuiaBox`.
* La clave de Anthropic está en el Administrador de credenciales de Windows.
* El registro de errores viene apagado. Si lo activas, guarda fallos técnicos en `%APPDATA%\GuiaBox\errores.log`, sin textos de pantalla, teclas ni claves.

El detalle está en el documento de privacidad del proyecto.

## Problemas frecuentes

**«No encontré VirtualBox».** Instala VirtualBox y pulsa Actualizar.

**No dice qué opción está activa.** Algunas pantallas no resaltan nada, por ejemplo los campos de texto. Lee la pantalla completa.

**«No reconozco texto en la pantalla».** Espera unos segundos: puede estar arrancando. Si sigue igual, pide una descripción con IA.

**«La pantalla lleva 2 minutos sin cambios».** No siempre es un fallo: copiar archivos puede tardar. Lee la pantalla para saber en qué está.

**Lee letras equivocadas.** Prueba el otro motor en Ajustes, Reconocimiento de texto. El de Windows necesita el idioma español instalado.

**El clic no funciona.** Apaga la máquina y cambia su dispositivo apuntador a «Tableta USB» en la configuración de VirtualBox.

## Ayuda

Informa los problemas en <https://github.com/agustinm411/guiabox/issues>. No incluyas claves ni contraseñas.
