# GuíaBox para NVDA
# Copyright (C) 2026 GuíaBox contributors
# Licencia GPL, versión 2 o posterior. Consulte COPYING.txt.

"""Órdenes de NVDA para la aplicación GuíaBox."""

import threading

import addonHandler
import config
import core
import globalPluginHandler
import globalVars
import ui
import wx
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from logHandler import log
from scriptHandler import script

from . import canal

addonHandler.initTranslation()

# Translators: Nombre de la categoría en Gestos de entrada y en Opciones de NVDA.
CATEGORIA = _("GuíaBox")
SECCION = "guiaBox"
AVISO_ESPERA = 4000

config.conf.spec[SECCION] = {"pantallaEnVentana": "boolean(default=False)"}


class PanelGuiaBox(SettingsPanel):
	title = CATEGORIA

	def makeSettings(self, settingsSizer: wx.BoxSizer) -> None:
		ayudante = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		self.pantallaEnVentana = ayudante.addItem(
			# Translators: Casilla en las opciones de NVDA, categoría GuíaBox.
			wx.CheckBox(self, label=_("&Mostrar la pantalla de la máquina en una ventana para recorrerla")),
		)
		self.pantallaEnVentana.SetValue(config.conf[SECCION]["pantallaEnVentana"])

	def onSave(self) -> None:
		config.conf[SECCION]["pantallaEnVentana"] = self.pantallaEnVentana.GetValue()


def _desactivarEnModoSeguro(clase):
	"""En la pantalla de bloqueo y en los avisos de seguridad de Windows no se ofrece nada."""
	return globalPluginHandler.GlobalPlugin if globalVars.appArgs.secure else clase


@_desactivarEnModoSeguro
class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	scriptCategory = CATEGORIA

	def __init__(self) -> None:
		super().__init__()
		self._ocupado = False
		self._terminado = False
		NVDASettingsDialog.categoryClasses.append(PanelGuiaBox)

	def terminate(self) -> None:
		self._terminado = True
		if PanelGuiaBox in NVDASettingsDialog.categoryClasses:
			NVDASettingsDialog.categoryClasses.remove(PanelGuiaBox)
		super().terminate()

	def _pedir(self, orden: str) -> None:
		"""Consulta a GuíaBox en un hilo aparte, para no detener nunca a NVDA."""
		if self._ocupado:
			# Translators: Aviso cuando GuíaBox tarda en contestar.
			ui.message(_("GuíaBox todavía no responde"))
			return
		self._ocupado = True
		espera = core.callLater(AVISO_ESPERA, self._avisarEspera)

		def trabajar() -> None:
			try:
				texto = canal.pedir(orden)
			except canal.GuiaBoxCerrado:
				# Translators: Aviso cuando se usa una orden y la aplicación GuíaBox no está en marcha.
				texto = _("GuíaBox no está abierto. Abra la aplicación e intente de nuevo")
			except canal.VersionDistinta:
				# Translators: Aviso cuando la aplicación y el complemento no se entienden.
				texto = _("Esta versión del complemento no es compatible con su GuíaBox. Actualice ambos")
			except Exception:
				log.debugWarning("GuíaBox no contestó", exc_info=True)
				# Translators: Aviso cuando falla la comunicación con GuíaBox.
				texto = _("No pude comunicarme con GuíaBox")
			wx.CallAfter(self._recibir, orden, texto, espera)

		threading.Thread(target=trabajar, name="guiaBox", daemon=True).start()

	def _avisarEspera(self) -> None:
		if self._ocupado and not self._terminado:
			ui.message(_("GuíaBox todavía no responde"))

	def _recibir(self, orden: str, texto: str, espera) -> None:
		espera.Stop()
		self._ocupado = False
		if self._terminado:
			return
		if orden == "leer" and config.conf[SECCION]["pantallaEnVentana"]:
			# Translators: Título de la ventana con el texto de la máquina virtual.
			ui.browseableMessage(texto, title=_("Pantalla de la máquina"))
		else:
			ui.message(texto)

	@script(
		# Translators: Descripción de una orden en Gestos de entrada.
		description=_("Lee la pantalla de la máquina virtual"),
		speakOnDemand=True,
	)
	def script_leerPantalla(self, gesture) -> None:
		self._pedir("leer")

	@script(
		# Translators: Descripción de una orden en Gestos de entrada.
		description=_("Repite el último anuncio de GuíaBox"),
		speakOnDemand=True,
	)
	def script_repetirAnuncio(self, gesture) -> None:
		self._pedir("repetir")

	@script(
		# Translators: Descripción de una orden en Gestos de entrada.
		description=_("Cambia el nivel de detalle de GuíaBox entre guiado y breve"),
		speakOnDemand=True,
	)
	def script_cambiarNivel(self, gesture) -> None:
		self._pedir("nivel")

	@script(
		# Translators: Descripción de una orden en Gestos de entrada.
		description=_("Pide una descripción con IA de la pantalla de la máquina virtual"),
		speakOnDemand=True,
	)
	def script_describirPantalla(self, gesture) -> None:
		self._pedir("describir")

	@script(
		# Translators: Descripción de una orden en Gestos de entrada.
		description=_("Dice el estado de la máquina virtual"),
		speakOnDemand=True,
	)
	def script_decirEstado(self, gesture) -> None:
		self._pedir("estado")
