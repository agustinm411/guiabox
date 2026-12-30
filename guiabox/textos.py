"""Mensajes para la persona, en español de Chile y en inglés."""

from __future__ import annotations

import locale
import sys

_ES = {
    # conexión
    "vbox_no_instalado": "No encontré VirtualBox. Instálalo desde virtualbox.org y vuelve a pulsar Actualizar.",
    "vbox_no_probada": "VirtualBox {version} no es una versión probada con GuíaBox. Se probó con la serie 7.2. Puedes continuar, pero algo podría fallar.",
    "vbox_no_responde": "VirtualBox no responde.",
    "vbox_error": "VirtualBox informó un error.",
    "vm_no_existe": "Esa máquina ya no existe.",
    "vm_apagada": "La máquina está apagada.",
    "sin_imagen": "No pude capturar la pantalla de la máquina.",
    "sin_ocr": "No hay un motor de lectura de texto disponible. Reinstala GuíaBox o instala el idioma español en Windows.",
    "iniciando": "Encendiendo {nombre}.",
    "iniciada": "Máquina iniciada, esperando pantalla.",
    "conectada": "Conectado a {nombre}.",
    "desconectada": "Desconectado de {nombre}.",
    "apagada": "La máquina se apagó.",
    "pausada": "La máquina está en pausa.",
    "reanudada": "La máquina continúa.",
    "error_fatal": "La máquina se detuvo por un error grave de VirtualBox.",
    "reinicio": "La máquina parece haberse reiniciado.",
    "resolucion": "Cambió la resolución de la pantalla.",
    "sin_cambios": "La pantalla lleva {minutos} sin cambios.",
    "un_minuto": "1 minuto",
    "minutos": "{n} minutos",
    "disco_fisico": "Atención: esta máquina tiene conectado un disco físico de tu equipo. Lo que se borre ahí se borra de verdad.",
    "carpeta_compartida": "Atención: esta máquina tiene acceso a una carpeta de tu equipo: {carpetas}.",
    # lectura
    "pantalla_nueva": "Pantalla nueva: {titulo}.",
    "opciones": "Botones: {opciones}.",
    "activo": "Probablemente activo: {texto}.",
    "activo_marcado": "Probablemente activo: {texto}, marcado.",
    "activo_desmarcado": "Probablemente activo: {texto}, sin marcar.",
    "activo_desconocido": "No puedo deducir qué opción está activa.",
    "avance": "{n} por ciento.",
    "sin_texto": "No reconozco texto en la pantalla.",
    "sin_texto_ia": "No reconozco texto en la pantalla. Puedes pedir una descripción con Control, Mayúsculas y D.",
    "pantalla_vacia": "La pantalla está vacía.",
    "lineas_mas": "Hay {n} líneas más. Control, Mayúsculas y L lee todo.",
    "sin_zona": "Todavía no hay cambios que releer.",
    "sin_anuncio": "Todavía no hay anuncios que repetir.",
    "tecla_sin_efecto": "Sin cambios visibles.",
    "sin_palabra": "No hay una palabra en el cursor.",
    "leyendo_error": "No pude leer la pantalla. Lo sigo intentando.",
    "no_conectado": "No hay una máquina conectada.",
    # modos
    "modo_control": "Modo control. Las teclas van a la máquina. F12 vuelve a la lectura.",
    "modo_control_breve": "Modo control.",
    "modo_lectura": "Modo lectura. Las flechas recorren la pantalla sin afectar a la máquina.",
    "modo_lectura_breve": "Modo lectura.",
    "privado_si": "Modo privado activado. No anunciaré lo que escribas ni se enviarán capturas.",
    "privado_no": "Modo privado desactivado.",
    "nivel_guiado": "Detalle guiado.",
    "nivel_breve": "Detalle breve.",
    "sugerir_control": "Pulsa F12 para controlar la máquina.",
    "sugerir_privado": "Esta pantalla pide una contraseña. Control, Mayúsculas y P activa el modo privado.",
    "tecla_no_enviada": "No pude enviar la tecla.",
    # riesgo
    "riesgo": "Atención: en esta pantalla podría borrar datos.",
    "riesgo_titulo": "Confirmar acción de riesgo",
    "riesgo_pregunta": "Esta acción podría borrar datos de la máquina virtual.\n\nLa pantalla dice:\n{texto}\n\n{activo}\n\n¿Enviar {tecla} a la máquina?",
    "riesgo_ilegible": "No pude leer la pantalla, así que no sé si esta acción es segura.\n\n¿Enviar {tecla} a la máquina?",
    "riesgo_cancelado": "No envié la tecla.",
    "riesgo_cambio": "La pantalla cambió mientras confirmabas. No envié la tecla. Revisa la pantalla.",
    "riesgo_sin_efecto": "La tecla anterior todavía no cambió la pantalla. Si la máquina está lenta, otra podría confirmar una pantalla que aún no leíste.\n\n¿Enviar {tecla} a la máquina?",
    "riesgo_inestable": "La pantalla no deja de cambiar, así que no sé si esta acción es segura.\n\n¿Enviar {tecla} a la máquina?",
    "clic_cambio": "La pantalla cambió y ese texto ya no está en el mismo lugar. No hice clic.",
    "campo_privado": "Campo de texto.",
    "la_tecla": "la tecla {tecla}",
    "un_clic": "un clic",
    # clic
    "clic_hecho": "Clic en {texto}.",
    "clic_sin_texto": "No hay texto en esta línea para hacer clic.",
    "clic_no_disponible": "No pude hacer clic en la máquina.",
    "clic_sin_tableta": "Para hacer clic, la máquina debe usar el dispositivo apuntador «Tableta USB». Se cambia en la configuración del sistema de la máquina, con ella apagada.",
    # estado
    "estado": "{nombre}: {estado}. {modo} {detalle}",
    "estado_running": "encendida",
    "estado_paused": "en pausa",
    "estado_poweroff": "apagada",
    "estado_saved": "guardada",
    "estado_aborted": "interrumpida",
    "estado_otro": "en estado {estado}",
    "estado_inaccessible": "no accesible",
    # IA
    "ia_pidiendo": "Pidiendo la descripción. Puedes seguir leyendo.",
    "ia_respuesta": "Descripción de IA, puede contener errores: {texto}",
    "ia_ocupada": "Ya hay una descripción en curso.",
    "ia_privado": "El modo privado está activo: no se envía ninguna captura.",
    "ia_sin_clave": "Falta la clave de Anthropic. Se configura en el menú Inteligencia artificial.",
    "ia_sin_consentimiento": "Falta tu consentimiento para enviar capturas. Pide la descripción desde la ventana de GuíaBox.",
    "ia_sin_internet": "No pude conectar con Anthropic. Revisa la conexión a internet.",
    "ia_clave_invalida": "Anthropic rechazó la clave. Revísala en el menú Inteligencia artificial.",
    "ia_limite": "Se alcanzó el límite de uso de tu cuenta de Anthropic. Espera un momento.",
    "ia_saldo": "Tu cuenta de Anthropic no tiene saldo disponible.",
    "ia_tarde": "La descripción tardó demasiado y se canceló.",
    "ia_rechazo": "El servicio de IA no quiso describir esta pantalla.",
    "ia_error": "El servicio de IA falló. Intenta de nuevo más tarde.",
    "ia_vacia": "La IA no entregó una descripción.",
    # canal
    "orden_desconocida": "GuíaBox no reconoce esa orden.",
}

_EN = {
    "vbox_no_instalado": "VirtualBox was not found. Install it from virtualbox.org and press Refresh again.",
    "vbox_no_probada": "VirtualBox {version} has not been tested with GuíaBox. It was tested with the 7.2 series. You can continue, but something might fail.",
    "vbox_no_responde": "VirtualBox is not responding.",
    "vbox_error": "VirtualBox reported an error.",
    "vm_no_existe": "That machine no longer exists.",
    "vm_apagada": "The machine is powered off.",
    "sin_imagen": "I could not capture the machine's screen.",
    "sin_ocr": "No text recognition engine is available. Reinstall GuíaBox or add a Windows language with text recognition.",
    "iniciando": "Starting {nombre}.",
    "iniciada": "Machine started, waiting for the screen.",
    "conectada": "Connected to {nombre}.",
    "desconectada": "Disconnected from {nombre}.",
    "apagada": "The machine powered off.",
    "pausada": "The machine is paused.",
    "reanudada": "The machine is running again.",
    "error_fatal": "The machine stopped because of a serious VirtualBox error.",
    "reinicio": "The machine seems to have restarted.",
    "resolucion": "The screen resolution changed.",
    "sin_cambios": "The screen has not changed for {minutos}.",
    "un_minuto": "1 minute",
    "minutos": "{n} minutes",
    "disco_fisico": "Warning: this machine is connected to a physical disk of your computer. Anything erased there is really erased.",
    "carpeta_compartida": "Warning: this machine can access a folder on your computer: {carpetas}.",
    "pantalla_nueva": "New screen: {titulo}.",
    "opciones": "Buttons: {opciones}.",
    "activo": "Probably active: {texto}.",
    "activo_marcado": "Probably active: {texto}, checked.",
    "activo_desmarcado": "Probably active: {texto}, not checked.",
    "activo_desconocido": "I cannot tell which option is active.",
    "avance": "{n} percent.",
    "sin_texto": "I do not recognise any text on the screen.",
    "sin_texto_ia": "I do not recognise any text on the screen. Control, Shift and D asks for a description.",
    "pantalla_vacia": "The screen is empty.",
    "lineas_mas": "{n} more lines. Control, Shift and L reads everything.",
    "sin_zona": "There are no changes to read again yet.",
    "sin_anuncio": "There are no announcements to repeat yet.",
    "tecla_sin_efecto": "No visible change.",
    "sin_palabra": "There is no word at the cursor.",
    "leyendo_error": "I could not read the screen. I will keep trying.",
    "no_conectado": "No machine is connected.",
    "modo_control": "Control mode. Keys go to the machine. F12 returns to reading.",
    "modo_control_breve": "Control mode.",
    "modo_lectura": "Reading mode. The arrow keys explore the screen without affecting the machine.",
    "modo_lectura_breve": "Reading mode.",
    "privado_si": "Private mode on. I will not announce what you type and no screenshots will be sent.",
    "privado_no": "Private mode off.",
    "nivel_guiado": "Guided detail.",
    "nivel_breve": "Brief detail.",
    "sugerir_control": "Press F12 to control the machine.",
    "sugerir_privado": "This screen asks for a password. Control, Shift and P turns on private mode.",
    "tecla_no_enviada": "I could not send the key.",
    "riesgo": "Warning: this screen could erase data.",
    "riesgo_titulo": "Confirm risky action",
    "riesgo_pregunta": "This action could erase data in the virtual machine.\n\nThe screen says:\n{texto}\n\n{activo}\n\nSend {tecla} to the machine?",
    "riesgo_ilegible": "I could not read the screen, so I do not know whether this action is safe.\n\nSend {tecla} to the machine?",
    "riesgo_cancelado": "The key was not sent.",
    "riesgo_cambio": "The screen changed while you were confirming. The key was not sent. Check the screen.",
    "riesgo_sin_efecto": "The previous key has not changed the screen yet. If the machine is slow, another one could confirm a screen you have not read.\n\nSend {tecla} to the machine?",
    "riesgo_inestable": "The screen keeps changing, so I do not know whether this action is safe.\n\nSend {tecla} to the machine?",
    "clic_cambio": "The screen changed and that text is no longer in the same place. I did not click.",
    "campo_privado": "Text field.",
    "la_tecla": "the {tecla} key",
    "un_clic": "a click",
    "clic_hecho": "Clicked {texto}.",
    "clic_sin_texto": "There is no text on this line to click.",
    "clic_no_disponible": "I could not click in the machine.",
    "clic_sin_tableta": 'To click, the machine must use the "USB Tablet" pointing device. Change it in the machine\'s system settings while it is powered off.',
    "estado": "{nombre}: {estado}. {modo} {detalle}",
    "estado_running": "running",
    "estado_paused": "paused",
    "estado_poweroff": "powered off",
    "estado_saved": "saved",
    "estado_aborted": "aborted",
    "estado_otro": "in state {estado}",
    "estado_inaccessible": "not accessible",
    "ia_pidiendo": "Asking for the description. You can keep reading.",
    "ia_respuesta": "AI description, it may contain mistakes: {texto}",
    "ia_ocupada": "A description is already in progress.",
    "ia_privado": "Private mode is on: no screenshots are sent.",
    "ia_sin_clave": "The Anthropic key is missing. Set it up in the Artificial intelligence menu.",
    "ia_sin_consentimiento": "Your consent to send screenshots is missing. Ask for the description from the GuíaBox window.",
    "ia_sin_internet": "I could not connect to Anthropic. Check your internet connection.",
    "ia_clave_invalida": "Anthropic rejected the key. Check it in the Artificial intelligence menu.",
    "ia_limite": "Your Anthropic account reached its usage limit. Wait a moment.",
    "ia_saldo": "Your Anthropic account has no available credit.",
    "ia_tarde": "The description took too long and was cancelled.",
    "ia_rechazo": "The AI service declined to describe this screen.",
    "ia_error": "The AI service failed. Try again later.",
    "ia_vacia": "The AI did not return a description.",
    "orden_desconocida": "GuíaBox does not recognise that command.",
}

CATALOGOS = {"es": _ES, "en": _EN}
_actual = "es"


def idioma_del_sistema() -> str:
    codigo = ""
    if sys.platform == "win32":
        import ctypes

        codigo = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
    codigo = codigo or locale.getlocale()[0] or "es"
    return "en" if codigo.lower().startswith("en") else "es"


def usar_idioma(codigo: str) -> str:
    global _actual
    _actual = codigo if codigo in CATALOGOS else idioma_del_sistema()
    return _actual


def idioma() -> str:
    return _actual


def t(clave: str, **datos) -> str:
    return CATALOGOS[_actual][clave].format(**datos)


def elegir(es: str, en: str) -> str:
    """Para textos de la interfaz que se usan una sola vez."""
    return en if _actual == "en" else es
