"""Ventana principal: lista de máquinas, modo lectura y modo control."""

from __future__ import annotations

import sys
import threading
import webbrowser
from pathlib import Path

import wx

from . import VERSION, dialogos, secretos, teclado
from .aplicacion import Aplicacion, deletrear
from .autovoz import Autovoz, hay_lector, palabra_en, tras_mover
from .modelo import Pantalla
from .ocr import ErrorOCR
from .registro import log
from .sesion import CONTROL, LECTURA, Accion, Pregunta
from .teclas import Tecla
from .textos import elegir, idioma, t
from .virtualbox import ErrorVirtualBox, Maquina

ESPECIALES = (
    ("control+alt+suprimir", "Control+Alt+Suprimir", "Control+Alt+Delete"),
    ("win", "Tecla Windows", "Windows key"),
    ("control+win+intro", "Control+Windows+Intro, el Narrador de Windows", "Control+Windows+Enter, Windows Narrator"),
    ("alt+win+s", "Alt+Windows+S, el lector Orca", "Alt+Windows+S, the Orca screen reader"),
    ("f12", "F12", "F12"),
    ("mayus+f10", "Mayúsculas+F10, consola del instalador de Windows", "Shift+F10, Windows Setup console"),
    ("alt+tab", "Alt+Tab", "Alt+Tab"),
    ("alt+f4", "Alt+F4", "Alt+F4"),
    ("control+alt+f1", "Control+Alt+F1", "Control+Alt+F1"),
    ("control+alt+f2", "Control+Alt+F2", "Control+Alt+F2"),
)


class Ventana(wx.Frame):
    def __init__(self, app: Aplicacion) -> None:
        super().__init__(None, title="GuíaBox", size=wx.Size(900, 640))
        self.app = app
        self.maquinas: list[Maquina] = []
        self.mostrada = Pantalla()
        self._ocupada = False
        self.autovoz = Autovoz(app.decir, lambda: not app.anunciador.usa_nvda() and not hay_lector())

        self._menus()
        self.CreateStatusBar()
        self.panel = wx.Panel(self)
        self.lista_panel = self._panel_lista()
        self.vm_panel = self._panel_maquina()
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(self.lista_panel, 1, wx.EXPAND | wx.ALL, 8)
        caja.Add(self.vm_panel, 1, wx.EXPAND | wx.ALL, 8)
        self.panel.SetSizer(caja)
        self.SetMinSize(self.FromDIP(wx.Size(560, 380)))

        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        self.Bind(wx.EVT_ACTIVATE, self._activar)
        self.Bind(wx.EVT_CLOSE, self._cerrar)
        self.autovoz.seguir(self)
        self._mostrar_paneles()
        self.lista.SetFocus()
        wx.CallAfter(self.actualizar)

    # --- construcción -----------------------------------------------------------

    def _menus(self) -> None:
        barra = wx.MenuBar()
        self._de_sesion: list[wx.MenuItem] = []

        def agregar(menu, es, en, accion, atajo="", sesion=False):
            elemento = menu.Append(wx.ID_ANY, elegir(es, en) + (f"\t{atajo}" if atajo else ""))
            self.Bind(wx.EVT_MENU, lambda e: accion(), elemento)
            if sesion:
                self._de_sesion.append(elemento)
            return elemento

        def orden(menu, es, en, clave, letra):
            atajo = letra if letra.startswith("F") else f"Ctrl+Shift+{letra}"
            agregar(menu, es, en, lambda: self.ejecutar(clave), atajo, sesion=True)

        maquina = wx.Menu()
        agregar(maquina, "&Actualizar la lista", "&Refresh the list", self.actualizar)
        agregar(maquina, "&Desconectar", "&Disconnect", self.desconectar, sesion=True)
        especiales = wx.Menu()
        for combinacion, es, en in ESPECIALES:
            agregar(especiales, es, en, lambda c=combinacion: self.enviar(Tecla.de(c)), sesion=True)
        maquina.AppendSubMenu(especiales, elegir("&Teclas especiales", "Special &keys"))
        maquina.AppendSeparator()
        agregar(maquina, "&Reanudar si está en pausa", "R&esume if paused", lambda: self._orden_vm("reanudar"), sesion=True)
        agregar(maquina, "Pulsar el &botón de encendido", "Press the power &button", lambda: self._orden_vm("boton_encendido"), sesion=True)
        agregar(maquina, "&Cortar la energía", "&Cut the power", self.cortar, sesion=True)
        maquina.AppendSeparator()
        self.Bind(wx.EVT_MENU, lambda e: self.Close(), maquina.Append(wx.ID_EXIT, elegir("&Salir", "E&xit")))
        barra.Append(maquina, elegir("&Máquina", "&Machine"))

        lectura = wx.Menu()
        orden(lectura, "Cambiar entre lectura y &control", "Switch between reading and &control", "modo", "F12")
        orden(lectura, "&Leer la pantalla completa", "&Read the whole screen", "leer", "L")
        orden(lectura, "Releer lo &último que cambió", "Read the last &change again", "zona", "U")
        orden(lectura, "Decir la &opción probablemente activa", "Say the probably active &option", "opcion", "O")
        orden(lectura, "&Deletrear la palabra del cursor", "&Spell the word at the cursor", "deletrear", "E")
        orden(lectura, "&Repetir el último anuncio", "Repeat the &last announcement", "repetir", "R")
        orden(lectura, "&Hacer clic en la palabra del cursor", "Clic&k the word at the cursor", "clic", "C")
        orden(lectura, "Decir el &estado de la máquina", "Say the machine's s&tatus", "estado", "S")
        lectura.AppendSeparator()
        orden(lectura, "Modo &privado", "&Private mode", "privado", "P")
        agregar(lectura, "Cambiar el &nivel de detalle", "Change the level of &detail", lambda: self.ejecutar("nivel"), "Ctrl+Shift+N")
        barra.Append(lectura, elegir("&Lectura", "&Reading"))

        inteligencia = wx.Menu()
        orden(inteligencia, "&Describir la pantalla", "&Describe the screen", "describir", "D")
        agregar(inteligencia, "&Configurar la clave…", "&Set up the key…", self.configurar_clave)
        agregar(inteligencia, "&Borrar la clave", "De&lete the key", self.borrar_clave)
        agregar(inteligencia, "&Qué se envía y a quién", "&What is sent and to whom", self.privacidad)
        barra.Append(inteligencia, elegir("&Inteligencia artificial", "&Artificial intelligence"))

        herramientas = wx.Menu()
        agregar(herramientas, "&Ajustes…", "&Settings…", self.ajustes)
        barra.Append(herramientas, elegir("&Herramientas", "&Tools"))

        ayuda = wx.Menu()
        agregar(ayuda, "&Lista de teclas", "&List of keys", lambda: self.ejecutar("ayuda"), "Ctrl+Shift+H")
        agregar(ayuda, "&Manual", "&Manual", self.manual)
        agregar(ayuda, "&Acerca de GuíaBox", "&About GuíaBox", self.acerca)
        barra.Append(ayuda, elegir("A&yuda", "&Help"))
        self.SetMenuBar(barra)

    def _panel_lista(self) -> wx.Panel:
        panel = wx.Panel(self.panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        titulo = elegir("&Máquinas virtuales:", "Virtual &machines:")
        caja.Add(wx.StaticText(panel, label=titulo), 0, wx.BOTTOM, 4)
        self.lista = wx.ListBox(panel, style=wx.LB_SINGLE)
        self.lista.SetName(titulo.replace("&", "").rstrip(":"))
        self._llenar_lista(elegir("Buscando máquinas…", "Looking for machines…"))
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.conectar())
        self.lista.Bind(wx.EVT_LISTBOX, self._elegida)
        caja.Add(self.lista, 1, wx.EXPAND)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        self.boton_conectar = wx.Button(panel, label=elegir("&Encender y conectar", "&Start and connect"))
        self.boton_conectar.Bind(wx.EVT_BUTTON, lambda e: self.conectar())
        self.boton_actualizar = wx.Button(panel, label=elegir("Ac&tualizar", "Re&fresh"))
        self.boton_actualizar.Bind(wx.EVT_BUTTON, lambda e: self.actualizar())
        fila.Add(self.boton_conectar, 0, wx.RIGHT, 8)
        fila.Add(self.boton_actualizar)
        caja.Add(fila, 0, wx.TOP, 8)
        panel.SetSizer(caja)
        return panel

    def _panel_maquina(self) -> wx.Panel:
        panel = wx.Panel(self.panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        letra = wx.Font(wx.FontInfo(12).Family(wx.FONTFAMILY_TELETYPE))
        lectura = elegir("Pantalla de la máquina", "Machine screen")
        self.etiqueta = wx.StaticText(panel, label=lectura)
        caja.Add(self.etiqueta, 0, wx.BOTTOM, 4)
        # Un cuadro de texto normal: NVDA ya sabe recorrerlo por líneas, palabras y letras.
        self.texto = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP | wx.TE_NOHIDESEL)
        self.texto.SetName(lectura)
        control = elegir("Teclado de la máquina", "Machine keyboard")
        self.control = wx.TextCtrl(panel, style=wx.TE_READONLY)
        # Con el modo privado se usa un campo de contraseña, que los lectores de pantalla no pronuncian.
        self.control_privado = wx.TextCtrl(panel, style=wx.TE_READONLY | wx.TE_PASSWORD)
        for campo in (self.control, self.control_privado):
            campo.SetName(control)
        for campo in (self.texto, self.control, self.control_privado):
            campo.SetFont(letra)
        caja.Add(self.texto, 1, wx.EXPAND)
        caja.Add(self.control, 0, wx.EXPAND)
        caja.Add(self.control_privado, 0, wx.EXPAND)
        panel.SetSizer(caja)
        return panel

    # --- estado visible -----------------------------------------------------------

    def _mostrar_paneles(self) -> None:
        sesion = self.app.sesion
        conectada = sesion is not None
        self.lista_panel.Show(not conectada)
        self.vm_panel.Show(conectada)
        for elemento in self._de_sesion:
            elemento.Enable(conectada)
        if conectada:
            controla = sesion.modo == CONTROL
            self.control.Show(controla and not sesion.privado)
            self.control_privado.Show(controla and sesion.privado)
            self.vm_panel.Layout()
            campo = self.texto if not controla else self.control_privado if sesion.privado else self.control
            campo.SetFocus()
            modo = t(f"modo_{sesion.modo}_breve") + (" " + t("privado_si") if sesion.privado else "")
            self.SetStatusText(f"{sesion.maquina.nombre}. {modo}")
            self.SetTitle(f"{sesion.maquina.nombre} - GuíaBox")
        else:
            self.SetTitle("GuíaBox")
            self.SetStatusText(elegir("Sin conexión con una máquina", "Not connected to a machine"))
        self.panel.Layout()

    def _elegida(self, evento=None) -> None:
        if evento:
            evento.Skip()
        maquina = self._seleccion()
        encendida = bool(maquina and maquina.encendida)
        self.boton_conectar.SetLabel(elegir("&Conectar", "&Connect") if encendida else elegir("&Encender y conectar", "&Start and connect"))
        self.boton_conectar.Enable(maquina is not None and not self._ocupada)
        self.lista_panel.Layout()

    def _seleccion(self) -> Maquina | None:
        i = self.lista.GetSelection()
        return self.maquinas[i] if 0 <= i < len(self.maquinas) else None

    def _aparte(self, trabajo, despues) -> None:
        """Hace un trabajo lento fuera de la ventana y vuelve con (resultado, error)."""

        def correr():
            resultado = error = None
            try:
                resultado = trabajo()
            except (ErrorVirtualBox, ErrorOCR) as fallo:
                error = fallo
            except Exception as fallo:
                log.exception("Falló una tarea")
                error = fallo
            wx.CallAfter(lambda: despues(resultado, error) if self else None)

        threading.Thread(target=correr, name="tarea", daemon=True).start()

    @staticmethod
    def _mensaje(error: Exception) -> str:
        if isinstance(error, ErrorOCR):
            return t("sin_ocr")
        return t(getattr(error, "clave", "vbox_error"))

    # --- máquinas -----------------------------------------------------------------

    def actualizar(self, anunciar: bool = True) -> None:
        def trabajo():
            return self.app.vbox.version(), self.app.vbox.listar()

        def despues(resultado, error):
            anterior = self._seleccion()
            if error:
                self.maquinas = []
                self.app.decir(self._mensaje(error), urgente=True)
            else:
                version, self.maquinas = resultado
                if not self.app.vbox.version_probada(version) and not getattr(self, "_version_dicha", False):
                    self._version_dicha = True
                    self.app.decir(t("vbox_no_probada", version=version.split("r")[0]))
            self._llenar_lista(elegir("Sin máquinas", "No machines"))
            if self.maquinas:
                iguales = [i for i, m in enumerate(self.maquinas) if anterior and m.uuid == anterior.uuid]
                self.lista.SetSelection(iguales[0] if iguales else 0)
                if anunciar and self.app.sesion is None:
                    n = len(self.maquinas)
                    cantidad = elegir("1 máquina.", "1 machine.") if n == 1 else elegir(f"{n} máquinas.", f"{n} machines.")
                    # Con el foco en la lista, el lector ya lee la máquina elegida.
                    self.app.decir(cantidad if self.FindFocus() is self.lista else f"{cantidad} {self.lista.GetStringSelection()}")
            elif not error:
                self.app.decir(
                    elegir(
                        "VirtualBox no tiene máquinas. Crea una en VirtualBox y pulsa Actualizar.",
                        "VirtualBox has no machines. Create one in VirtualBox and press Refresh.",
                    )
                )
            self._elegida()

        self._aparte(trabajo, despues)

    def _llenar_lista(self, vacia: str) -> None:
        """Una lista nunca queda sin elementos: los lectores dirían «desconocido»."""
        self.lista.Set([f"{m.nombre}, {self._estado(m.estado)}" for m in self.maquinas] or [vacia])
        self.lista.SetSelection(0)

    @staticmethod
    def _estado(estado: str) -> str:
        try:
            return t(f"estado_{estado}")
        except KeyError:
            return estado

    def conectar(self) -> None:
        maquina = self._seleccion()
        if maquina is None or self._ocupada or self.app.sesion:
            return
        self._ocupada = True
        self.boton_conectar.Disable()
        self.app.decir(self._aviso_inicio(maquina), urgente=True)

        def trabajo():

            if self.app.vbox.estado(maquina.uuid) not in ("running", "paused", "gurumeditation"):
                self.app.vbox.encender(maquina.uuid)
                self.app.decir(t("iniciada"))
            encendida = Maquina(maquina.nombre, maquina.uuid, self.app.vbox.estado(maquina.uuid))
            return self.app.conectar(
                encendida,
                al_cambiar=lambda p: wx.CallAfter(self._pantalla, p),
                al_preguntar=lambda p: wx.CallAfter(self._preguntar, p),
                al_terminar=lambda: wx.CallAfter(self._terminada),
            )

        def despues(sesion, error):
            self._ocupada = False
            if error:
                self.app.decir(self._mensaje(error), urgente=True)
                self.actualizar(anunciar=False)
                return
            self.mostrada = Pantalla()
            self.texto.SetValue("")
            self._mostrar_paneles()

        self._aparte(trabajo, despues)

    @staticmethod
    def _aviso_inicio(maquina: Maquina) -> str:
        return t("conectada" if maquina.encendida else "iniciando", nombre=maquina.nombre)

    def desconectar(self) -> None:
        sesion = self.app.sesion
        if sesion:
            nombre = sesion.maquina.nombre
            self.app.desconectar()
            self.app.decir(t("desconectada", nombre=nombre), urgente=True)
            self._terminada()

    def _terminada(self) -> None:
        if self.app.sesion and self.app.sesion.viva:
            return  # el aviso era de una sesión anterior
        self.app.desconectar()
        self._mostrar_paneles()
        self.lista.SetFocus()
        self.actualizar(anunciar=False)

    def _orden_vm(self, metodo: str) -> None:
        sesion = self.app.sesion
        if sesion:
            uuid = sesion.maquina.uuid
            self._aparte(lambda: getattr(self.app.vbox, metodo)(uuid), lambda r, e: e and self.app.decir(self._mensaje(e), urgente=True))

    def cortar(self) -> None:
        if dialogos.preguntar(
            self, elegir("Cortar la energía", "Cut the power"),
            elegir("Es como desenchufar un equipo encendido: puedes perder lo que no hayas guardado y dañar una instalación en curso. ¿Continuar?",
                   "This is like unplugging a running computer: unsaved work can be lost and an ongoing installation can be damaged. Continue?"),
            elegir("Cortar la energía", "Cut the power"), elegir("Cancelar", "Cancel"), wx.ICON_WARNING,
        ):  # fmt: skip
            self._orden_vm("cortar")

    # --- avisos de la sesión --------------------------------------------------------

    def _pantalla(self, pantalla: Pantalla) -> None:
        """Muestra el texto nuevo y deja el cursor en la misma línea si todavía existe."""
        if pantalla.texto == self.mostrada.texto and self.texto.GetValue():
            self.mostrada = pantalla
            return
        _, columna, renglon = self.texto.PositionToXY(self.texto.GetInsertionPoint())
        previas = [linea.texto for linea in self.mostrada.lineas]
        actual = previas[renglon] if renglon < len(previas) else ""
        nuevas = [linea.texto for linea in pantalla.lineas]
        iguales = [i for i, texto in enumerate(nuevas) if actual and texto == actual]
        destino = min(iguales, key=lambda i: abs(i - renglon)) if iguales else min(renglon, max(0, len(nuevas) - 1))
        self.mostrada = pantalla
        self.texto.SetValue(pantalla.texto)
        if nuevas:
            self.texto.SetInsertionPoint(self.texto.XYToPosition(min(columna, len(nuevas[destino])), destino))

    def _preguntar(self, pregunta: Pregunta) -> None:
        sesion = self.app.sesion
        if sesion is None:
            return
        self.autovoz.decir(pregunta.texto)
        if sys.platform == "win32" and not self.IsActive():
            self.RequestUserAttention()
        sesion.responder(dialogos.confirmar_riesgo(self, pregunta.texto))

    # --- teclado --------------------------------------------------------------------

    def _tecla(self, evento: wx.KeyEvent) -> None:
        orden = teclado.orden(evento)
        if orden:
            if not teclado.es_repeticion(evento):
                self.ejecutar(orden)
            return
        sesion = self.app.sesion
        if sesion and sesion.modo == CONTROL and self.FindFocus() in (self.control, self.control_privado):
            if teclado.es_modificador(evento):
                evento.Skip()  # Alt por sí solo sigue abriendo los menús de GuíaBox
                return
            tecla = teclado.tecla_fisica(evento)
            if tecla and not (teclado.es_repeticion(evento) and sesion.pendientes):
                self.enviar(tecla)
            return
        clave = evento.GetKeyCode()
        if clave == wx.WXK_F1:
            self.ejecutar("ayuda")
            return
        if clave == wx.WXK_RETURN and self.FindFocus() is self.lista:
            self.conectar()
            return
        if self.FindFocus() is self.texto and clave in (
            wx.WXK_UP, wx.WXK_DOWN, wx.WXK_LEFT, wx.WXK_RIGHT, wx.WXK_HOME, wx.WXK_END, wx.WXK_PAGEUP, wx.WXK_PAGEDOWN,
        ):  # fmt: skip
            control = evento.ControlDown()
            wx.CallAfter(lambda: self.autovoz.decir(tras_mover(self.texto, clave, control)))
        evento.Skip()

    def enviar(self, tecla: Tecla) -> None:
        if self.app.sesion:
            self.app.sesion.enviar(Accion(tecla, nombre=teclado.nombre_hablado(tecla, idioma() == "en")))

    def ejecutar(self, orden: str) -> None:
        sesion = self.app.sesion
        if orden == "ayuda":
            with dialogos.Texto(self, elegir("Lista de teclas", "List of keys"), dialogos.ayuda_teclas(), self.autovoz) as d:
                d.ShowModal()
        elif orden == "nivel":
            self.app.decir(self.app.cambiar_nivel(), urgente=True)
        elif orden == "repetir":
            self.app.decir(self.app.anunciador.ultimo or t("sin_anuncio"), urgente=True)
        elif sesion is None:
            self.app.decir(t("no_conectado"), urgente=True)
        elif orden == "modo":
            sesion.cambiar_modo(LECTURA if sesion.modo == CONTROL else CONTROL)
            self._mostrar_paneles()
        elif orden == "privado":
            sesion.cambiar_privado()
            self._mostrar_paneles()
        elif orden == "deletrear":
            self.app.decir(deletrear(self._palabra()[1]), urgente=True, recordar=False)
        elif orden == "clic":
            self._clic()
        elif orden == "describir":
            self._describir()
        else:
            metodo = {"leer": sesion.leer_todo, "zona": sesion.ultima_zona, "opcion": sesion.opcion_activa, "estado": sesion.texto_estado}[
                orden
            ]
            self.app.decir(metodo(), urgente=True, recordar=False)

    def _palabra(self) -> tuple[int, str]:
        ok, columna, renglon = self.texto.PositionToXY(self.texto.GetInsertionPoint())
        lineas = self.mostrada.lineas
        if not ok or renglon >= len(lineas):
            return 0, ""
        inicio = 0
        for palabra in lineas[renglon].palabras:
            if columna <= inicio + len(palabra.texto):
                self._objetivo = palabra
                return renglon, palabra_en(palabra.texto, max(0, columna - inicio)) or palabra.texto
            inicio += len(palabra.texto) + 1
        self._objetivo = lineas[renglon].palabras[-1]
        return renglon, self._objetivo.texto

    def _clic(self) -> None:
        _, palabra = self._palabra()
        if not palabra:
            self.app.decir(t("clic_sin_texto"), urgente=True)
            return
        self.app.sesion.enviar(Accion(clic=self._objetivo.caja.centro, destino=palabra))

    # --- IA, ajustes y ayuda ----------------------------------------------------------

    def _describir(self) -> None:
        sesion = self.app.sesion
        if not sesion.privado:
            if not self.app.ajustes.consentimiento_ia:
                self.autovoz.decir(dialogos.texto_privacidad())
                if not dialogos.preguntar(
                    self, elegir("Permiso para enviar capturas", "Permission to send screenshots"), dialogos.texto_privacidad(),
                    elegir("Acepto enviar capturas", "I agree to send screenshots"), elegir("No acepto", "I do not agree"),
                ):  # fmt: skip
                    return
                self.app.ajustes.consentimiento_ia = True
                self.app.guardar()
            if not secretos.leer_clave() and not self.configurar_clave():
                return
        self.app.decir(sesion.describir(), urgente=True)

    def configurar_clave(self) -> bool:
        with dialogos.AsistenteClave(self, self.autovoz, self.app.decir) as d:
            guardada = d.ShowModal() == wx.ID_OK
        if guardada:
            self.app.decir(elegir("Clave guardada.", "Key saved."), urgente=True)
        return guardada

    def borrar_clave(self) -> None:
        if not dialogos.preguntar(
            self, elegir("Borrar la clave", "Delete the key"),
            elegir("¿Borrar la clave de Anthropic de este equipo? La cuenta y el saldo no cambian.", "Delete the Anthropic key from this computer? The account and credit do not change."),
            elegir("Borrar", "Delete"), elegir("Cancelar", "Cancel"),
        ):  # fmt: skip
            return
        try:
            secretos.borrar_clave()
            self.app.decir(elegir("Clave borrada.", "Key deleted."), urgente=True)
        except secretos.ErrorSecretos:
            self.app.decir(elegir("Windows no permitió borrar la clave.", "Windows did not allow the key to be deleted."), urgente=True)

    def privacidad(self) -> None:
        with dialogos.Texto(
            self, elegir("Qué se envía y a quién", "What is sent and to whom"), dialogos.texto_privacidad(), self.autovoz
        ) as d:
            d.ShowModal()

    def ajustes(self) -> None:
        with dialogos.DialogoAjustes(self, self.app.ajustes, self.autovoz) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            d.aplicar()
        self.app.aplicar_ajustes()
        guardados = self.app.guardar()
        self.app.decir(
            elegir("Ajustes guardados.", "Settings saved.")
            if guardados
            else elegir("No pude guardar los ajustes.", "I could not save the settings."),
            urgente=True,
        )

    def manual(self) -> None:
        from .ocr import _carpeta_programa

        nombre = elegir("manual.html", "manual_en.html")
        local = _carpeta_programa() / "manual" / nombre
        webbrowser.open(Path(local).as_uri() if local.is_file() else "https://github.com/agustinm411/guiabox/tree/main/docs")

    def acerca(self) -> None:
        texto = f"GuíaBox {VERSION}\n\n" + elegir(
            "Lee en voz alta la pantalla de las máquinas de VirtualBox.\nSoftware libre, con licencia GPL versión 2 o posterior, sin garantía.\n"
            "No está afiliado a Oracle, NV Access ni Anthropic. VirtualBox es una marca de Oracle.",
            "Reads the screen of VirtualBox machines aloud.\nFree software under the GPL version 2 or later, without warranty.\n"
            "Not affiliated with Oracle, NV Access or Anthropic. VirtualBox is a trademark of Oracle.",
        )
        with dialogos.Texto(self, elegir("Acerca de GuíaBox", "About GuíaBox"), texto, self.autovoz) as d:
            d.ShowModal()

    # --- ventana ------------------------------------------------------------------------

    def _activar(self, evento: wx.ActivateEvent) -> None:
        self.app.ventana_activa = evento.GetActive()
        evento.Skip()

    def _cerrar(self, evento: wx.CloseEvent) -> None:
        if evento.CanVeto() and self.app.sesion and not dialogos.preguntar(
            self, "GuíaBox",
            elegir("La máquina seguirá encendida, sin ventana. Puedes volver a conectarse al abrir GuíaBox. ¿Cerrar?", "The machine will keep running without a window. You can connect again when you open GuíaBox. Close?"),
            elegir("Cerrar GuíaBox", "Close GuíaBox"), elegir("Cancelar", "Cancel"),
        ):  # fmt: skip
            evento.Veto()
            return
        self.Hide()
        self.app.cerrar()
        evento.Skip()
