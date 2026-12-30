"""Punto de entrada de GuíaBox."""

from __future__ import annotations

import sys


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--comprobar":
        from .comprobar import comprobar

        return comprobar(sys.argv[2])
    import wx

    from .ajustes import Ajustes
    from .aplicacion import Aplicacion
    from .textos import elegir
    from .ventana import Ventana

    ajustes = Ajustes.cargar()
    wx_app = wx.App(False)
    wx_app.SetAppName("GuiaBox")
    unico = wx.SingleInstanceChecker(f"GuiaBox-{wx.GetUserId()}")
    app = None
    try:
        if unico.IsAnotherRunning():
            from .textos import usar_idioma

            usar_idioma(ajustes.idioma)
            wx.MessageBox(
                elegir("GuíaBox ya está abierto. Búscalo con Alt y Tab.", "GuíaBox is already open. Find it with Alt and Tab."), "GuíaBox"
            )
            return 1
        app = Aplicacion(ajustes)
        app.aplicar_ajustes()
        # Los botones estándar (Aceptar, Cancelar) también deben salir en el idioma elegido.
        from .textos import idioma

        locale = wx.Locale(wx.LANGUAGE_ENGLISH if idioma() == "en" else wx.LANGUAGE_SPANISH)  # noqa: F841 (debe seguir viva)
        ventana = Ventana(app)
        ventana.Show()
        app.servidor.iniciar()
        wx_app.MainLoop()
        return 0
    finally:
        del unico


if __name__ == "__main__":
    sys.exit(main())
