# Privacidad en GuíaBox

Versión 0.1.0. Diciembre de 2026.

GuíaBox no tiene servidores, cuentas, publicidad ni estadísticas de uso. Todo funciona en tu equipo, salvo una función opcional: la descripción con IA.

## Inventario

| Dato | Para qué | Dónde queda | Cuánto tiempo | Sale del equipo |
|---|---|---|---|---|
| Imagen de la pantalla de la máquina | Reconocer el texto | Memoria y un archivo temporal que se borra al leerlo | Hasta la captura siguiente | Solo si pides una descripción con IA |
| Texto reconocido | Leerlo en voz alta | Memoria | Hasta cerrar la conexión | No |
| Teclas que envías | Manejar la máquina | Memoria | Un instante | No |
| Ajustes | Recordar tus preferencias, incluido el permiso para la IA | `%APPDATA%\GuiaBox\ajustes.json` | Hasta que los borres | No |
| Clave de Anthropic | Usar tu cuenta | Administrador de credenciales de Windows | Hasta que la borres | Solo hacia Anthropic, para identificarte |
| Registro de errores | Diagnosticar fallos, si lo activas | `%APPDATA%\GuiaBox\errores.log` | Hasta 1 MB; luego se reemplaza | No |

GuíaBox entrega las teclas a VirtualBox como parámetros de su programa `VBoxManage`. Durante ese instante, otro programa de tu misma cuenta, o un registro de procesos que tu organización tenga activado, podría verlas. Eso incluye las contraseñas que escribas en modo control.

El registro de errores no contiene textos de pantalla, teclas ni claves. Un fallo inesperado puede incluir rutas de archivos de tu equipo. Revísalo antes de compartirlo.

## Descripción con IA

* **Qué se envía:** una imagen de la pantalla de la máquina virtual y una instrucción fija que pide describirla.
* **Cuándo:** cada vez que tú lo pides. Nunca de forma automática y nunca en modo privado.
* **A quién:** a Anthropic, en Estados Unidos, con tu cuenta y tu clave.
* **Permiso:** GuíaBox lo pide antes del primer envío. Puedes retirarlo en Herramientas, Ajustes.
* **Qué hace Anthropic con la imagen:** según su [centro de privacidad](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data), consultado el 30 de diciembre de 2026, borra lo enviado por esta vía dentro de 30 días, salvo excepciones. Lo marcado como infracción de sus normas puede quedar hasta 2 años. Su [documentación](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) dice que no entrena modelos con esos datos sin tu permiso. Lee las condiciones vigentes en <https://www.anthropic.com/legal/commercial-terms> y en su centro de privacidad, <https://privacy.claude.com/>.

La imagen puede mostrar datos personales o contraseñas visibles. Activa el modo privado o no pidas la descripción en esas pantallas.

## Borrar todo

1. En el menú Inteligencia artificial, elige Borrar la clave.
2. Desinstala GuíaBox desde la Configuración de Windows.
3. Borra la carpeta `%APPDATA%\GuiaBox`.

## Puntos que requieren revisión legal

* El texto del permiso y de este documento.
* La transferencia de imágenes a Estados Unidos según la ley chilena. La reforma de la Ley 21.719 empieza a regir el 15 de octubre de 2027.
