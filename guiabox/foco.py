"""Deducción de la opción que parece activa. Nunca es una certeza."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from .imagen import Franja, buscar_franjas, color_dominante
from .modelo import Caja, Pantalla


@dataclass(frozen=True)
class Foco:
    texto: str
    caja: Caja
    motivo: str  # franja, borde, casilla, cursor
    marcado: bool | None = None


def _distintos(a: tuple[int, int, int], b: tuple[int, int, int], umbral: int = 24) -> bool:
    return max(abs(x - y) for x, y in zip(a, b)) > umbral


def _marca(texto: str) -> bool | None:
    m = re.match(r"^\W{0,2}[\[(]([ *xX+•■oO0]?)\s?[\])]", texto)
    return None if not m else bool(m[1].strip())


def _limpio(texto: str) -> str:
    texto = re.sub(r"^\W{0,2}[\[(][ *xX+•■oO0]?\s?[\])]\s*", "", texto)
    return texto.strip("<>|_ ").strip()


def _texto_de(pantalla: Pantalla, caja: Caja) -> str:
    return pantalla.texto_en(caja.ampliada(2))


def _crear(pantalla: Pantalla, caja: Caja, motivo: str) -> Foco | None:
    texto = _texto_de(pantalla, caja)
    return Foco(_limpio(texto), caja, motivo, _marca(texto)) if _limpio(texto) else None


def _colores_repetidos(franjas: list[Franja]) -> set[int]:
    """Índices de franjas cuyo color comparten otras: son estilo, no foco."""
    repetidas = set()
    for i, f in enumerate(franjas):
        if any(j != i and not _distintos(f.color, o.color) and not f.caja.cruza(o.caja) for j, o in enumerate(franjas)):
            repetidas.add(i)
    return repetidas


def por_franja(pantalla: Pantalla, franjas: list[Franja]) -> Foco | None:
    """Con una sola captura: la única franja de su color que contiene texto corto."""
    repetidas = _colores_repetidos(franjas)
    candidatas = []
    for i, f in enumerate(franjas):
        texto = _texto_de(pantalla, f.caja)
        if i in repetidas or not _limpio(texto) or re.fullmatch(r"\d{1,3} ?%", texto):
            continue
        # Una franja que contiene a otra es un marco o una barra de progreso.
        if any(o is not f and f.caja.comun(o.caja) > 0.9 * o.caja.area for o in franjas):
            continue
        candidatas.append(f)
    if not candidatas:
        return None
    if len(candidatas) > 1:
        # Un campo de texto suele ser frío y ancho; el foco usa el color más llamativo.
        def llamativo(f: Franja) -> tuple[int, int]:
            r, g, b = f.color
            return (r - b, -f.caja.ancho)

        candidatas.sort(key=llamativo, reverse=True)
    return _crear(pantalla, candidatas[0].caja, "franja")


def _nitidez(matriz: np.ndarray, caja: Caja) -> float:
    zona = matriz[caja.y : caja.y1, caja.x : caja.x1].astype(np.int16)
    if zona.shape[0] < 2 or zona.shape[1] < 2:
        return 0.0
    return float(np.abs(np.diff(zona, axis=0)).max(axis=2).mean() + np.abs(np.diff(zona, axis=1)).max(axis=2).mean())


def por_diferencia(
    antes: np.ndarray, ahora: np.ndarray, pantalla: Pantalla, zonas: list[Caja], franjas: list[Franja]
) -> Foco | None:
    """Tras una tecla: qué elemento ganó resaltado, borde o cursor entre las zonas que cambiaron."""
    if antes.shape != ahora.shape or not zonas:
        return None
    previas = buscar_franjas(antes)

    def estaba(f: Franja) -> bool:
        return any(f.caja.comun(p.caja) > 0.8 * f.caja.area and not _distintos(f.color, p.color) for p in previas)

    ganadas = [f for f in franjas if any(f.caja.cruza(z) for z in zonas) and not estaba(f)]
    ganadas = [f for f in ganadas if not re.fullmatch(r"\d{1,3} ?%", _texto_de(pantalla, f.caja))]
    foco = por_franja(pantalla, ganadas)
    if foco:
        return foco

    mejor: tuple[float, Caja] | None = None
    for zona in zonas:
        zona = Caja(zona.x, zona.y, min(zona.ancho, ahora.shape[1] - zona.x), min(zona.alto, ahora.shape[0] - zona.y))
        if zona.area > 0.35 * ahora.shape[0] * ahora.shape[1]:
            return None  # Cambió casi todo: es otra pantalla, no un movimiento de foco.
        # Un marco de foco suma contornos donde aparece y los resta donde se va.
        ganancia = _nitidez(ahora, zona) - _nitidez(antes, zona)
        fondo = color_dominante(ahora, zona)
        if _distintos(fondo, color_dominante(antes, zona)):
            entorno = color_dominante(ahora, zona.ampliada(max(8, zona.alto // 2)))
            ganancia += 20 if _distintos(fondo, entorno) else 0
        if ganancia > 0 and (mejor is None or ganancia > mejor[0]):
            mejor = (ganancia, zona)
    if not mejor:
        return None
    zona = mejor[1]
    if zona.ancho <= 40 and zona.alto <= 40:
        # Muy pequeña: la marca de una casilla. El nombre está en su mismo renglón.
        for linea in pantalla.lineas:
            c = linea.caja
            if c.y - 4 <= zona.centro[1] < c.y1 + 4 and c.x - 60 <= zona.x < c.x1:
                derecha = Caja(max(0, zona.x - 12), c.y, c.x1 - zona.x + 12, c.alto)
                return _crear(pantalla, derecha, "casilla")
        return None
    return _crear(pantalla, zona, "borde")


def por_cursor(pantalla: Pantalla) -> Foco | None:
    """Modo texto: el renglón donde VirtualBox dice que está el cursor."""
    if not pantalla.cursor:
        return None
    for linea in pantalla.lineas:
        if abs(linea.caja.centro[1] - pantalla.cursor.centro[1]) < pantalla.cursor.alto / 2:
            return Foco(_limpio(linea.texto), linea.caja, "cursor", _marca(linea.texto)) if _limpio(linea.texto) else None
    return None


def deducir(
    antes: np.ndarray | None, ahora: np.ndarray, pantalla: Pantalla, zonas: list[Caja], tras_tecla: bool
) -> Foco | None:
    franjas = list(pantalla.franjas) or buscar_franjas(ahora)
    if tras_tecla and antes is not None:
        if foco := por_diferencia(antes, ahora, pantalla, zonas, franjas):
            return foco
    return por_franja(pantalla, franjas) or por_cursor(pantalla)
