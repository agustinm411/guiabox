"""Análisis de capturas: franjas resaltadas, diferencias y preparación para el OCR.

Una franja es un rectángulo de color liso distinto de lo que tiene encima y debajo:
la opción resaltada de un menú, un botón o una barra de progreso. El OCR suele perder
justamente ese texto, así que se redibuja con el contraste de su entorno.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from .modelo import Caja

UMBRAL_BORDE = 20
ANCHO_MINIMO = 24
ALTO_MINIMO = 9
ALTO_MAXIMO = 90


@dataclass(frozen=True)
class Franja:
    caja: Caja
    color: tuple[int, int, int]
    entorno: tuple[int, int, int]

    @property
    def contraste(self) -> int:
        return max(abs(a - b) for a, b in zip(self.color, self.entorno))


def a_matriz(imagen: Image.Image) -> np.ndarray:
    return np.asarray(imagen.convert("RGB"))


def _tramos(borde: np.ndarray, interior: np.ndarray) -> list[tuple[int, int]]:
    """Tramos rectos [inicio, fin) de un borde horizontal, partidos donde cambia el color interior.

    Se toleran huecos pequeños si el tramo es casi continuo: los trazos de las
    letras producen bordes entrecortados y no deben confundirse con una franja.
    """
    n = borde.size
    color = interior.astype(np.int16)
    corte = np.zeros(n, dtype=bool)
    lejos = np.minimum(np.arange(1, n) + 10, n - 1)
    corte[1:] = (np.abs(color[1:] - color[:-1]).max(axis=1) > UMBRAL_BORDE) & (
        np.abs(color[lejos] - color[:-1]).max(axis=1) > UMBRAL_BORDE
    )
    pos = np.flatnonzero(borde)
    if pos.size < ANCHO_MINIMO:
        return []
    huecos = np.diff(pos) > 9
    tramos: set[tuple[int, int]] = set()
    # Con y sin partir por color: un trazo de letra junto al borde imita un cambio de color.
    for saltos in (huecos | corte[pos[1:]], huecos):
        cortes = np.flatnonzero(saltos)
        inicios = np.concatenate(([0], cortes + 1))
        fines = np.concatenate((cortes, [pos.size - 1]))
        for i, f in zip(inicios, fines):
            largo = int(pos[f] - pos[i]) + 1
            if largo >= ANCHO_MINIMO and (f - i + 1) >= 0.85 * largo:
                tramos.add((int(pos[i]), int(pos[f]) + 1))
    return sorted(tramos)


def _moda(pixeles: np.ndarray) -> tuple[int, int, int]:
    p = pixeles.reshape(-1, 3)
    clave = (p[:, 0].astype(np.int32) >> 3 << 10) | (p[:, 1].astype(np.int32) >> 3 << 5) | (p[:, 2] >> 3)
    valores, cuentas = np.unique(clave, return_counts=True)
    elegido = p[clave == valores[cuentas.argmax()]]
    r, g, b = np.median(elegido, axis=0)
    return int(r), int(g), int(b)


def color_dominante(matriz: np.ndarray, caja: Caja) -> tuple[int, int, int]:
    alto, ancho = matriz.shape[:2]
    y0, y1 = max(0, caja.y), min(alto, caja.y1)
    x0, x1 = max(0, caja.x), min(ancho, caja.x1)
    if y1 <= y0 or x1 <= x0:
        return (0, 0, 0)
    return _moda(matriz[y0:y1, x0:x1])


def buscar_franjas(matriz: np.ndarray) -> list[Franja]:
    alto = matriz.shape[0]
    a = matriz.astype(np.int16)
    borde = np.abs(np.diff(a, axis=0)).max(axis=2) > UMBRAL_BORDE  # borde[y]: entre y e y+1
    filas = np.flatnonzero(borde.sum(axis=1) >= ANCHO_MINIMO)
    # Un mismo borde se mira por dentro y por fuera: puede ser el superior o el inferior.
    superiores = [(int(y) + 1, i, f) for y in filas for i, f in _tramos(borde[y], matriz[y + 1])]
    inferiores = [(int(y) + 1, i, f) for y in filas for i, f in _tramos(borde[y], matriz[y])]
    halladas: list[Franja] = []
    for y, x0, x1 in inferiores:
        cercanos = [t for t in superiores if ALTO_MINIMO <= y - t[0] <= ALTO_MAXIMO]
        for y0, s0, s1 in reversed(cercanos):
            if abs(s0 - x0) > 5 or abs(s1 - x1) > 5:
                continue
            caja = Caja(max(s0, x0), y0, min(s1, x1) - max(s0, x0), y - y0)
            color = color_dominante(matriz, caja)
            dentro = a[caja.y : caja.y1, caja.x : caja.x1]
            if (np.abs(dentro - np.array(color)).max(axis=2) < 28).mean() < 0.5:
                continue
            arriba = matriz[max(0, y0 - 2) : y0, caja.x : caja.x1].reshape(-1, 3)
            abajo = matriz[y : min(alto, y + 2), caja.x : caja.x1].reshape(-1, 3)
            franja = Franja(caja, color, _moda(np.concatenate([arriba, abajo])))
            repetida = any(caja.comun(o.caja) > 0.9 * caja.area for o in halladas)
            if franja.contraste > UMBRAL_BORDE and not repetida:
                halladas.append(franja)
            break
    return halladas


def _entorno_lejano(matriz: np.ndarray, c: Caja) -> tuple[int, int, int]:
    """Color un poco más allá de los bordes superior e inferior, saltando un posible marco."""
    arriba = matriz[max(0, c.y - 12) : max(0, c.y - 6), c.x : c.x1].reshape(-1, 3)
    abajo = matriz[c.y1 + 6 : c.y1 + 12, c.x : c.x1].reshape(-1, 3)
    return _moda(np.concatenate([arriba, abajo])) if arriba.size + abajo.size else color_dominante(matriz, c)


def preparar_para_ocr(
    imagen: Image.Image, franjas: list[Franja] | None = None, factor: int | None = None
) -> tuple[Image.Image, int]:
    """Devuelve la imagen en grises, con las franjas igualadas a su entorno y ampliada."""
    a = a_matriz(imagen)
    if franjas is None:
        franjas = buscar_franjas(a)
    gris = a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    peso = np.array([0.299, 0.587, 0.114])
    for f in sorted(franjas, key=lambda f: -f.caja.area):
        c, entorno = f.caja, _entorno_lejano(a, f.caja)
        marco = max(abs(x - y) for x, y in zip(entorno, f.entorno)) > UMBRAL_BORDE
        if marco:
            # La rodea un marco de foco: se borra, porque el OCR confunde sus líneas con letras.
            m = c.ampliada(4)
            gris[m.y : m.y1, m.x : m.x1] = float(np.dot(entorno, peso))
        zona = a[c.y : c.y1, c.x : c.x1].astype(np.int16)
        distancia = np.abs(zona - np.array(f.color)).max(axis=2) * 1.6
        if marco:
            distancia[:5] = distancia[-5:] = distancia[:, :5] = distancia[:, -5:] = 0
        base = float(np.dot(entorno, peso))
        signo = -1 if base > 110 else 1
        gris[c.y : c.y1, c.x : c.x1] = np.clip(base + signo * distancia, 0, 255)
    fondo = float(np.median(gris[::4, ::4]))
    if fondo > 110:  # fondo claro o gris: se lleva a blanco para ganar contraste
        gris = np.clip(gris * 255.0 / fondo, 0, 255)
    salida = Image.fromarray(gris.astype(np.uint8))
    if factor is None:
        factor = 2 if imagen.width <= 1700 else 1
    if factor > 1:
        salida = salida.resize((salida.width * factor, salida.height * factor), Image.Resampling.BICUBIC)
    return salida, factor


def zonas_cambiadas(antes: np.ndarray, despues: np.ndarray, celda: int = 16) -> list[Caja]:
    """Rectángulos que agrupan las celdas distintas entre dos capturas del mismo tamaño."""
    alto, ancho = despues.shape[:2]
    if antes.shape != despues.shape:
        return [Caja(0, 0, ancho, alto)]
    distinto = (np.abs(antes.astype(np.int16) - despues.astype(np.int16)).max(axis=2)) > 12
    if not distinto.any():
        return []
    fil, col = -(-alto // celda), -(-ancho // celda)
    relleno = np.zeros((fil * celda, col * celda), dtype=bool)
    relleno[:alto, :ancho] = distinto
    rejilla = relleno.reshape(fil, celda, col, celda).any(axis=(1, 3))
    zonas: list[Caja] = []
    vistas = np.zeros_like(rejilla)
    for f0, c0 in zip(*np.nonzero(rejilla)):
        if vistas[f0, c0]:
            continue
        pila, miembros = [(int(f0), int(c0))], []
        vistas[f0, c0] = True
        while pila:
            f, c = pila.pop()
            miembros.append((f, c))
            for df in (-1, 0, 1):
                for dc in (-2, -1, 0, 1, 2):
                    nf, nc = f + df, c + dc
                    if 0 <= nf < fil and 0 <= nc < col and rejilla[nf, nc] and not vistas[nf, nc]:
                        vistas[nf, nc] = True
                        pila.append((nf, nc))
        ys, xs = [m[0] for m in miembros], [m[1] for m in miembros]
        y0, y1, x0, x1 = min(ys) * celda, (max(ys) + 1) * celda, min(xs) * celda, (max(xs) + 1) * celda
        sub = relleno[y0:y1, x0:x1]
        fy, fx = np.flatnonzero(sub.any(axis=1)), np.flatnonzero(sub.any(axis=0))
        zonas.append(Caja(x0 + int(fx[0]), y0 + int(fy[0]), int(fx[-1] - fx[0]) + 1, int(fy[-1] - fy[0]) + 1))
    return zonas


def es_parpadeo(zonas: list[Caja]) -> bool:
    """Un cambio diminuto y aislado: un cursor de texto que parpadea."""
    return len(zonas) == 1 and zonas[0].ancho <= 12 and zonas[0].alto <= 34


def sin_contenido(matriz: np.ndarray) -> bool:
    """Pantalla lisa: apagada, en negro o esperando video."""
    muestra = matriz[::4, ::4].reshape(-1, 3).astype(np.int16)
    return bool((np.abs(muestra - np.median(muestra, axis=0)).max(axis=1) > 16).mean() < 0.0004)
