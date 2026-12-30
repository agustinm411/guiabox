# GuíaBox

GuíaBox lee en voz alta la pantalla de una máquina virtual de VirtualBox, para que una persona ciega pueda instalar un sistema operativo sin ayuda visual. Es una aplicación para Windows, con un complemento opcional para NVDA.

[English version](README_en.md)

**Estado: versión 0.1.0, en desarrollo.** Todavía no la han validado personas ciegas en una instalación completa. Consulta qué está probado y qué no en el [informe de comprobaciones](docs/informe-comprobaciones.md).

## Qué hace

* Captura la pantalla de la máquina, reconoce el texto y anuncia lo que cambia, por voz y braille.
* Dice qué opción está «probablemente» activa.
* Envía tus teclas a la máquina, y pide confirmación antes de las que podrían borrar datos.
* Funciona con NVDA o, si no está, con la voz de Windows.
* Describe la pantalla con IA solo si lo pides, con tu propia clave de Anthropic.

## Requisitos

* Windows 10 versión 1809 o posterior, de 64 bits.
* VirtualBox 7.2.
* Opcional: NVDA 2026.1 o posterior para el complemento.

## Uso

El [manual](docs/manual.md) explica la instalación, los modos, las teclas y los problemas frecuentes. Lo que ocurre con tus datos está en [privacidad](docs/privacidad.md).

## Desarrollo

Necesitas Python 3.13 y, en Windows, 7-Zip.

```bash
pip install . pytest pefile ruff
```

```bash
python empaquetar/preparar.py
```

```bash
python -m guiabox
```

`preparar.py` descarga Tesseract y el cliente de NVDA, y comprueba sus sumas.

### Pruebas

```bash
python -m pytest
```

Usan un VirtualBox simulado con capturas reales del instalador de Debian. GitHub Actions las repite en Linux y Windows, y además:

* maneja un VirtualBox 7.2 de verdad (`pruebas/virtualbox_real.py`);
* construye el instalador y lo recorre con un NVDA de verdad (`pruebas/nvda_real.py`).

### Paquetes

El flujo «Paquete» de GitHub Actions deja el instalador y el complemento como archivos descargables. En `complemento/`, la orden `scons` compila solo el complemento.

## Estructura

| Carpeta | Contenido |
|---|---|
| `guiabox/` | La aplicación |
| `complemento/` | El complemento de NVDA |
| `pruebas/` | Pruebas y capturas de referencia |
| `empaquetar/` | Instalador y programas de terceros |
| `docs/` | Manuales, decisiones, privacidad e informes |

## Licencia

GPL, versión 2 o posterior. Consulta [LICENSE](LICENSE) y los [programas de terceros](docs/terceros.md).

GuíaBox no está afiliado a Oracle, NV Access ni Anthropic. VirtualBox es una marca de Oracle.
