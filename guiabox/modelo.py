"""Estructuras que representan lo que se ve en la pantalla de la máquina virtual."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, order=True)
class Caja:
    x: int
    y: int
    ancho: int
    alto: int

    @property
    def x1(self) -> int:
        return self.x + self.ancho

    @property
    def y1(self) -> int:
        return self.y + self.alto

    @property
    def area(self) -> int:
        return self.ancho * self.alto

    @property
    def centro(self) -> tuple[int, int]:
        return self.x + self.ancho // 2, self.y + self.alto // 2

    def ampliada(self, margen: int) -> Caja:
        x, y = max(0, self.x - margen), max(0, self.y - margen)
        return Caja(x, y, self.x1 + margen - x, self.y1 + margen - y)

    def cruza(self, otra: Caja) -> bool:
        return self.x < otra.x1 and otra.x < self.x1 and self.y < otra.y1 and otra.y < self.y1

    def comun(self, otra: Caja) -> int:
        ancho = min(self.x1, otra.x1) - max(self.x, otra.x)
        alto = min(self.y1, otra.y1) - max(self.y, otra.y)
        return max(0, ancho) * max(0, alto)

    def unida(self, otra: Caja) -> Caja:
        x, y = min(self.x, otra.x), min(self.y, otra.y)
        return Caja(x, y, max(self.x1, otra.x1) - x, max(self.y1, otra.y1) - y)


@dataclass(frozen=True)
class Palabra:
    texto: str
    caja: Caja
    confianza: float = 100.0


@dataclass(frozen=True)
class Linea:
    palabras: tuple[Palabra, ...]

    @property
    def texto(self) -> str:
        return " ".join(p.texto for p in self.palabras)

    @property
    def caja(self) -> Caja:
        caja = self.palabras[0].caja
        for p in self.palabras[1:]:
            caja = caja.unida(p.caja)
        return caja


@dataclass(frozen=True)
class Pantalla:
    """Texto ordenado de una captura."""

    ancho: int = 0
    alto: int = 0
    lineas: tuple[Linea, ...] = ()
    fuente: str = "ocr"
    cursor: Caja | None = None
    franjas: tuple = field(default=(), compare=False)

    @property
    def texto(self) -> str:
        return "\n".join(linea.texto for linea in self.lineas)

    @property
    def vacia(self) -> bool:
        return not self.lineas

    def lineas_en(self, caja: Caja) -> list[Linea]:
        """Líneas cuyo centro vertical cae en la caja y que la cruzan en horizontal."""
        return [
            linea
            for linea in self.lineas
            if caja.y <= linea.caja.centro[1] < caja.y1 and linea.caja.x < caja.x1 and caja.x < linea.caja.x1
        ]

    def texto_en(self, caja: Caja) -> str:
        """Solo las palabras que están dentro de la caja, en orden de lectura."""
        partes = []
        for linea in self.lineas:
            dentro = [p.texto for p in linea.palabras if 2 * p.caja.comun(caja) > p.caja.area]
            if dentro:
                partes.append(" ".join(dentro))
        return " ".join(partes)


def agrupar_en_lineas(palabras: list[Palabra]) -> tuple[Linea, ...]:
    """Ordena palabras sueltas en líneas, de arriba abajo y de izquierda a derecha."""
    grupos: list[list[Palabra]] = []
    for palabra in sorted(palabras, key=lambda p: (p.caja.centro[1], p.caja.x)):
        for grupo in reversed(grupos[-4:]):
            ref = max(grupo, key=lambda p: p.caja.alto).caja
            comun = min(ref.y1, palabra.caja.y1) - max(ref.y, palabra.caja.y)
            if comun > 0.5 * min(ref.alto, palabra.caja.alto):
                grupo.append(palabra)
                break
        else:
            grupos.append([palabra])
    lineas = [Linea(tuple(sorted(g, key=lambda p: p.caja.x))) for g in grupos]
    return tuple(sorted(lineas, key=lambda linea: (linea.caja.centro[1], linea.caja.x)))
