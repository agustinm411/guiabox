# 0002. Control con VBoxManage, sin ventana

Fecha: 2026-12-30
Estado: probada con VirtualBox 7.2.24

## Contexto

La captura y las teclas deben ser rápidas, y la persona no debe perder el teclado.

## Alternativas

- **Interfaz de programación (COM):** algo más rápida, pero cambia entre versiones y exige registro en Windows.
- **VBoxManage:** órdenes documentadas. Cada una tardó entre 44 y 89 ms.

## Decisión

VBoxManage para todo, salvo el ratón, que solo existe en COM. Las máquinas se encienden sin ventana (`headless`), para que VirtualBox no capture el foco.

## Consecuencias

Para mirar la pantalla hay que usar el botón Mostrar de VirtualBox. La vía COM del ratón no se ha probado con una máquina real.
