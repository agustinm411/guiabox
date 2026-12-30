"""Registro de errores, apagado por defecto. Nunca recibe teclas, textos de pantalla ni claves."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from .ajustes import carpeta_datos

log = logging.getLogger("guiabox")
log.propagate = False
log.addHandler(logging.NullHandler())


def ruta_registro():
    return carpeta_datos() / "errores.log"


def configurar(activo: bool) -> None:
    for manejador in list(log.handlers):
        if isinstance(manejador, RotatingFileHandler):
            log.removeHandler(manejador)
            manejador.close()
    if activo:
        ruta_registro().parent.mkdir(parents=True, exist_ok=True)
        manejador = RotatingFileHandler(ruta_registro(), maxBytes=500_000, backupCount=1, encoding="utf-8")
        manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(manejador)
        log.setLevel(logging.INFO)
