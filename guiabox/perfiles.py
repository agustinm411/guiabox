"""Conocimiento sobre instaladores concretos: cómo reconocerlos y qué explicar en cada paso."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Paso:
    patron: str
    es: str
    en: str


@dataclass(frozen=True)
class Perfil:
    nombre: str
    patron: str
    voz_es: str = ""
    voz_en: str = ""
    teclas_es: str = ""
    teclas_en: str = ""
    pasos: tuple[Paso, ...] = ()

    def paso(self, titulo: str, texto: str) -> Paso | None:
        for donde in (titulo, texto):
            for paso in self.pasos:
                if re.search(paso.patron, donde, re.I):
                    return paso
        return None


DEBIAN_ARRANQUE = Perfil(
    "Debian, menú de arranque",
    r"debian gnu/linux installer|installer menu|install with speech synthesis",
    "Este instalador tiene voz propia: en este menú pulsa S y luego Intro. La máquina necesita audio.",
    "This installer has its own speech: in this menu press S and then Enter. The machine needs audio.",
    "Flechas arriba y abajo para elegir, Intro para aceptar. Para instalar en modo texto elige Install, no Graphical install.",
    "Up and down arrows to choose, Enter to accept. For a text mode installation choose Install, not Graphical install.",
)

DEBIAN = Perfil(
    "Debian, modo texto",
    r"<tab>.*(<espacio>|<space>)|instalador de debian|debian installer",
    teclas_es="Flechas para recorrer la lista, Tab para pasar a los botones, Espacio para marcar, Intro para aceptar.",
    teclas_en="Arrows to move in the list, Tab to reach the buttons, Space to check, Enter to accept.",
    pasos=(
        Paso(
            r"select a language|escoja el idioma",
            "Elige el idioma. Escribir la primera letra salta en la lista. Después vienen el país y el teclado.",
            "Choose the language. Typing a first letter jumps in the list. Country and keyboard come next.",
        ),
        Paso(
            r"seleccione su ubicaci[oó]n|select your location",
            "Elige tu país. Después viene el teclado.",
            "Choose your country. The keyboard comes next.",
        ),
        Paso(
            r"configure el teclado|configure the keyboard",
            "Elige la distribución del teclado. Después se cargan componentes, sin que tengas que hacer nada.",
            "Choose the keyboard layout. Components load next, with nothing for you to do.",
        ),
        Paso(
            r"nombre de (la )?m[aá]quina|hostname",
            "Escribe un nombre para el equipo y pulsa Intro. Puedes dejar el sugerido.",
            "Type a name for the computer and press Enter. You can keep the suggested one.",
        ),
        Paso(
            r"nombre de dominio|domain name",
            "En una casa puedes dejarlo vacío y pulsar Intro.",
            "At home you can leave it empty and press Enter.",
        ),
        Paso(
            r"clave del superusuario|root password",
            "Es la contraseña de administración. Si la dejas vacía, tu usuario podrá administrar con sudo.",
            "This is the administration password. If you leave it empty, your user will be able to administer with sudo.",
        ),
        Paso(r"vuelva a introducir|re-enter password", "Repite la misma contraseña.", "Type the same password again."),
        Paso(
            r"nombre completo|full name",
            "Escribe tu nombre. Después vienen el nombre de usuario y su contraseña.",
            "Type your name. The user name and its password come next.",
        ),
        Paso(
            r"nombre de usuario para la cuenta|username for your account",
            "Un nombre corto, en minúsculas y sin espacios.",
            "A short name, in lowercase and without spaces.",
        ),
        Paso(
            r"zona horaria|time zone|configurar el reloj",
            "Elige tu zona horaria. Después viene la preparación del disco, que es el paso delicado.",
            "Choose your time zone. Disk preparation comes next; it is the delicate step.",
        ),
        Paso(
            r"desea escribir los cambios|write the changes",
            "Este es el paso que borra el disco de la máquina virtual. La respuesta inicial es No.",
            "This is the step that erases the virtual machine's disk. The initial answer is No.",
        ),
        Paso(
            r"m[eé]todo de particionado|partitioning method",
            "«Guiado, utilizar todo el disco» es lo más simple para una máquina nueva. Todavía no se borra nada.",
            '"Guided, use entire disk" is the simplest for a new machine. Nothing is erased yet.',
        ),
        Paso(
            r"elija disco a particionar|select disk to partition",
            "Elige el disco donde instalar. Todavía no se borra nada.",
            "Choose the disk to install to. Nothing is erased yet.",
        ),
        Paso(
            r"esquema de particionado|partitioning scheme",
            "«Todos los ficheros en una partición» es lo recomendado para empezar.",
            '"All files in one partition" is recommended for new users.',
        ),
        Paso(
            r"finalizar el particionado|finish partitioning",
            "Este es el resumen. «Finalizar el particionado» lleva a una última confirmación.",
            'This is the summary. "Finish partitioning" leads to a final confirmation.',
        ),
        Paso(
            r"instalando el sistema base|installing the base system",
            "Se copian los archivos. Puede tardar varios minutos.",
            "Files are being copied. It may take several minutes.",
        ),
        Paso(
            r"r[eé]plica|mirror",
            "Elige de dónde descargar los programas. deb.debian.org sirve en cualquier país.",
            "Choose where to download software from. deb.debian.org works in any country.",
        ),
        Paso(r"proxy", "Si no sabes qué es, déjalo vacío y pulsa Intro.", "If you do not know what it is, leave it empty and press Enter."),
        Paso(
            r"selecci[oó]n de programas|software selection",
            "Espacio marca o desmarca cada conjunto. Intro continúa.",
            "Space checks or unchecks each set. Enter continues.",
        ),
        Paso(
            r"cargador de arranque|boot loader",
            "GRUB permite que el sistema arranque. En una máquina con un solo sistema, elige Sí y luego el disco.",
            "GRUB lets the system start. In a machine with a single system, choose Yes and then the disk.",
        ),
        Paso(
            r"instalaci[oó]n completada|installation complete",
            "La instalación terminó. Intro reinicia la máquina.",
            "The installation finished. Enter restarts the machine.",
        ),
    ),
)

WINDOWS = Perfil(
    "Windows 11",
    r"windows 11|(instalar|install|instalaci[oó]n de) windows|programa de instalaci[oó]n de windows|windows setup",
    "Este instalador tiene voz propia, el Narrador. Se activa con Control, Windows e Intro, desde el menú Máquina, Teclas especiales. La máquina necesita audio.",
    "This installer has its own speech, Narrator. Turn it on with Control, Windows and Enter, from the Machine menu, Special keys. The machine needs audio.",
    "Tab para pasar entre controles, flechas para elegir, Espacio para marcar, Intro para aceptar.",
    "Tab to move between controls, arrows to choose, Space to check, Enter to accept.",
    pasos=(
        Paso(
            r"configuraci[oó]n de idioma|language settings",
            "Elige el idioma y sigue con el botón Siguiente. Después viene el teclado.",
            "Choose the language and go on with the Next button. The keyboard comes next.",
        ),
        Paso(
            r"configuraci[oó]n del teclado|keyboard settings",
            "Elige la distribución del teclado y sigue con Siguiente.",
            "Choose the keyboard layout and go on with Next.",
        ),
        Paso(
            r"opci[oó]n de (instalaci[oó]n|configuraci[oó]n)|select setup option",
            "Elige instalar Windows 11. La casilla confirma que se eliminará todo en el disco que escojas.",
            "Choose to install Windows 11. The checkbox confirms that everything on the chosen disk will be deleted.",
        ),
        Paso(
            r"clave (de|del) producto|product key",
            "Si no tienes la clave a mano, elige «No tengo clave de producto».",
            'If you do not have the key at hand, choose "I don\'t have a product key".',
        ),
        Paso(
            r"seleccionar (la )?imagen|select image|sistema operativo que",
            "Elige la edición de Windows, según tu licencia.",
            "Choose the Windows edition, according to your licence.",
        ),
        Paso(
            r"t[eé]rminos de licencia|license terms",
            "Lee los términos y elige Aceptar para seguir.",
            "Read the terms and choose Accept to go on.",
        ),
        Paso(
            r"ubicaci[oó]n para instalar|location to install|d[oó]nde quieres instalar",
            "Elige el disco. En una máquina nueva hay un solo espacio sin asignar.",
            "Choose the disk. A new machine has a single unallocated space.",
        ),
        Paso(
            r"listo para instalar|ready to install",
            "Es el último paso antes de copiar Windows. Desde aquí se modifica el disco.",
            "This is the last step before copying Windows. The disk is modified from here on.",
        ),
        Paso(
            r"instalando windows|installing windows",
            "Se copia Windows. Tarda varios minutos y la máquina se reinicia sola.",
            "Windows is being copied. It takes several minutes and the machine restarts by itself.",
        ),
        Paso(r"pa[ií]s o (la )?regi[oó]n|country or region", "Elige tu país y sigue con Sí.", "Choose your country and go on with Yes."),
    ),
)

UBUNTU = Perfil(
    "Ubuntu",
    r"\bubuntu\b",
    "Este instalador tiene un lector de pantalla propio, Orca. Se activa con Alt, Windows y S. La máquina necesita audio.",
    "This installer has its own screen reader, Orca. Turn it on with Alt, Windows and S. The machine needs audio.",
)

PERFILES = (DEBIAN_ARRANQUE, DEBIAN, WINDOWS, UBUNTU)


def reconocer(texto: str, actual: Perfil | None = None) -> Perfil | None:
    """El perfil que corresponde al texto; si nada coincide, se mantiene el actual."""
    for perfil in PERFILES:
        if re.search(perfil.patron, texto, re.I):
            return perfil
    return actual


ARRANQUE = re.compile(
    r"oracle (vm )?virtualbox bios|press f12 to select boot device|no bootable medium|booting from|"
    r"press any key to boot|presione cualquier tecla para|gnu grub|isolinux",
    re.I,
)
CONTRASENA = re.compile(r"contrase[ñn]a|\bclave del superusuario\b|\bpassword\b|\bpasscode\b", re.I)
