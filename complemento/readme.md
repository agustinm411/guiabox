# GuíaBox para NVDA

* Requiere: la aplicación GuíaBox abierta en el mismo equipo y NVDA 2026.1 o posterior.
* Licencia: GPL versión 2.

Este complemento maneja GuíaBox desde cualquier ventana. GuíaBox lee en voz alta la pantalla de una máquina virtual de VirtualBox, por ejemplo mientras instala un sistema operativo.

El complemento no reconoce texto ni controla la máquina por su cuenta: todo eso lo hace la aplicación.

## Órdenes

Ninguna orden trae un gesto asignado, para no chocar con los suyos. Para asignarlos:

1. Abra el menú de NVDA, Preferencias, Gestos de entrada.
2. Busque la categoría GuíaBox.
3. Elija una orden, pulse Añadir y luego el gesto que prefiera.

| Orden | Qué hace |
|---|---|
| Lee la pantalla de la máquina virtual | Lee todo el texto reconocido |
| Repite el último anuncio de GuíaBox | Vuelve a decir lo último que anunció la aplicación |
| Cambia el nivel de detalle | Alterna entre guiado y breve |
| Pide una descripción con IA | Envía la captura actual a Anthropic. Exige haber dado el permiso y la clave en la aplicación, y no funciona con el modo privado activo |
| Dice el estado de la máquina virtual | Nombre, si está encendida, modo de trabajo y modo privado |

## Opciones

En el menú de NVDA, Preferencias, Opciones, categoría GuíaBox:

* **Mostrar la pantalla de la máquina en una ventana para recorrerla.** Al leer la pantalla, el texto se abre en una ventana que puede recorrer con las flechas. Escape la cierra. Viene desactivada.

## Privacidad

El complemento no usa internet. Habla con la aplicación por un canal interno de Windows al que solo accede su propia cuenta de usuario. No guarda nada de lo que lee.

## Mensajes frecuentes

* **GuíaBox no está abierto:** abra la aplicación y repita la orden.
* **No hay una máquina conectada:** en la aplicación, elija una máquina y conéctese.
* **GuíaBox todavía no responde:** la aplicación está ocupada. NVDA sigue funcionando con normalidad.

## Limitaciones

* No funciona en la pantalla de bloqueo ni en los avisos de seguridad de Windows.
* Solo se comunica con un GuíaBox abierto en su misma sesión de Windows.

## Cambios

### 0.1.0

Primera versión.
