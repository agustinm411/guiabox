"""Ajustes de la persona, en la carpeta estándar de Windows. Nunca incluyen la clave de IA."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path

OPCIONES = {
    "idioma": ("auto", "es", "en"),
    "nivel": ("guiado", "breve"),
    "voz": ("auto", "windows"),
    "motor_ocr": ("auto", "tesseract", "windows"),
}


def carpeta_datos() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "GuiaBox"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "guiabox"


@dataclass
class Ajustes:
    idioma: str = "auto"
    nivel: str = "guiado"
    voz: str = "auto"
    velocidad_voz: int = 0
    motor_ocr: str = "auto"
    segundos_sin_cambios: int = 120
    registro: bool = False
    consentimiento_ia: bool = False

    @classmethod
    def cargar(cls, ruta: Path | None = None) -> Ajustes:
        ruta = ruta or carpeta_datos() / "ajustes.json"
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        nuevo = cls()
        if not isinstance(datos, dict):
            return nuevo
        for campo in fields(cls):
            valor = datos.get(campo.name)
            if type(valor) is not type(getattr(nuevo, campo.name)):
                continue
            if campo.name in OPCIONES and valor not in OPCIONES[campo.name]:
                continue
            setattr(nuevo, campo.name, valor)
        nuevo.velocidad_voz = max(-10, min(10, nuevo.velocidad_voz))
        nuevo.segundos_sin_cambios = max(30, min(3600, nuevo.segundos_sin_cambios))
        return nuevo

    def guardar(self, ruta: Path | None = None) -> None:
        ruta = ruta or carpeta_datos() / "ajustes.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        temporal.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        temporal.replace(ruta)
