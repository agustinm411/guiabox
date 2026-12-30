"""Códigos de tecla (scancodes, juego 1) que entiende VirtualBox.

Se envía la tecla física, no el carácter. Así la distribución de teclado la decide el
sistema que se está instalando, igual que en la ventana de VirtualBox.
"""

from __future__ import annotations

from dataclasses import dataclass

# nombre: (código, extendida)
CODIGOS: dict[str, tuple[int, bool]] = {
    "escape": (0x01, False),
    "retroceso": (0x0E, False),
    "tab": (0x0F, False),
    "intro": (0x1C, False),
    "intro_num": (0x1C, True),
    "espacio": (0x39, False),
    "arriba": (0x48, True),
    "abajo": (0x50, True),
    "izquierda": (0x4B, True),
    "derecha": (0x4D, True),
    "inicio": (0x47, True),
    "fin": (0x4F, True),
    "repag": (0x49, True),
    "avpag": (0x51, True),
    "insertar": (0x52, True),
    "suprimir": (0x53, True),
    "menu": (0x5D, True),
    "win": (0x5B, True),
    "control": (0x1D, False),
    "alt": (0x38, False),
    "mayus": (0x2A, False),
    "altgr": (0x38, True),
}
CODIGOS |= {f"f{n}": (0x3A + n, False) for n in range(1, 11)} | {"f11": (0x57, False), "f12": (0x58, False)}
for _fila, _base in (("1234567890", 0x02), ("qwertyuiop", 0x10), ("asdfghjkl", 0x1E), ("zxcvbnm", 0x2C)):
    CODIGOS |= {letra: (_base + i, False) for i, letra in enumerate(_fila)}
_NOMBRES = {codigo: nombre for nombre, codigo in CODIGOS.items()}

MODIFICADORES = ("control", "alt", "altgr", "mayus", "win")
_TODOS_LOS_MODIFICADORES = (
    (0x1D, False),
    (0x1D, True),
    (0x38, False),
    (0x38, True),
    (0x2A, False),
    (0x36, False),
    (0x5B, True),
    (0x5C, True),
)


@dataclass(frozen=True)
class Tecla:
    """Una pulsación completa: modificadores, tecla y su liberación."""

    codigo: int
    extendida: bool = False
    modificadores: tuple[str, ...] = ()

    @classmethod
    def de(cls, combinacion: str) -> Tecla:
        """Crea una tecla desde un texto como «control+alt+suprimir»."""
        *mods, nombre = combinacion.lower().split("+")
        codigo, extendida = CODIGOS[nombre]
        return cls(codigo, extendida, tuple(m for m in MODIFICADORES if m in mods))

    @property
    def nombre(self) -> str:
        return _NOMBRES.get((self.codigo, self.extendida), "")

    @property
    def puede_confirmar(self) -> bool:
        """Teclas que en un instalador suelen aceptar, pulsar un botón o iniciar una acción."""
        if self.nombre in ("intro", "intro_num", "espacio", "f8", "f10"):
            return True
        # Alt o Control con otra tecla: aceleradores como Alt+S («Siguiente») o Control+X.
        solo_navega = self.nombre in ("tab", "arriba", "abajo", "izquierda", "derecha", "inicio", "fin")
        return not solo_navega and any(m in self.modificadores for m in ("alt", "altgr", "control"))

    def scancodes(self) -> list[str]:
        salida: list[str] = []
        mods = [CODIGOS[m] for m in self.modificadores]
        for codigo, ext in mods:
            salida += _pulsar(codigo, ext)
        salida += _pulsar(self.codigo, self.extendida) + _soltar(self.codigo, self.extendida)
        for codigo, ext in reversed(mods):
            salida += _soltar(codigo, ext)
        return salida


def _pulsar(codigo: int, extendida: bool) -> list[str]:
    return (["e0"] if extendida else []) + [f"{codigo:02x}"]


def _soltar(codigo: int, extendida: bool) -> list[str]:
    return (["e0"] if extendida else []) + [f"{codigo | 0x80:02x}"]


def soltar_todo() -> list[str]:
    """Libera todos los modificadores, por si alguno quedó pulsado en la máquina."""
    salida: list[str] = []
    for codigo, ext in _TODOS_LOS_MODIFICADORES:
        salida += _soltar(codigo, ext)
    return salida
