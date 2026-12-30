"""Autocomprobación del programa instalado: `GuiaBox.exe --comprobar informe.txt`."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path


def _ocr() -> str:
    from PIL import Image, ImageDraw, ImageFont

    from .ocr import crear_motor, leer_imagen

    motor = crear_motor("tesseract")
    imagen = Image.new("RGB", (800, 300), "white")
    ImageDraw.Draw(imagen).text((40, 100), "Instalar Windows en este equipo", font=ImageFont.load_default(28), fill="black")
    texto = leer_imagen(imagen, motor).texto
    assert "Instalar Windows" in texto, texto
    return texto


def _nvda() -> str:
    from .salida import NVDA

    nvda = NVDA()
    assert sys.platform != "win32" or nvda._dll is not None, "falta nvdaControllerClient.dll"
    return "NVDA en marcha" if nvda.activo() else "NVDA no está en marcha"


def _ia() -> str:
    import anthropic

    anthropic.Anthropic(api_key="comprobacion").close()
    return anthropic.__version__


def _windows() -> str:
    if sys.platform != "win32":
        return "no corresponde"
    import pythoncom  # noqa: F401
    import win32com.client  # noqa: F401
    import win32pipe  # noqa: F401

    from .ocr import ErrorOCR, WindowsOCR
    from .secretos import leer_clave

    leer_clave()
    try:
        return f"OCR de Windows: {WindowsOCR().idioma}"
    except ErrorOCR as error:
        assert error.__cause__ is None, repr(error.__cause__)
        return str(error)


def _manual() -> str:
    from .ocr import _carpeta_programa

    faltan = [n for n in ("manual.html", "manual_en.html") if not (_carpeta_programa() / "manual" / n).is_file()]
    assert not faltan, faltan
    return "presente"


def comprobar(informe: str) -> int:
    lineas, fallos = [], 0
    for nombre, prueba in (("ocr", _ocr), ("nvda", _nvda), ("ia", _ia), ("windows", _windows), ("manual", _manual)):
        try:
            lineas.append(f"{nombre}: bien, {prueba()}")
        except Exception:
            fallos += 1
            lineas.append(f"{nombre}: FALLA\n{traceback.format_exc()}")
    Path(informe).write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return 1 if fallos else 0
