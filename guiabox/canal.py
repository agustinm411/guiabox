"""Canal local para el complemento de NVDA: una tubería con nombre, sin puertos de red.

Cada conexión lleva una orden y una respuesta, ambas en una línea JSON. Solo puede
conectarse la misma persona que abrió GuíaBox, y solo desde este equipo.
"""

from __future__ import annotations

import json
import sys
import threading
from collections.abc import Callable

from .registro import log
from .textos import t

VERSION = 1
MAXIMO = 4096
ORDENES = ("leer", "repetir", "nivel", "describir", "estado")


def nombre_tuberia() -> str:
    import ctypes
    import os

    sesion = ctypes.c_ulong()
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sesion))
    return rf"\\.\pipe\GuiaBox-{sesion.value}"


def responder(linea: bytes, atender: Callable[[str], str]) -> bytes:
    """Interpreta una petición. Nunca lanza: lo inválido recibe una respuesta de error."""
    try:
        orden = json.loads(linea.decode("utf-8")).get("orden")
        if orden in ORDENES:
            respuesta = {"version": VERSION, "ok": True, "texto": atender(orden)}
        else:
            respuesta = {"version": VERSION, "ok": False, "texto": t("orden_desconocida")}
    except (ValueError, AttributeError):
        respuesta = {"version": VERSION, "ok": False, "texto": t("orden_desconocida")}
    except Exception:
        log.exception("Falló una orden del complemento")
        respuesta = {"version": VERSION, "ok": False, "texto": t("orden_desconocida")}
    return json.dumps(respuesta, ensure_ascii=False).encode("utf-8") + b"\n"


class Servidor:
    def __init__(self, atender: Callable[[str], str], nombre: str | None = None) -> None:
        self._atender = atender
        self._nombre = nombre or (nombre_tuberia() if sys.platform == "win32" else "")
        self._fin = threading.Event()
        self._hilo: threading.Thread | None = None

    def iniciar(self) -> None:
        if sys.platform != "win32":
            return
        self._hilo = threading.Thread(target=self._escuchar, name="canal", daemon=True)
        self._hilo.start()

    def cerrar(self) -> None:
        self._fin.set()
        if self._hilo:
            try:  # despierta al hilo que espera una conexión
                with open(self._nombre, "r+b", buffering=0):
                    pass
            except OSError:
                pass
            self._hilo.join(timeout=2)

    @staticmethod
    def _solo_esta_persona():
        import win32api
        import win32con
        import win32security

        ficha = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        persona = win32security.GetTokenInformation(ficha, win32security.TokenUser)[0]
        permisos = win32security.ACL()
        permisos.AddAccessAllowedAce(win32security.ACL_REVISION, win32con.GENERIC_READ | win32con.GENERIC_WRITE, persona)
        atributos = win32security.SECURITY_ATTRIBUTES()
        atributos.SECURITY_DESCRIPTOR.SetSecurityDescriptorDacl(1, permisos, 0)
        return atributos

    def _escuchar(self) -> None:
        import pywintypes
        import win32file
        import win32pipe

        RECHAZAR_REMOTOS, PRIMERA_INSTANCIA = 0x8, 0x00080000
        try:
            tuberia = win32pipe.CreateNamedPipe(
                self._nombre,
                win32pipe.PIPE_ACCESS_DUPLEX | PRIMERA_INSTANCIA,
                win32pipe.PIPE_TYPE_BYTE | win32pipe.PIPE_READMODE_BYTE | win32pipe.PIPE_WAIT | RECHAZAR_REMOTOS,
                1,
                65536,
                MAXIMO,
                0,
                self._solo_esta_persona(),
            )
        except pywintypes.error as error:
            log.error("No se pudo abrir el canal del complemento: %s", error.winerror)
            return
        try:
            while not self._fin.is_set():
                try:
                    try:
                        win32pipe.ConnectNamedPipe(tuberia, None)
                    except pywintypes.error as error:
                        if error.winerror != 535:  # 535: ya se había conectado
                            raise
                    if self._fin.is_set():
                        break
                    datos = b""
                    while b"\n" not in datos and len(datos) < MAXIMO:
                        datos += win32file.ReadFile(tuberia, MAXIMO)[1]
                    win32file.WriteFile(tuberia, responder(datos.split(b"\n", 1)[0], self._atender))
                    win32file.FlushFileBuffers(tuberia)
                except pywintypes.error as error:
                    log.info("Conexión del complemento interrumpida: %s", error.winerror)
                finally:
                    try:
                        win32pipe.DisconnectNamedPipe(tuberia)
                    except pywintypes.error:
                        pass
        finally:
            win32file.CloseHandle(tuberia)
