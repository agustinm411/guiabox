"""Lectura de la memoria de texto de VirtualBox (`debugvm info vgatext` y `vga`)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .modelo import Caja, Linea, Palabra, Pantalla

NO_ES_TEXTO = "Not in text mode!"


@dataclass(frozen=True)
class Rejilla:
    columnas: int
    filas: tuple[str, ...]


def interpretar(salida: str) -> Rejilla | None:
    """Devuelve la rejilla de caracteres, o None si la pantalla no está en modo texto."""
    lineas = salida.replace("\r\n", "\n").split("\n")
    for i, linea in enumerate(lineas):
        m = re.match(r"^-+ (\d+)x(\d+)(?: \(\+\d+ before, \+\d+ after\))? -+$", linea)
        if not m:
            continue
        columnas, filas = int(m[1]), int(m[2])
        cuerpo = lineas[i + 1 : i + 1 + filas]
        if len(cuerpo) < filas or columnas == 0:
            return None
        return Rejilla(columnas, tuple(f.ljust(columnas)[:columnas] for f in cuerpo))
    return None


def posicion_cursor(salida: str) -> tuple[int, int] | None:
    """Fila y columna del cursor de texto, según `debugvm info vga`."""
    valores = {}
    for campo in ("cbLine", "offStart", "offCursr"):
        m = re.search(rf"^{campo}:\s*(0x[0-9a-fA-F]+|0)\b", salida, re.M)
        if not m:
            return None
        valores[campo] = int(m[1], 16)
    if not valores["cbLine"] or valores["offCursr"] < valores["offStart"]:
        return None
    # Cada fila ocupa cbLine bytes y tiene cbLine / 8 columnas, igual que en vgatext.
    fila, resto = divmod(valores["offCursr"] - valores["offStart"], valores["cbLine"])
    return fila, resto // 8


def _completar(palabra: str, caja: Caja, ocr: Pantalla | None) -> str:
    """Rellena con el OCR los puntos que reemplazan tildes, eñes y bordes."""
    if "." not in palabra:
        return palabra
    candidatas = []
    if ocr:
        for linea in ocr.lineas:
            for p in linea.palabras:
                if p.caja.comun(caja) > 0.4 * min(p.caja.area, caja.area):
                    candidatas.append(p.texto)
    if set(palabra) == {"."}:
        # Solo adornos de recuadro, salvo que el OCR vea ahí un signo o una letra.
        return next((c for c in candidatas if len(c) == len(palabra) and (c.isalpha() or set(c) == {"."})), "")
    # También sin los puntos de los extremos, que pueden ser bordes de recuadro pegados.
    for forma in dict.fromkeys((palabra, palabra.lstrip("."), palabra.rstrip("."), palabra.strip("."))):
        patron = re.compile("".join("." if c == "." else re.escape(c) for c in forma))
        for texto in candidatas:
            if patron.fullmatch(texto):
                return texto
    # Bordes pegados a la palabra: varios puntos seguidos al principio o al final.
    return re.sub(r"^\.+|\.{2,}$", "", palabra)


def a_pantalla(rejilla: Rejilla, ancho: int, alto: int, ocr: Pantalla | None = None, cursor=None) -> Pantalla:
    cw, ch = ancho / rejilla.columnas, alto / len(rejilla.filas)
    lineas = []
    for f, fila in enumerate(rejilla.filas):
        palabras = []
        for m in re.finditer(r"\S+", fila):
            caja = Caja(int(m.start() * cw), int(f * ch), max(1, int(len(m[0]) * cw)), max(1, int(ch)))
            if texto := _completar(m[0], caja, ocr):
                palabras.append(Palabra(texto, caja))
        if palabras:
            lineas.append(Linea(tuple(palabras)))
    marca = None
    if cursor and cursor[0] < len(rejilla.filas) and cursor[1] < rejilla.columnas:
        marca = Caja(int(cursor[1] * cw), int(cursor[0] * ch), max(1, int(cw)), max(1, int(ch)))
    return Pantalla(ancho, alto, tuple(lineas), "vgatext", marca, ocr.franjas if ocr else ())
