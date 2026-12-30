"""Clave de Anthropic en el Administrador de credenciales de Windows."""

from __future__ import annotations

import sys

DESTINO = "GuiaBox/Anthropic"


class ErrorSecretos(Exception):
    pass


def _win32cred():
    if sys.platform != "win32":
        raise ErrorSecretos("El almacén de credenciales solo existe en Windows")
    import win32cred

    return win32cred


def leer_clave() -> str | None:
    try:
        modulo = _win32cred()
    except ErrorSecretos:
        return None
    import pywintypes

    try:
        dato = modulo.CredRead(DESTINO, modulo.CRED_TYPE_GENERIC)["CredentialBlob"]
    except pywintypes.error:
        return None
    return dato.decode("utf-16-le") if isinstance(dato, bytes) else dato


def guardar_clave(clave: str) -> None:
    modulo = _win32cred()
    import pywintypes

    try:
        modulo.CredWrite(
            {
                "Type": modulo.CRED_TYPE_GENERIC,
                "TargetName": DESTINO,
                "UserName": "GuiaBox",
                "CredentialBlob": clave.strip(),
                "Persist": modulo.CRED_PERSIST_LOCAL_MACHINE,
            },
            0,
        )
    except pywintypes.error as error:
        raise ErrorSecretos(str(error)) from error


def borrar_clave() -> None:
    modulo = _win32cred()
    import pywintypes

    try:
        modulo.CredDelete(DESTINO, modulo.CRED_TYPE_GENERIC, 0)
    except pywintypes.error as error:
        if error.winerror != 1168:  # no existe
            raise ErrorSecretos(str(error)) from error
