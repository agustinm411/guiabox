"""Motores de OCR: Tesseract como programa aparte y el OCR incluido en Windows."""

from __future__ import annotations

import csv
import io
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Protocol

from PIL import Image

from . import imagen as img
from .modelo import Caja, Linea, Palabra, Pantalla, agrupar_en_lineas


class ErrorOCR(Exception):
    pass


class Motor(Protocol):
    nombre: str

    def reconocer(self, imagen: Image.Image) -> list[Palabra]: ...


def _carpeta_programa() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def buscar_tesseract() -> str | None:
    incluido = _carpeta_programa() / "tesseract" / "tesseract.exe"
    if incluido.is_file():
        return str(incluido)
    if sys.platform == "win32":
        ruta = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR" / "tesseract.exe"
        if ruta.is_file():
            return str(ruta)
    return shutil.which("tesseract")


class Tesseract:
    nombre = "tesseract"

    def __init__(self, idiomas: str | None = None, ruta: str | None = None) -> None:
        self.ruta = ruta or buscar_tesseract()
        if not self.ruta:
            raise ErrorOCR("No se encontró Tesseract")
        self.idiomas = idiomas or self._idiomas_disponibles()

    def _entorno(self) -> dict[str, str]:
        entorno = dict(os.environ, OMP_THREAD_LIMIT="2")
        datos = Path(self.ruta).parent / "tessdata"
        if datos.is_dir():
            entorno["TESSDATA_PREFIX"] = str(datos)
        return entorno

    def _correr(self, *partes: str, entrada: bytes = b"") -> bytes:
        ventana = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        try:
            r = subprocess.run(
                [self.ruta, *partes], input=entrada, capture_output=True, timeout=30, env=self._entorno(), **ventana
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ErrorOCR(str(error)) from error
        if r.returncode != 0:
            raise ErrorOCR(r.stderr.decode("utf-8", "replace").strip())
        return r.stdout

    def _idiomas_disponibles(self) -> str:
        lista = self._correr("--list-langs").decode("utf-8", "replace").split()
        elegidos = [i for i in ("spa", "eng") if i in lista]
        if not elegidos:
            raise ErrorOCR("Tesseract no tiene los idiomas español ni inglés")
        return elegidos[0]

    def reconocer(self, imagen: Image.Image) -> list[Palabra]:
        archivo = io.BytesIO()
        imagen.save(archivo, "BMP")
        salida = self._correr("-", "-", "-l", self.idiomas, "--psm", "6", "tsv", entrada=archivo.getvalue())
        palabras = []
        for f in csv.DictReader(io.StringIO(salida.decode("utf-8", "replace")), delimiter="\t", quoting=csv.QUOTE_NONE):
            texto = (f.get("text") or "").strip()
            if f.get("level") != "5" or not texto:
                continue
            caja = Caja(int(f["left"]), int(f["top"]), int(f["width"]), int(f["height"]))
            palabras.append(Palabra(texto, caja, float(f["conf"])))
        return palabras


class WindowsOCR:
    nombre = "windows"

    def __init__(self) -> None:
        try:
            from winrt.windows.globalization import Language
            from winrt.windows.media.ocr import OcrEngine
        except ImportError as error:
            raise ErrorOCR("El OCR de Windows no está disponible") from error
        self.motor = OcrEngine.try_create_from_user_profile_languages()
        for codigo in ("es-CL", "es-MX", "es-ES", "es"):
            idioma = Language(codigo)
            if OcrEngine.is_language_supported(idioma):
                self.motor = OcrEngine.try_create_from_language(idioma)
                break
        if self.motor is None:
            raise ErrorOCR("Windows no tiene ningún idioma de OCR instalado")
        self.idioma = self.motor.recognizer_language.language_tag
        self._maximo = OcrEngine.max_image_dimension

    @property
    def en_espanol(self) -> bool:
        return self.idioma.lower().startswith("es")

    def reconocer(self, imagen: Image.Image) -> list[Palabra]:
        import asyncio

        from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
        from winrt.windows.storage.streams import DataWriter

        if max(imagen.size) > self._maximo:
            raise ErrorOCR("La imagen es demasiado grande para el OCR de Windows")
        escritor = DataWriter()
        escritor.write_bytes(imagen.convert("RGBA").tobytes())
        mapa = SoftwareBitmap.create_copy_from_buffer(
            escritor.detach_buffer(), BitmapPixelFormat.RGBA8, imagen.width, imagen.height
        )

        async def leer():
            return await self.motor.recognize_async(mapa)

        palabras = []
        for linea in asyncio.run(leer()).lines:
            for p in linea.words:
                r = p.bounding_rect
                palabras.append(Palabra(p.text, Caja(int(r.x), int(r.y), int(r.width) + 1, int(r.height) + 1)))
        return palabras


def crear_motor(preferencia: str = "auto") -> Motor:
    """«auto» usa Tesseract y, si falta, el OCR de Windows."""
    orden = {"windows": (WindowsOCR, Tesseract)}.get(preferencia, (Tesseract, WindowsOCR))
    errores = []
    for clase in orden:
        try:
            return clase()
        except (ErrorOCR, OSError) as error:
            errores.append(str(error))
    raise ErrorOCR("; ".join(errores))


# --- limpieza de lo reconocido -------------------------------------------------

_SOLO_ADORNO = re.compile(r"^[\W_]+$")
_ADORNO_VALIDO = {"[*]", "[ ]", "[]", "(*)", "( )", "()", "-", ">", "%", "&", "+", "#", "$", "?", "/", "="}


def _es_basura(p: Palabra, alto_tipico: float) -> bool:
    if _SOLO_ADORNO.match(p.texto):
        return p.texto not in _ADORNO_VALIDO or p.confianza < 40
    if sum(c.isalpha() for c in p.texto) >= 4 and p.caja.alto <= 3 * (alto_tipico or p.caja.alto):
        return False  # Una palabra dudosa informa más que un silencio.
    if p.confianza < 25:
        return True
    corta = len(p.texto) <= 2
    if corta and p.confianza < 45 and not p.texto.isdigit():
        return True
    return bool(alto_tipico) and p.caja.alto > 6 * alto_tipico


def _arreglar(texto: str) -> str:
    # Los bordes de los recuadros se pegan a las palabras como barras o guiones bajos.
    texto = texto.strip("|_¦")
    texto = re.sub(r"_{2,}", "", texto)
    # «<Sí>» es la confirmación más delicada y, por ser tan corta, la que peor se lee.
    return re.sub(r"^<[s53$][ií1l!]>$", "<Sí>", texto, flags=re.I)


def limpiar(palabras: list[Palabra]) -> list[Palabra]:
    altos = sorted(p.caja.alto for p in palabras if p.confianza > 60)
    tipico = altos[len(altos) // 2] if altos else 0
    limpias = []
    for p in palabras:
        if _es_basura(p, tipico):
            continue
        if texto := _arreglar(p.texto):
            limpias.append(Palabra(texto, p.caja, p.confianza))
    return limpias


def _pegar_partidas(lineas: tuple[Linea, ...]) -> tuple[Linea, ...]:
    """Une trozos de una misma palabra: entre palabras de verdad el hueco es mayor."""
    huecos = sorted(b.caja.x - a.caja.x1 for linea in lineas for a, b in zip(linea.palabras, linea.palabras[1:]))
    normal = huecos[len(huecos) // 2] if huecos else 0
    salida = []
    for linea in lineas:
        palabras = [linea.palabras[0]]
        for p in linea.palabras[1:]:
            previa = palabras[-1]
            if p.caja.x - previa.caja.x1 <= 0.45 * normal and previa.texto[-1].isalpha() and p.texto[0].islower():
                palabras[-1] = Palabra(previa.texto + p.texto, previa.caja.unida(p.caja), min(previa.confianza, p.confianza))
            else:
                palabras.append(p)
        salida.append(Linea(tuple(palabras)))
    return tuple(salida)


def leer_imagen(imagen: Image.Image, motor: Motor) -> Pantalla:
    """Captura → texto con posiciones, en coordenadas de la captura original."""
    franjas = img.buscar_franjas(img.a_matriz(imagen))
    preparada, k = img.preparar_para_ocr(imagen, franjas)
    palabras = [
        Palabra(p.texto, Caja(p.caja.x // k, p.caja.y // k, -(-p.caja.ancho // k), -(-p.caja.alto // k)), p.confianza)
        for p in motor.reconocer(preparada)
    ]
    return Pantalla(imagen.width, imagen.height, _pegar_partidas(agrupar_en_lineas(limpiar(palabras))), "ocr", None, tuple(franjas))
