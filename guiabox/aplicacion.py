"""La aplicación sin su ventana: une ajustes, voz, VirtualBox y sesión."""

from __future__ import annotations

from collections.abc import Callable

from . import registro, secretos
from .ajustes import Ajustes
from .canal import Servidor
from .ocr import crear_motor
from .salida import Anunciador, VozWindows
from .sesion import Sesion
from .textos import elegir, idioma, t, usar_idioma
from .virtualbox import Maquina, VirtualBox

_SIGNOS = {
    "<": ("menor que", "less than"), ">": ("mayor que", "greater than"), ".": ("punto", "dot"), ",": ("coma", "comma"),
    ":": ("dos puntos", "colon"), ";": ("punto y coma", "semicolon"), "-": ("guion", "dash"), "_": ("guion bajo", "underscore"),
    "/": ("barra", "slash"), "\\": ("barra invertida", "backslash"), "(": ("abre paréntesis", "left paren"),
    ")": ("cierra paréntesis", "right paren"), "[": ("abre corchete", "left bracket"), "]": ("cierra corchete", "right bracket"),
    "*": ("asterisco", "star"), "#": ("numeral", "number"), "@": ("arroba", "at"), "?": ("interrogación", "question mark"),
    "!": ("exclamación", "exclamation mark"), "=": ("igual", "equals"), "+": ("más", "plus"), "%": ("por ciento", "percent"),
    '"': ("comillas", "quote"), "'": ("apóstrofo", "apostrophe"), "$": ("signo pesos", "dollar"), "&": ("y comercial", "ampersand"),
    " ": ("espacio", "space"), "¿": ("abre interrogación", "inverted question mark"), "¡": ("abre exclamación", "inverted exclamation mark"),
}  # fmt: skip


def nombre_caracter(c: str) -> str:
    if c in _SIGNOS:
        return elegir(*_SIGNOS[c])
    return elegir(f"{c} mayúscula", f"capital {c}") if c.isalpha() and c.isupper() else c


def deletrear(palabra: str) -> str:
    return ", ".join(nombre_caracter(c) for c in palabra) or t("sin_palabra")


class Aplicacion:
    def __init__(self, ajustes: Ajustes, anunciador: Anunciador | None = None, vbox: VirtualBox | None = None) -> None:
        self.ajustes = ajustes
        usar_idioma(ajustes.idioma)
        self.anunciador = anunciador or Anunciador(respaldo=VozWindows(idioma(), ajustes.velocidad_voz), preferencia=ajustes.voz)
        self.vbox = vbox or VirtualBox()
        self.sesion: Sesion | None = None
        self.ventana_activa = True
        self.servidor = Servidor(self.atender)

    def decir(self, texto: str, urgente: bool = False, recordar: bool = True) -> None:
        # Desde otra ventana, GuíaBox informa pero no corta lo que la persona está leyendo.
        self.anunciador.decir(texto, urgente and self.ventana_activa, recordar)

    def conectar(self, maquina: Maquina, crear: Callable[..., Sesion] = Sesion, **avisos) -> Sesion:
        """Puede lanzar ErrorOCR si no hay ningún motor de lectura."""
        self.desconectar()
        motor = crear_motor(self.ajustes.motor_ocr)
        self.sesion = crear(self.vbox, maquina, motor, self.decir, self.ajustes, obtener_clave=secretos.leer_clave, **avisos)
        self.sesion.iniciar()
        return self.sesion

    def desconectar(self) -> None:
        sesion, self.sesion = self.sesion, None
        if sesion:
            sesion.terminar()

    def cambiar_nivel(self) -> str:
        self.ajustes.nivel = "breve" if self.ajustes.nivel == "guiado" else "guiado"
        self.guardar()
        return t(f"nivel_{self.ajustes.nivel}")

    def guardar(self) -> bool:
        try:
            self.ajustes.guardar()
            return True
        except OSError as error:
            registro.log.error("No se pudieron guardar los ajustes: %s", type(error).__name__)
            return False

    def aplicar_ajustes(self) -> None:
        usar_idioma(self.ajustes.idioma)
        self.anunciador.preferencia = self.ajustes.voz
        self.anunciador.respaldo.velocidad = self.ajustes.velocidad_voz
        try:
            registro.configurar(self.ajustes.registro)
        except OSError:
            pass

    def atender(self, orden: str) -> str:
        """Órdenes del complemento de NVDA: devuelve el texto para que lo lea NVDA."""
        if orden == "repetir":
            return self.anunciador.ultimo or t("sin_anuncio")
        if orden == "nivel":
            return self.cambiar_nivel()
        sesion = self.sesion
        if sesion is None:
            return t("no_conectado")
        return {"leer": sesion.leer_todo, "estado": sesion.texto_estado, "describir": sesion.describir}[orden]()

    def cerrar(self) -> None:
        self.desconectar()
        self.servidor.cerrar()
        self.anunciador.cerrar()
        self.vbox.cerrar()
