"""Qué cambió entre dos pantallas y qué vale la pena anunciar."""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .modelo import Caja, Linea, Pantalla

_PORCENTAJE = re.compile(r"(?<![\d.,])(\d{1,3}) ?%")
_NUMERO = re.compile(r"\d+")


def normalizar(texto: str) -> str:
    return re.sub(r"[\W_]+", " ", texto.casefold()).strip()


def parecidas(a: str, b: str, minimo: float = 0.86) -> bool:
    """Mismo texto salvo errores de OCR."""
    a, b = normalizar(a), normalizar(b)
    if a == b:
        return True
    # Con números distintos no es un error de OCR, sino otro dato.
    if _NUMERO.findall(a) != _NUMERO.findall(b):
        return False
    return len(a) >= 8 and SequenceMatcher(None, a, b, autojunk=False).ratio() >= minimo


def solo_cambian_numeros(a: str, b: str) -> bool:
    """Relojes, cuentas regresivas, contadores y porcentajes."""
    a, b = normalizar(a), normalizar(b)
    if a == b or not (_NUMERO.search(a) and _NUMERO.search(b)):
        return False
    a, b = _NUMERO.sub("#", a), _NUMERO.sub("#", b)
    return a == b or len(a) >= 12 and SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.88


def porcentaje(texto: str) -> int | None:
    valores = [int(v) for v in _PORCENTAJE.findall(texto) if int(v) <= 100]
    return valores[0] if len(valores) == 1 else None


def avance(pantalla: Pantalla) -> int | None:
    """Porcentaje escrito en la pantalla o, si no se leyó, el que muestra una barra de progreso."""
    escrito = porcentaje(pantalla.texto)
    if escrito is not None:
        return escrito
    for total in pantalla.franjas:
        t = total.caja
        if t.ancho < 15 * t.alto or any(c.isalpha() for c in pantalla.texto_en(t)):
            continue
        for parte in pantalla.franjas:
            p = parte.caja
            if max(abs(x - y) for x, y in zip(parte.color, total.color)) < 60:
                continue  # del mismo color: un campo de texto, no una barra
            if abs(p.x - t.x) <= 2 and abs(p.y - t.y) <= 2 and abs(p.alto - t.alto) <= 2 and p.ancho < t.ancho:
                return round(100 * p.ancho / t.ancho)
    return None


@dataclass(frozen=True)
class Cambio:
    pantalla_nueva: bool = False
    lineas: tuple[Linea, ...] = ()
    zonas: tuple[Caja, ...] = ()
    porcentaje: int | None = None

    @property
    def vacio(self) -> bool:
        return not self.pantalla_nueva and not self.lineas and self.porcentaje is None

    @property
    def texto(self) -> str:
        return ". ".join(linea.texto for linea in self.lineas)


def comparar(antes: Pantalla | None, ahora: Pantalla, zonas: list[Caja]) -> Cambio:
    """Compara textos y descarta lo repetido, lo numérico y lo que solo es ruido del OCR."""
    actual = avance(ahora)
    if antes is None or antes.vacia:
        return Cambio(not ahora.vacia, ahora.lineas, tuple(zonas), actual)
    if antes.texto == ahora.texto:
        return Cambio(zonas=tuple(zonas), porcentaje=actual if actual != avance(antes) else None)
    if actual == avance(antes):
        actual = None
    viejas = list(antes.lineas)
    nuevas: list[Linea] = []
    for linea in ahora.lineas:
        zona = linea.caja.ampliada(2)
        if zonas and not any(zona.cruza(z) for z in zonas):
            continue  # Esa parte de la imagen es idéntica: cualquier diferencia es del OCR.
        igual = next((v for v in viejas if parecidas(v.texto, linea.texto)), None)
        if igual:
            viejas.remove(igual)
            continue
        cerca = [v for v in viejas if abs(v.caja.centro[1] - linea.caja.centro[1]) <= max(8, linea.caja.alto)]
        if any(solo_cambian_numeros(v.texto, linea.texto) for v in cerca):
            continue
        if normalizar(linea.texto):
            nuevas.append(linea)
    letras = sum(len(linea.texto) for linea in ahora.lineas) or 1
    proporcion = sum(len(linea.texto) for linea in nuevas) / letras
    otra = len(nuevas) >= 2 and proporcion > 0.6 or titulo(antes) != titulo(ahora) and proporcion > 0.4
    return Cambio(otra, tuple(nuevas), tuple(zonas), actual)


# --- partes de una pantalla ----------------------------------------------------

_BOTON = re.compile(r"^<[^<>]+>$")
_PIE = re.compile(r"<(tab|f\d+)>|\bF1\b.*\b(ayuda|help)\b", re.I)


def titulo(pantalla: Pantalla) -> str:
    for linea in pantalla.lineas:
        limpio = re.sub(r"^\W*(\[[!1lI?.]{1,3}\]?|[!1lI]{1,2}\])\s*", "", linea.texto).strip(" -|")
        if sum(c.isalpha() for c in limpio) >= 4:
            return limpio
    return ""


def es_pie(linea: Linea) -> bool:
    return bool(_PIE.search(linea.texto))


def botones(pantalla: Pantalla) -> list[str]:
    """Botones con forma <Texto>, propios de los instaladores en modo texto."""
    hallados: list[str] = []
    for linea in pantalla.lineas:
        if not es_pie(linea):
            hallados += [b.strip() for b in re.findall(r"<([^<>]{2,40})>", linea.texto)]
    return hallados


def cuerpo(pantalla: Pantalla) -> list[str]:
    """Texto sin título, sin fila de botones y sin pie de ayuda."""
    encabezado = titulo(pantalla)
    partes, saltado = [], False
    for linea in pantalla.lineas:
        if not saltado and encabezado and encabezado in linea.texto:
            saltado = True
            continue
        if es_pie(linea):
            continue
        texto = re.sub(r"<[^<>]{2,40}>", "", linea.texto).strip()
        if normalizar(texto):
            partes.append(texto)
    return partes


def unir(partes: list[str]) -> str:
    """Une renglones para la voz: con pausa solo donde termina una frase o empieza otra."""
    salida = ""
    for parte in partes:
        if not salida:
            salida = parte
        elif salida[-1] in ".:;?!," or parte[:1].islower():
            salida += " " + parte
        else:
            salida += ". " + parte
    return salida
