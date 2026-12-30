"""Lee la propia ventana cuando no hay ningún lector de pantalla en marcha."""

from __future__ import annotations

import sys

import wx

from .aplicacion import nombre_caracter
from .textos import elegir


def hay_lector() -> bool:
    """Indicador de Windows que activan NVDA, JAWS y el Narrador."""
    if sys.platform != "win32":
        return False
    import ctypes

    activo = ctypes.c_int(0)
    ctypes.windll.user32.SystemParametersInfoW(0x46, 0, ctypes.byref(activo), 0)  # SPI_GETSCREENREADER
    return bool(activo.value)


def _limpio(texto: str) -> str:
    return texto.split("\t")[0].replace("&", "")


def nombre(control: wx.Window) -> str:
    """Etiqueta y valor de un control, como los diría un lector de pantalla."""
    if isinstance(control, wx.CheckBox):
        return f"{_limpio(control.GetLabel())}, " + (
            elegir("marcada", "checked") if control.GetValue() else elegir("sin marcar", "not checked")
        )
    if isinstance(control, wx.Button):
        return f"{_limpio(control.GetLabel())}, {elegir('botón', 'button')}"
    etiqueta = _limpio(control.GetName())
    if isinstance(control, (wx.Choice, wx.ListBox)):
        return f"{etiqueta}: {control.GetStringSelection()}"
    if isinstance(control, wx.SpinCtrl):
        return f"{etiqueta}: {control.GetValue()}"
    if isinstance(control, wx.TextCtrl):
        if control.HasFlag(wx.TE_PASSWORD):
            return etiqueta
        if control.IsMultiLine():
            return f"{etiqueta}. {control.GetValue()}" if len(control.GetValue()) < 1500 else etiqueta
        return f"{etiqueta}: {control.GetValue()}"
    return etiqueta


class Autovoz:
    def __init__(self, decir, activa) -> None:
        self._decir, self._activa = decir, activa

    def decir(self, texto: str) -> None:
        if texto and self._activa():
            self._decir(texto, urgente=True, recordar=False)

    def seguir(self, ventana: wx.TopLevelWindow, presentar: str = "") -> None:
        """Anuncia el foco, las listas, las casillas y los menús de una ventana."""
        ventana.Bind(wx.EVT_CHILD_FOCUS, self._foco)
        for tipo in (wx.EVT_LISTBOX, wx.EVT_CHOICE):
            ventana.Bind(tipo, self._valor)
        ventana.Bind(wx.EVT_CHECKBOX, self._casilla)
        ventana.Bind(wx.EVT_MENU_HIGHLIGHT, self._menu)
        if presentar:
            self.decir(presentar)

    def _foco(self, evento) -> None:
        evento.Skip()
        control = evento.GetWindow()
        if isinstance(control, wx.Control):
            self.decir(nombre(control))

    def _valor(self, evento) -> None:
        evento.Skip()
        self.decir(evento.GetString())

    def _casilla(self, evento) -> None:
        evento.Skip()
        self.decir(nombre(evento.GetEventObject()))

    def _menu(self, evento) -> None:
        evento.Skip()
        barra = getattr(evento.GetEventObject(), "GetMenuBar", lambda: None)()
        elemento = barra.FindItemById(evento.GetMenuId()) if barra and evento.GetMenuId() > 0 else None
        if elemento:
            self.decir(_limpio(elemento.GetItemLabel()))


def tras_mover(texto: wx.TextCtrl, tecla: int, por_palabra: bool) -> str:
    """Qué leer después de mover el cursor de texto, según la tecla usada."""
    ok, columna, renglon = texto.PositionToXY(texto.GetInsertionPoint())
    linea = texto.GetLineText(renglon) if ok and texto.GetNumberOfLines() else ""
    if tecla in (wx.WXK_LEFT, wx.WXK_RIGHT) and por_palabra:
        return palabra_en(linea, columna) or elegir("en blanco", "blank")
    if tecla in (wx.WXK_LEFT, wx.WXK_RIGHT, wx.WXK_HOME, wx.WXK_END) and not por_palabra:
        return nombre_caracter(linea[columna]) if columna < len(linea) else elegir("fin de línea", "end of line")
    return linea or elegir("en blanco", "blank")


def palabra_en(linea: str, columna: int) -> str:
    inicio = 0
    for palabra in linea.split(" "):
        if inicio <= columna <= inicio + len(palabra) and palabra:
            return palabra
        inicio += len(palabra) + 1
    return ""
