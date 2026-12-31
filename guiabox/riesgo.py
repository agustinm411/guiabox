"""Reconoce pantallas donde confirmar puede borrar datos.

Depende de que el texto se haya leído bien, así que puede no detectar todas. Por eso el
resto de la aplicación también pide confirmación cuando no logra leer la pantalla.
"""

from __future__ import annotations

import re
import unicodedata

_VERBOS = (
    r"\w?ormat(e[aeo]\w*|t\w+)?|quitar\w*|remov\w+|limpi\w+|clean\w*|inicializ\w+|initiali[sz]\w+|reclaim\w*|vaciar|borr\w+|elimin\w+|suprimir\w*|destru\w+|sobrescri\w+|sobreescri\w+|"
    r"eras\w+|delet\w+|wip\w+|destroy\w*|overwrit\w+|partici.n\w*|partition\w*|repartition\w*|redimension\w+|resiz\w+"
)
_OBJETOS = (
    r"disc\w*|disk\w*|partici.n\w*|partition\w*|datos|data|unidad\w*|drive\w*|volum\w+|archivos|files|"
    r"cambios|changes|tabla|table|espacio|space|sistema de (ficheros|archivos)|file ?systems?|todo|everything|all"
)
_PATRONES = [
    re.compile(p)
    for p in (
        rf"\b({_VERBOS})\b.{{0,80}}\b({_OBJETOS})\b",
        rf"\b({_OBJETOS})\b.{{0,80}}\b({_VERBOS})\b",
        r"\b(escribir|write|guardar|save|aplicar|apply)\b.{0,50}\b(cambios|changes|partici.n\w*|partition\w*|disc\w*|disk\w*)\b",
        r"\b(se perdera\w*|will be lost|perder\w* .{0,30}(datos|informacion)|lose .{0,30}data)\b",
        r"\b(listo para instalar|ready to install|no conservar nada|keep nothing|start installing)\b",
        r"\b(comenzar|iniciar|empezar|begin|start) (la |the )?(instalaci.n|installation)\b",
        r"\b(grub|boot ?loader|cargador de arranque)\b.{0,60}(/dev/|\b(disc|disk|drive|unidad|instal)\w*)",
        r"\binstal\w*\b.{0,60}\b(grub|boot ?loader|cargador de arranque)\b",
        r"\bmbr\b|\bregistro principal de arranque\b|\bmaster boot record\b",
        r"\b(dar\w*|dando|dado) formato\b|\bcon(tinuar)? (con )?el formato\b|\bproceed with format\b",
        r"\bespacio (de(l)? disco )?(no asignado|sin asignar)\b",
        r"\b(unallocated (disk )?space|d.nde quieres instalar windows|where do you want to install windows)\b",
        r"\b(seleccion\w+ (la )?ubicaci.n para instalar|select (the )?location to install)\b",
        r"\b(mkfs|fdisk|parted|diskpart|dd if=|cfdisk|gdisk|wipefs)\b",
    )
]


def _plano(texto: str) -> str:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    # «F5=Quitar Color» está en el pie de todas las pantallas de MS-DOS: no quita nada del disco.
    return re.sub(r"\s+", " ", re.sub(r"\b(quitar|remove) color\b", "color", sin_tildes.casefold()))


def frases_de_riesgo(texto: str) -> list[str]:
    """Renglones que motivan la advertencia; vacío si no se reconoce riesgo."""
    renglones = [r for r in texto.splitlines() if r.strip()]
    hallados: list[str] = []
    for i, renglon in enumerate(renglones):
        # Una frase puede partirse en dos renglones.
        junto = _plano(renglon + " " + renglones[i + 1]) if i + 1 < len(renglones) else _plano(renglon)
        propio = _plano(renglon)
        if any(p.search(propio) for p in _PATRONES):
            hallados.append(renglon.strip())
        elif any((m := p.search(junto)) and m.start() < len(propio) < m.end() for p in _PATRONES):
            hallados.append(f"{renglon.strip()} {renglones[i + 1].strip()}")
    return hallados


_PREGUNTA_SI_NO = re.compile(r"\b(y|s|yes|si)\s*(/|\bor\b|\bo\b)\s*(n|no)\b")


def pregunta_si_no(texto: str) -> bool:
    """Pregunta de consola del tipo [s/N], donde una letra puede bastar para confirmar."""
    return bool(_PREGUNTA_SI_NO.search(_plano(texto)))
