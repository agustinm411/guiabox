"""Voz y braille: NVDA cuando está en marcha, la voz de Windows como respaldo."""

from __future__ import annotations

import ctypes
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Protocol

from .registro import log


class Canal(Protocol):
    def decir(self, texto: str, urgente: bool) -> bool: ...


def pantalla_segura() -> bool:
    """Windows bloqueado o mostrando un aviso de seguridad: no hay que hablar ahí."""
    if sys.platform != "win32":
        return False
    user32 = ctypes.WinDLL("user32")
    user32.OpenInputDesktop.restype = ctypes.c_void_p
    user32.CloseDesktop.argtypes = [ctypes.c_void_p]
    escritorio = user32.OpenInputDesktop(0, False, 0x0100)
    if not escritorio:
        return True
    user32.CloseDesktop(escritorio)
    return False


class NVDA:
    """Interfaz de NVDA para otras aplicaciones (nvdaControllerClient.dll)."""

    def __init__(self, dll=None) -> None:
        self._dll = dll if dll is not None else self._cargar()

    @staticmethod
    def _cargar():
        if sys.platform != "win32":
            return None
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        for ruta in (base / "nvdaControllerClient.dll", base / "terceros" / "nvdaControllerClient.dll"):
            if ruta.is_file():
                try:
                    dll = ctypes.WinDLL(str(ruta))
                except OSError as error:
                    log.error("No se pudo cargar la interfaz de NVDA: %s", error)
                    return None
                for nombre in ("nvdaController_speakText", "nvdaController_brailleMessage"):
                    getattr(dll, nombre).argtypes = [ctypes.c_wchar_p]
                return dll
        return None

    def activo(self) -> bool:
        return self._dll is not None and self._dll.nvdaController_testIfRunning() == 0

    def decir(self, texto: str, urgente: bool) -> bool:
        if not self.activo():
            return False
        if urgente:
            self._dll.nvdaController_cancelSpeech()
        if self._dll.nvdaController_speakText(texto) != 0:
            return False
        self._dll.nvdaController_brailleMessage(texto)
        return True

    def callar(self) -> None:
        if self.activo():
            self._dll.nvdaController_cancelSpeech()


class VozWindows:
    """Voz de Windows (SAPI 5). Debe usarse siempre desde un mismo hilo."""

    ASINCRONO, PURGAR, SIN_XML = 1, 2, 16

    def __init__(self, idioma: str = "es", velocidad: int = 0) -> None:
        self.idioma, self.velocidad = idioma, velocidad
        self._voz = None
        self._fallo = False

    def _preparar(self):
        if self._voz is None and not self._fallo:
            try:
                import pythoncom
                from win32com.client import Dispatch

                pythoncom.CoInitialize()
                self._voz = Dispatch("SAPI.SpVoice")
                primario = "9" if self.idioma == "en" else "A"
                voces = self._voz.GetVoices()
                for i in range(voces.Count):
                    codigos = voces.Item(i).GetAttribute("Language").split(";")
                    if any(c.upper().endswith(primario) for c in codigos):
                        self._voz.Voice = voces.Item(i)
                        break
            except Exception as error:  # COM informa sus fallos con varios tipos
                log.error("La voz de Windows no está disponible: %s", type(error).__name__)
                self._voz, self._fallo = None, True
        return self._voz

    def decir(self, texto: str, urgente: bool) -> bool:
        voz = self._preparar()
        if voz is None:
            return False
        try:
            voz.Rate = self.velocidad
            voz.Speak(texto, self.ASINCRONO | self.SIN_XML | (self.PURGAR if urgente else 0))
        except Exception as error:
            log.error("Falló la voz de Windows: %s", type(error).__name__)
            self._voz = None
            return False
        return True

    def callar(self) -> None:
        if self._voz is not None:
            self.decir("", True)

    def cerrar(self) -> None:
        """Suelta la voz en el mismo hilo que la creó; si no, Windows puede impedir el cierre."""
        if self._voz is not None:
            import pythoncom

            self._voz = None
            pythoncom.CoUninitialize()


class Anunciador:
    """Cola de anuncios en un hilo propio. Lo urgente interrumpe; lo demás espera y se agrupa."""

    AGRUPAR = 0.12
    MEMORIA = 8.0

    def __init__(self, nvda=None, respaldo=None, preferencia: str = "auto", segura=pantalla_segura) -> None:
        self.nvda = nvda if nvda is not None else NVDA()
        self.respaldo = respaldo if respaldo is not None else VozWindows()
        self.preferencia = preferencia
        self.ultimo = ""
        self._segura = segura
        self._cola: queue.Queue = queue.Queue()
        self._con_nvda = False
        self._reciente: tuple[float, str] = (0.0, "")
        self._hilo = threading.Thread(target=self._trabajar, name="anuncios", daemon=True)
        self._hilo.start()

    def usa_nvda(self) -> bool:
        return self.preferencia == "auto" and self.nvda.activo()

    def decir(self, texto: str, urgente: bool = False, recordar: bool = True) -> None:
        texto = texto.strip()
        if not texto:
            return
        if recordar:
            self.ultimo = texto
        self._cola.put((texto, urgente))

    def callar(self) -> None:
        self._vaciar()
        self._cola.put((None, True))

    def _vaciar(self) -> None:
        try:
            while True:
                self._cola.get_nowait()
        except queue.Empty:
            pass

    def cerrar(self) -> None:
        self._cola.put(("", False))
        self._hilo.join(timeout=3)

    def esperar(self, segundos: float = 3) -> None:
        """Espera a que la cola se vacíe; para pruebas y para el cierre."""
        limite = time.monotonic() + segundos
        while self._cola.unfinished_tasks and time.monotonic() < limite:
            time.sleep(0.01)

    def _trabajar(self) -> None:
        pendiente = None
        while True:
            texto, urgente = pendiente or self._cola.get()
            pendiente, tomados = None, 1
            try:
                if texto == "":
                    self.respaldo.cerrar()
                    return
                if texto is None:
                    self.nvda.callar()
                    self.respaldo.callar()
                    continue
                if not urgente:
                    # Varios cambios seguidos salen como un solo anuncio.
                    while True:
                        try:
                            otro = self._cola.get(timeout=self.AGRUPAR)
                        except queue.Empty:
                            break
                        if otro[0] in ("", None) or otro[1]:
                            pendiente = otro
                            break
                        tomados += 1
                        if otro[0] not in texto:
                            texto = f"{texto} {otro[0]}"
                self._emitir(texto, urgente)
            except Exception:
                log.exception("Falló un anuncio")
            finally:
                for _ in range(tomados):
                    self._cola.task_done()

    def _emitir(self, texto: str, urgente: bool) -> None:
        if self._segura():
            return
        ahora = time.monotonic()
        if self.preferencia == "auto" and self.nvda.decir(texto, urgente):
            if not self._con_nvda:
                self.respaldo.callar()
            self._con_nvda = True
        else:
            if self._con_nvda:
                # NVDA se cerró: quizá no alcanzó a leer lo último, así que se repite.
                cuando, previo = self._reciente
                if previo and ahora - cuando < self.MEMORIA and previo not in texto:
                    texto = f"{previo} {texto}"
                self._con_nvda = False
            self.respaldo.decir(texto, urgente)
        self._reciente = (ahora, texto)
