"""Diálogos: ajustes, clave de IA, consentimiento, ayuda y confirmación de riesgo."""

from __future__ import annotations

import threading
import time
import webbrowser

import wx

from . import ia, secretos
from .ajustes import OPCIONES, Ajustes
from .autovoz import nombre
from .registro import ruta_registro
from .teclado import es_repeticion
from .textos import elegir, t

URL_CUENTA = "https://platform.claude.com/"
URL_SALDO = "https://platform.claude.com/settings/billing"
URL_CLAVES = "https://platform.claude.com/settings/keys"


class Pregunta(wx.Dialog):
    """Pregunta con «no» como respuesta inicial.

    Descarta las teclas que la persona ya venía escribiendo para la máquina: solo responde
    después de una pausa sin pulsaciones. Los botones tampoco llevan letra de acceso.
    """

    PAUSA = 0.7

    def __init__(self, padre, titulo: str, texto: str, si: str, no: str, icono: int = wx.ICON_QUESTION) -> None:
        super().__init__(padre, title=titulo)
        self._desde = time.monotonic() + self.PAUSA
        self._voz = getattr(padre, "autovoz", None)
        self._texto = f"{titulo}. {texto}"
        caja, fila = wx.BoxSizer(wx.VERTICAL), wx.BoxSizer(wx.HORIZONTAL)
        arte = wx.ART_WARNING if icono == wx.ICON_WARNING else wx.ART_QUESTION
        fila.Add(wx.StaticBitmap(self, bitmap=wx.ArtProvider.GetBitmapBundle(arte, wx.ART_MESSAGE_BOX)), 0, wx.ALL, 12)
        etiqueta = wx.StaticText(self, label=texto.replace("&", "&&"))
        etiqueta.Wrap(self.FromDIP(560))
        fila.Add(etiqueta, 1, wx.ALL, 12)
        caja.Add(fila, 1, wx.EXPAND)
        self.no, self.si = wx.Button(self, wx.ID_NO, no), wx.Button(self, wx.ID_YES, si)
        botones = wx.BoxSizer(wx.HORIZONTAL)
        for boton in (self.no, self.si):
            boton.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(e.GetId()))
            botones.Add(boton, 0, wx.ALL, 6)
        caja.Add(botones, 0, wx.ALIGN_RIGHT | wx.ALL, 6)
        self.SetSizerAndFit(caja)
        self.SetEscapeId(wx.ID_NO)
        self.SetAffirmativeId(wx.ID_NO)
        self.no.SetDefault()
        self.no.SetFocus()
        self.CentreOnParent()
        self.Bind(wx.EVT_CHAR_HOOK, self._tecla)
        wx.CallAfter(self._presentar)

    def _presentar(self) -> None:
        if not self:
            return
        self.no.SetFocus()
        if self._voz:
            self._voz.decir(f"{self._texto} {nombre(self.no)}.")
            self._voz.seguir(self)

    def _tecla(self, evento: wx.KeyEvent) -> None:
        ahora = time.monotonic()
        if ahora < self._desde or es_repeticion(evento):
            self._desde = max(self._desde, ahora + self.PAUSA / 2)
            return
        evento.Skip()


def preguntar(padre, titulo: str, texto: str, si: str, no: str, icono: int = wx.ICON_QUESTION) -> bool:
    with Pregunta(padre, titulo, texto, si, no, icono) as dialogo:
        return dialogo.ShowModal() == wx.ID_YES


def confirmar_riesgo(padre, texto: str) -> bool:
    return preguntar(
        padre, t("riesgo_titulo"), texto,
        elegir("Enviar a la máquina", "Send to the machine"), elegir("No enviar", "Do not send"), wx.ICON_WARNING,
    )  # fmt: skip


def texto_privacidad() -> str:
    return elegir(
        "Qué se envía: una imagen de la pantalla de la máquina virtual, tal como se ve en ese momento. Puede incluir nombres, "
        "correos o contraseñas si están a la vista. No se envía nada más de tu equipo.\n\n"
        "Cuándo: solo cuando tú pides una descripción. Nunca de forma automática, y nunca con el modo privado activo.\n\n"
        "A quién: a Anthropic, la empresa que ofrece el modelo Claude, en Estados Unidos. Se usa tu propia cuenta y tu propia clave, "
        "así que se aplican las condiciones y los plazos de conservación de Anthropic: https://www.anthropic.com/legal/commercial-terms\n\n"
        "Qué guarda GuíaBox: nada. Ni las capturas ni las descripciones quedan en tu equipo. La clave se guarda en el Administrador de "
        "credenciales de Windows.\n\n"
        "Puedes retirar este permiso en Ajustes cuando quieras.",
        "What is sent: an image of the virtual machine's screen, as it looks at that moment. It may include names, email addresses or "
        "passwords if they are visible. Nothing else from your computer is sent.\n\n"
        "When: only when you ask for a description. Never automatically, and never while private mode is on.\n\n"
        "To whom: Anthropic, the company that provides the Claude model, in the United States. Your own account and key are used, so "
        "Anthropic's terms and retention periods apply: https://www.anthropic.com/legal/commercial-terms\n\n"
        "What GuíaBox keeps: nothing. Neither screenshots nor descriptions stay on your computer. The key is stored in the Windows "
        "Credential Manager.\n\n"
        "You can withdraw this permission in Settings at any time.",
    )


def ayuda_teclas() -> str:
    return elegir(
        "Estas teclas funcionan siempre y nunca se envían a la máquina.\n"
        "F12: cambiar entre modo lectura y modo control.\n"
        "Control Mayúsculas L: leer la pantalla completa.\n"
        "Control Mayúsculas U: releer lo último que cambió.\n"
        "Control Mayúsculas O: decir la opción probablemente activa.\n"
        "Control Mayúsculas E: deletrear la palabra del cursor.\n"
        "Control Mayúsculas R: repetir el último anuncio.\n"
        "Control Mayúsculas D: pedir una descripción con IA.\n"
        "Control Mayúsculas P: activar o desactivar el modo privado.\n"
        "Control Mayúsculas N: cambiar el nivel de detalle.\n"
        "Control Mayúsculas S: decir el estado de la máquina.\n"
        "Control Mayúsculas C: hacer clic en la palabra del cursor.\n"
        "Control Mayúsculas H: esta ayuda.\n"
        "\n"
        "Modo lectura: las flechas recorren la pantalla sin afectar a la máquina. F1 también abre esta ayuda.\n"
        "Modo control: el resto de las teclas va a la máquina.\n"
        "Para enviar F12, Control Alt Suprimir o la tecla Windows, usa el menú Máquina, Teclas especiales.",
        "These keys always work and are never sent to the machine.\n"
        "F12: switch between reading mode and control mode.\n"
        "Control Shift L: read the whole screen.\n"
        "Control Shift U: read again what changed last.\n"
        "Control Shift O: say the option that is probably active.\n"
        "Control Shift E: spell the word at the cursor.\n"
        "Control Shift R: repeat the last announcement.\n"
        "Control Shift D: ask for an AI description.\n"
        "Control Shift P: turn private mode on or off.\n"
        "Control Shift N: change the level of detail.\n"
        "Control Shift S: say the machine's status.\n"
        "Control Shift C: click the word at the cursor.\n"
        "Control Shift H: this help.\n"
        "\n"
        "Reading mode: the arrow keys explore the screen without affecting the machine. F1 also opens this help.\n"
        "Control mode: every other key goes to the machine.\n"
        "To send F12, Control Alt Delete or the Windows key, use the Machine menu, Special keys.",
    )


class Dialogo(wx.Dialog):
    """Base común: márgenes, autovoz y colocación."""

    def __init__(self, padre, titulo: str, autovoz) -> None:
        super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.autovoz = autovoz
        self.caja = wx.BoxSizer(wx.VERTICAL)

    def agregar(self, control, proporcion: int = 0):
        self.caja.Add(control, proporcion, wx.EXPAND | wx.ALL, 8)
        return control

    def texto_largo(self, etiqueta: str, valor: str, alto: int = 260) -> wx.TextCtrl:
        self.agregar(wx.StaticText(self, label=etiqueta))
        campo = wx.TextCtrl(self, value=valor, style=wx.TE_MULTILINE | wx.TE_READONLY, size=self.FromDIP(wx.Size(560, alto)))
        campo.SetName(etiqueta.replace("&", ""))
        return self.agregar(campo, 1)

    def fila(self, etiqueta: str, crear):
        self.agregar(wx.StaticText(self, label=etiqueta))
        control = crear()
        control.SetName(etiqueta.replace("&", ""))
        return self.agregar(control)

    def botones(self, *opciones: tuple[int, str]) -> None:
        """Con texto propio: los de wxWidgets salen en inglés."""
        fila = wx.BoxSizer(wx.HORIZONTAL)
        for numero, (id, texto) in enumerate(opciones):
            boton = wx.Button(self, id, texto)
            fila.Add(boton, 0, wx.ALL, 4)
            if numero == 0:
                boton.SetDefault()
        self.caja.Add(fila, 0, wx.ALIGN_RIGHT | wx.ALL, 4)

    def terminar(self) -> None:
        self.SetSizerAndFit(self.caja)
        self.SetMinSize(self.GetSize())
        self.CentreOnParent()
        self.autovoz.seguir(self, self.GetTitle())


class Texto(Dialogo):
    def __init__(self, padre, titulo: str, texto: str, autovoz) -> None:
        super().__init__(padre, titulo, autovoz)
        campo = self.texto_largo(titulo, texto, 360)
        self.botones((wx.ID_CLOSE, elegir("Cerrar", "Close")))
        self.SetEscapeId(wx.ID_CLOSE)
        self.terminar()
        campo.SetFocus()


class DialogoAjustes(Dialogo):
    def __init__(self, padre, ajustes: Ajustes, autovoz) -> None:
        super().__init__(padre, elegir("Ajustes", "Settings"), autovoz)
        self.ajustes = ajustes
        auto = elegir("Automático", "Automatic")
        nombres = {
            "nivel": [elegir("Guiado", "Guided"), elegir("Breve", "Brief")],
            "idioma": [elegir("El de Windows", "Same as Windows"), "Español", "English"],
            "voz": [
                elegir("NVDA y, si no está, Windows", "NVDA or, if missing, Windows"),
                elegir("Siempre la voz de Windows", "Always the Windows voice"),
            ],
            "motor_ocr": [auto, "Tesseract", elegir("El de Windows", "Windows")],
        }
        etiquetas = {
            "nivel": elegir("Nivel de &detalle:", "Level of &detail:"),
            "idioma": elegir("&Idioma (cambia al reiniciar GuíaBox):", "&Language (changes when GuíaBox restarts):"),
            "voz": elegir("&Voz:", "&Voice:"),
            "motor_ocr": elegir(
                "&Reconocimiento de texto (cambia al volver a conectar):", "Text &recognition (changes on the next connection):"
            ),
        }
        self.listas: dict[str, wx.Choice] = {}
        for campo in ("nivel", "idioma", "voz", "motor_ocr"):
            lista = self.fila(etiquetas[campo], lambda campo=campo: wx.Choice(self, choices=nombres[campo]))
            lista.SetSelection(OPCIONES[campo].index(getattr(ajustes, campo)))
            self.listas[campo] = lista
        self.velocidad = self.fila(
            elegir("Velocidad de la voz de Windows, de -10 a 10:", "Windows voice speed, from -10 to 10:"),
            lambda: wx.SpinCtrl(self, min=-10, max=10, initial=ajustes.velocidad_voz),
        )
        self.quieta = self.fila(
            elegir("Avisar si no hay cambios después de estos &segundos:", "Tell me if nothing changes after this many &seconds:"),
            lambda: wx.SpinCtrl(self, min=30, max=3600, initial=ajustes.segundos_sin_cambios),
        )
        self.registro = self.agregar(
            wx.CheckBox(self, label=elegir("&Guardar un registro de errores en este equipo", "&Keep an error log on this computer"))
        )
        self.registro.SetValue(ajustes.registro)
        self.registro.SetToolTip(str(ruta_registro()))
        self.consentimiento = self.agregar(
            wx.CheckBox(
                self,
                label=elegir(
                    "&Permitir enviar capturas a Anthropic cuando yo lo pida", "&Allow sending screenshots to Anthropic when I ask"
                ),
            )
        )
        self.consentimiento.SetValue(ajustes.consentimiento_ia)
        self.botones((wx.ID_OK, elegir("Guardar", "Save")), (wx.ID_CANCEL, elegir("Cancelar", "Cancel")))
        self.terminar()
        self.listas["nivel"].SetFocus()

    def aplicar(self) -> None:
        for campo, lista in self.listas.items():
            setattr(self.ajustes, campo, OPCIONES[campo][lista.GetSelection()])
        self.ajustes.velocidad_voz = self.velocidad.GetValue()
        self.ajustes.segundos_sin_cambios = self.quieta.GetValue()
        self.ajustes.registro = self.registro.GetValue()
        self.ajustes.consentimiento_ia = self.consentimiento.GetValue()


def pasos_clave() -> list[tuple[str, str]]:
    """Texto y página de cada paso para obtener la clave."""
    return [
        (elegir(
            "Paso 1 de 4. Qué necesitas.\n\nLa descripción con IA usa el servicio de Anthropic con una cuenta tuya. Es un servicio pagado: "
            "se carga saldo por adelantado y cada descripción cuesta una fracción de centavo de dólar. Una suscripción de Claude no incluye este uso.\n\n"
            "Si ya tienes una clave, avanza hasta el paso 4.\n\nSi no tienes cuenta, pulsa «Abrir la página», créala con tu correo y vuelve aquí.",
            "Step 1 of 4. What you need.\n\nAI descriptions use Anthropic's service with an account of yours. It is a paid service: you add credit in "
            "advance and each description costs a fraction of a US cent. A Claude subscription does not include this use.\n\n"
            "If you already have a key, go on to step 4.\n\nIf you have no account, press \"Open the page\", create one with your email and come back here.",
        ), URL_CUENTA),
        (elegir(
            "Paso 2 de 4. Cargar saldo.\n\nPulsa «Abrir la página». Está en inglés y se llama Billing, facturación. Busca el botón que permite comprar "
            "créditos y sigue las instrucciones con tu tarjeta. El monto mínimo alcanza para muchas descripciones. Puedes dejar apagada la recarga automática.",
            "Step 2 of 4. Add credit.\n\nPress \"Open the page\". It is the Billing page. Find the button to buy credits and follow the instructions with "
            "your card. The minimum amount is enough for many descriptions. You can leave automatic reload off.",
        ), URL_SALDO),
        (elegir(
            "Paso 3 de 4. Crear la clave.\n\nPulsa «Abrir la página». Se llama API keys, claves. Activa el botón Create key, escribe un nombre, por ejemplo "
            "GuiaBox, y confirma. La clave aparece una sola vez: usa el botón Copy para copiarla. Empieza con sk-ant.\n\nEs personal, como una contraseña. No la compartas.",
            "Step 3 of 4. Create the key.\n\nPress \"Open the page\". It is the API keys page. Activate the Create key button, type a name such as GuiaBox and "
            "confirm. The key is shown only once: use the Copy button to copy it. It starts with sk-ant.\n\nIt is personal, like a password. Do not share it.",
        ), URL_CLAVES),
        (elegir(
            "Paso 4 de 4. Pegar la clave.\n\nPasa con Tab al campo Clave, pégala con Control V y pulsa Guardar. GuíaBox comprueba que funcione, sin enviar "
            "ninguna captura, y la guarda en el Administrador de credenciales de Windows.",
            "Step 4 of 4. Paste the key.\n\nTab to the Key field, paste it with Control V and press Save. GuíaBox checks that it works, without sending any "
            "screenshot, and stores it in the Windows Credential Manager.",
        ), ""),
    ]  # fmt: skip


class AsistenteClave(Dialogo):
    def __init__(self, padre, autovoz, decir, comprobar=ia.comprobar_clave, guardar=secretos.guardar_clave) -> None:
        super().__init__(padre, elegir("Configurar la clave de Anthropic", "Set up the Anthropic key"), autovoz)
        self.pasos, self.numero = pasos_clave(), 0
        self._decir, self._comprobar, self._guardar = decir, comprobar, guardar
        self.texto = self.texto_largo(elegir("Instrucciones", "Instructions"), "", 220)
        self.etiqueta = self.agregar(wx.StaticText(self, label=elegir("&Clave:", "&Key:")))
        self.clave = self.agregar(wx.TextCtrl(self, style=wx.TE_PASSWORD))
        self.clave.SetName(elegir("Clave", "Key"))
        fila = wx.BoxSizer(wx.HORIZONTAL)

        def boton(texto, accion, id=wx.ID_ANY):
            b = wx.Button(self, id, texto)
            b.Bind(wx.EVT_BUTTON, accion)
            fila.Add(b, 0, wx.ALL, 4)
            return b

        self.pagina = boton(elegir("Abrir la &página", "Open the &page"), lambda e: webbrowser.open(self.pasos[self.numero][1]))
        self.atras = boton(elegir("&Atrás", "&Back"), lambda e: self.mostrar(self.numero - 1))
        self.siguiente = boton(elegir("&Siguiente", "&Next"), lambda e: self.mostrar(self.numero + 1))
        self.guardar = boton(elegir("&Guardar", "&Save"), lambda e: self.al_guardar())
        fila.Add(wx.Button(self, wx.ID_CANCEL, elegir("Cancelar", "Cancel")), 0, wx.ALL, 4)
        self.caja.Add(fila, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        self.terminar()
        self.mostrar(0)

    def mostrar(self, numero: int) -> None:
        self.numero = numero
        texto, pagina = self.pasos[numero]
        ultimo = numero == len(self.pasos) - 1
        self.texto.SetValue(texto)
        self.pagina.Show(bool(pagina))
        self.atras.Show(numero > 0)
        self.siguiente.Show(not ultimo)
        for control in (self.etiqueta, self.clave, self.guardar):
            control.Show(ultimo)
        (self.guardar if ultimo else self.siguiente).SetDefault()
        self.Layout()
        self.texto.SetInsertionPoint(0)
        self.texto.SetFocus()
        # El foco queda en el texto, pero un lector solo diría su primera línea.
        self._decir(texto, urgente=True, recordar=False)

    def al_guardar(self) -> None:
        clave = "".join(self.clave.GetValue().split())
        if not clave.isascii() or len(clave) < 20:
            self._decir(
                elegir(
                    "Eso no parece una clave completa. Cópiala y pégala de nuevo.",
                    "That does not look like a complete key. Copy and paste it again.",
                ),
                urgente=True,
            )
            self.clave.SetFocus()
            return
        self.guardar.Disable()
        self._decir(elegir("Comprobando la clave.", "Checking the key."), urgente=True)

        def trabajar():
            try:
                self._comprobar(clave)
                error = ""
            except ia.ErrorIA as fallo:
                error = fallo.clave
            except Exception:
                error = "ia_error"
            wx.CallAfter(self._comprobada, clave, error)

        threading.Thread(target=trabajar, name="clave", daemon=True).start()

    def _comprobada(self, clave: str, error: str) -> None:
        if not self:  # se cerró mientras se comprobaba
            return
        self.guardar.Enable()
        if error == "ia_clave_invalida":
            self._decir(
                elegir("Anthropic rechazó la clave. Revisa que esté completa.", "Anthropic rejected the key. Check that it is complete."),
                urgente=True,
            )
            self.clave.SetFocus()
            return
        if error and not preguntar(
            self, self.GetTitle(),
            t(error) + "\n\n" + elegir("No pude comprobar la clave. ¿Guardarla de todos modos?", "I could not check the key. Save it anyway?"),
            elegir("Guardar", "Save"), elegir("No guardar", "Do not save"),
        ):  # fmt: skip
            return
        try:
            self._guardar(clave)
        except secretos.ErrorSecretos:
            self._decir(elegir("Windows no permitió guardar la clave.", "Windows did not allow the key to be saved."), urgente=True)
            return
        self.EndModal(wx.ID_OK)
