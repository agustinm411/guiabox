"""Traduce las teclas pulsadas en la ventana: órdenes de GuíaBox o teclas para la máquina."""

from __future__ import annotations

import sys

import wx

from .teclas import CODIGOS, Tecla

C, M = wx.MOD_CONTROL, wx.MOD_SHIFT

# Órdenes propias. Valen en los dos modos y nunca se envían a la máquina.
RESERVADAS: dict[tuple[int, int], str] = {
    (wx.MOD_NONE, wx.WXK_F12): "modo",
    (C | M, ord("L")): "leer",
    (C | M, ord("U")): "zona",
    (C | M, ord("O")): "opcion",
    (C | M, ord("E")): "deletrear",
    (C | M, ord("R")): "repetir",
    (C | M, ord("D")): "describir",
    (C | M, ord("P")): "privado",
    (C | M, ord("N")): "nivel",
    (C | M, ord("S")): "estado",
    (C | M, ord("C")): "clic",
    (C | M, ord("H")): "ayuda",
}

_POR_CODIGO_WX = {
    wx.WXK_ESCAPE: "escape", wx.WXK_BACK: "retroceso", wx.WXK_TAB: "tab", wx.WXK_RETURN: "intro",
    wx.WXK_NUMPAD_ENTER: "intro_num", wx.WXK_SPACE: "espacio", wx.WXK_UP: "arriba", wx.WXK_DOWN: "abajo",
    wx.WXK_LEFT: "izquierda", wx.WXK_RIGHT: "derecha", wx.WXK_HOME: "inicio", wx.WXK_END: "fin",
    wx.WXK_PAGEUP: "repag", wx.WXK_PAGEDOWN: "avpag", wx.WXK_INSERT: "insertar", wx.WXK_DELETE: "suprimir",
}  # fmt: skip
_POR_CODIGO_WX |= {wx.WXK_F1 + n: f"f{n + 1}" for n in range(12)}
_MODIFICADORES_WX = {wx.WXK_CONTROL, wx.WXK_ALT, wx.WXK_SHIFT, wx.WXK_WINDOWS_LEFT, wx.WXK_WINDOWS_RIGHT, wx.WXK_RAW_CONTROL}


def orden(evento: wx.KeyEvent) -> str | None:
    return RESERVADAS.get((evento.GetModifiers(), evento.GetKeyCode()))


def es_modificador(evento: wx.KeyEvent) -> bool:
    return evento.GetKeyCode() in _MODIFICADORES_WX


def es_repeticion(evento: wx.KeyEvent) -> bool:
    """Tecla mantenida: en Windows, el bit 30 dice si ya estaba pulsada."""
    return sys.platform == "win32" and bool(evento.GetRawKeyFlags() & (1 << 30))


def _modificadores(evento: wx.KeyEvent) -> tuple[str, ...]:
    control, alt, altgr = evento.ControlDown(), evento.AltDown(), False
    if sys.platform == "win32":
        import win32api

        def abajo(vk: int) -> bool:
            return bool(win32api.GetAsyncKeyState(vk) & 0x8000)

        if abajo(0xA5):  # AltGr llega como Control izquierdo más Alt derecho
            altgr, alt, control = True, abajo(0xA4), abajo(0xA3)
    marcas = (("control", control), ("alt", alt), ("altgr", altgr), ("mayus", evento.ShiftDown()))
    return tuple(nombre for nombre, activa in marcas if activa)


def tecla_fisica(evento: wx.KeyEvent) -> Tecla | None:
    mods = _modificadores(evento)
    if sys.platform == "win32":
        datos = evento.GetRawKeyFlags()
        codigo = (datos >> 16) & 0xFF
        if codigo:
            return Tecla(codigo, bool(datos & (1 << 24)), mods)
    clave = evento.GetKeyCode()
    nombre = _POR_CODIGO_WX.get(clave) or (chr(clave).lower() if 32 < clave < 127 else "")
    return Tecla(*CODIGOS[nombre], mods) if nombre in CODIGOS else None


_NOMBRES = {
    "intro": ("Intro", "Enter"), "intro_num": ("Intro", "Enter"), "espacio": ("Espacio", "Space"), "escape": ("Escape", "Escape"),
    "suprimir": ("Suprimir", "Delete"), "retroceso": ("Retroceso", "Backspace"), "control": ("Control", "Control"),
    "alt": ("Alt", "Alt"), "altgr": ("AltGr", "AltGr"), "mayus": ("Mayúsculas", "Shift"), "win": ("Windows", "Windows"), "tab": ("Tab", "Tab"),
}  # fmt: skip


def nombre_hablado(tecla: Tecla, ingles: bool = False) -> str:
    partes = [*tecla.modificadores, tecla.nombre or "?"]
    return " ".join(_NOMBRES[p][ingles] if p in _NOMBRES else p.upper() for p in partes)
