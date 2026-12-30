"""Clic en un punto de la pantalla de la VM.

VBoxManage no tiene órdenes de ratón, así que solo aquí se usa la interfaz de programación
de VirtualBox (COM), que también se comunica con VirtualBox como programa aparte.
"""

from __future__ import annotations

import time

from .virtualbox import ErrorVirtualBox

BLOQUEO_COMPARTIDO = 1
BOTON_IZQUIERDO = 1


def hacer_clic(uuid: str, x: int, y: int) -> None:
    try:
        import pythoncom
        from win32com.client import Dispatch
    except ImportError as error:
        raise ErrorVirtualBox("clic_no_disponible") from error
    pythoncom.CoInitialize()
    try:
        sesion = None
        try:
            maquina = Dispatch("VirtualBox.VirtualBox").FindMachine(uuid)
            sesion = Dispatch("VirtualBox.Session")
            maquina.LockMachine(sesion, BLOQUEO_COMPARTIDO)
            raton = sesion.Console.Mouse
            # Sin coordenadas absolutas no hay forma fiable de acertar: mejor no hacer nada.
            if not raton.AbsoluteSupported:
                raise ErrorVirtualBox("clic_sin_tableta")
            # Las coordenadas de VirtualBox empiezan en 1.
            for botones in (0, BOTON_IZQUIERDO, 0):
                raton.PutMouseEventAbsolute(x + 1, y + 1, 0, 0, botones)
                time.sleep(0.05)
        finally:
            if sesion is not None and sesion.State == 2:
                sesion.UnlockMachine()
            sesion = None
    except pythoncom.com_error as error:
        raise ErrorVirtualBox("clic_no_disponible", str(error)) from error
    finally:
        pythoncom.CoUninitialize()
