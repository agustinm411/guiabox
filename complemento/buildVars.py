# Datos del complemento. La compilación viene de la plantilla oficial de NV Access:
# https://github.com/nvaccess/AddonTemplate

from site_scons.site_tools.NVDATool.typings import AddonInfo, BrailleTables, SpeechDictionaries, SymbolDictionaries
from site_scons.site_tools.NVDATool.utils import _

addon_info = AddonInfo(
	addon_name="guiaBox",
	# Translators: Summary/title for this add-on
	# to be shown on installation and add-on information found in add-on store
	addon_summary=_("GuíaBox: pantallas de VirtualBox"),
	# Translators: Long description to be shown for this add-on on add-on information from add-on store
	addon_description=_("""Maneja GuíaBox desde cualquier ventana con gestos de NVDA.
GuíaBox lee en voz alta la pantalla de una máquina virtual de VirtualBox. Este complemento necesita que la aplicación GuíaBox esté abierta."""),
	addon_version="0.1.0",
	# Translators: what's new content for the add-on version to be shown in the add-on store
	addon_changelog=_("""Primera versión."""),
	addon_author="GuíaBox contributors",
	addon_url="https://github.com/agustinm411/guiabox",
	addon_sourceURL="https://github.com/agustinm411/guiabox",
	addon_docFileName="readme.html",
	addon_minimumNVDAVersion="2026.1",
	addon_lastTestedNVDAVersion="2026.3",
	addon_updateChannel=None,
	addon_license="GPL v2",
	addon_licenseURL="https://www.gnu.org/licenses/old-licenses/gpl-2.0.html",
)

pythonSources: list[str] = ["addon/globalPlugins/guiaBox/*.py"]
i18nSources: list[str] = pythonSources + ["buildVars.py"]
excludedFiles: list[str] = []
baseLanguage: str = "es"
markdownExtensions: list[str] = ["markdown.extensions.tables"]
brailleTables: BrailleTables = {}
symbolDictionaries: SymbolDictionaries = {}
speechDictionaries: SpeechDictionaries = {}
