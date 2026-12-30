"""Control de VirtualBox con su programa VBoxManage, sin enlazar ni copiar su código."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from PIL import Image

from .teclas import Tecla, soltar_todo

SERIE_PROBADA = (7, 2)
ENCENDIDA = {"running", "paused", "gurumeditation", "livesnapshotting", "onlinesnapshotting"}
EN_TRANSITO = {"starting", "stopping", "saving", "restoring"}


class ErrorVirtualBox(Exception):
    """Falló una orden de VirtualBox. `clave` identifica el mensaje para la persona."""

    def __init__(self, clave: str, detalle: str = "") -> None:
        super().__init__(f"{clave}: {detalle}" if detalle else clave)
        self.clave = clave
        self.detalle = detalle


@dataclass(frozen=True)
class Maquina:
    nombre: str
    uuid: str
    estado: str = "poweroff"

    @property
    def encendida(self) -> bool:
        return self.estado in ENCENDIDA


@dataclass(frozen=True)
class Detalles:
    estado: str
    cambio_estado: str = ""
    discos_fisicos: tuple[str, ...] = ()
    carpetas: tuple[str, ...] = ()
    audio: bool = False


def _sin_ventana() -> dict:
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def _ejecutar(orden: list[str], espera: float) -> subprocess.CompletedProcess:
    return subprocess.run(
        orden, capture_output=True, encoding="utf-8", errors="replace", timeout=espera, stdin=subprocess.DEVNULL, **_sin_ventana()
    )


def buscar_vboxmanage() -> str | None:
    for variable in ("VBOX_MSI_INSTALL_PATH", "VBOX_INSTALL_PATH"):
        if carpeta := os.environ.get(variable):
            ruta = Path(carpeta) / "VBoxManage.exe"
            if ruta.is_file():
                return str(ruta)
    if sys.platform == "win32":
        ruta = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Oracle" / "VirtualBox" / "VBoxManage.exe"
        if ruta.is_file():
            return str(ruta)
    return shutil.which("VBoxManage")


def _quitar_comillas(valor: str) -> str:
    valor = valor.strip()
    if len(valor) >= 2 and valor[0] == valor[-1] == '"':
        return re.sub(r"\\(.)", r"\1", valor[1:-1])
    return valor


def leer_propiedades(salida: str) -> dict[str, str]:
    """Interpreta la salida de `showvminfo --machinereadable`."""
    datos: dict[str, str] = {}
    for linea in salida.splitlines():
        m = re.match(r'^("(?:[^"\\]|\\.)*"|[^=]+)=(.*)$', linea)
        if m:
            datos[_quitar_comillas(m[1])] = _quitar_comillas(m[2])
    return datos


def disco_fisico(ruta: str) -> bool:
    """Reconoce un VMDK que apunta a un disco real en vez de a un archivo."""
    if not ruta.lower().endswith(".vmdk"):
        return False
    try:
        with open(ruta, "rb") as archivo:
            cabecera = archivo.read(4096).decode("latin-1")
    except OSError:
        return False
    if re.search(r'createType\s*=\s*"(fullDevice|partitionedDevice)"', cabecera):
        return True
    return bool(re.search(r"PhysicalDrive\d|\"/dev/", cabecera))


class VirtualBox:
    def __init__(self, ruta: str | None = None, ejecutar: Callable = _ejecutar) -> None:
        self.ruta = ruta or buscar_vboxmanage()
        self._ejecutar = ejecutar
        self._carpeta = tempfile.TemporaryDirectory(prefix="guiabox-", ignore_cleanup_errors=True)

    def cerrar(self) -> None:
        self._carpeta.cleanup()

    def _orden(self, *partes: str, espera: float = 20) -> str:
        if not self.ruta:
            raise ErrorVirtualBox("vbox_no_instalado")
        try:
            resultado = self._ejecutar([self.ruta, *partes], espera)
        except FileNotFoundError as error:
            raise ErrorVirtualBox("vbox_no_instalado") from error
        except subprocess.TimeoutExpired as error:
            raise ErrorVirtualBox("vbox_no_responde") from error
        except OSError as error:
            raise ErrorVirtualBox("vbox_error", str(error)) from error
        if resultado.returncode != 0:
            detalle = (resultado.stderr or resultado.stdout or "").strip()
            if "VBOX_E_OBJECT_NOT_FOUND" in detalle:
                raise ErrorVirtualBox("vm_no_existe", detalle)
            if re.search(r"not (currently )?running|Guest not running|VBOX_E_INVALID_VM_STATE", detalle, re.I):
                raise ErrorVirtualBox("vm_apagada", detalle)
            raise ErrorVirtualBox("vbox_error", detalle.splitlines()[0] if detalle else "")
        return resultado.stdout

    def version(self) -> str:
        return self._orden("--version").strip().splitlines()[-1]

    @staticmethod
    def version_probada(version: str) -> bool:
        m = re.match(r"(\d+)\.(\d+)", version)
        return bool(m) and (int(m[1]), int(m[2])) == SERIE_PROBADA

    def listar(self) -> list[Maquina]:
        patron = re.compile(r'^"(.*)" \{([0-9a-fA-F-]{36})\}$')
        maquinas = []
        for linea in self._orden("list", "vms").splitlines():
            if m := patron.match(linea.strip()):
                try:
                    estado = self.detalles(m[2]).estado
                except ErrorVirtualBox:
                    estado = "inaccessible"
                maquinas.append(Maquina(m[1], m[2], estado))
        return sorted(maquinas, key=lambda v: v.nombre.lower())

    def detalles(self, uuid: str) -> Detalles:
        datos = leer_propiedades(self._orden("showvminfo", uuid, "--machinereadable"))
        discos = tuple(v for k, v in datos.items() if re.search(r"-\d+-\d+$", k) and "ImageUUID" not in k and disco_fisico(v))
        carpetas = tuple(v for k, v in datos.items() if k.startswith("SharedFolderPath"))
        audio = datos.get("audio", "none") != "none" and datos.get("audio_out", "on") != "off"
        return Detalles(datos.get("VMState", "unknown"), datos.get("VMStateChangeTime", ""), discos, carpetas, audio)

    def estado(self, uuid: str) -> str:
        return self.detalles(uuid).estado

    def encender(self, uuid: str) -> None:
        """Sin ventana propia: así nadie le quita el foco ni el teclado a GuíaBox."""
        self._orden("startvm", uuid, "--type", "headless", espera=90)

    def boton_encendido(self, uuid: str) -> None:
        self._orden("controlvm", uuid, "acpipowerbutton")

    def cortar(self, uuid: str) -> None:
        self._orden("controlvm", uuid, "poweroff")

    def reanudar(self, uuid: str) -> None:
        self._orden("controlvm", uuid, "resume")

    def capturar(self, uuid: str) -> Image.Image:
        """Captura el video de la VM; no depende de que su ventana esté visible."""
        ruta = Path(self._carpeta.name) / f"{uuid4().hex}.png"  # dos sesiones nunca comparten archivo
        try:
            self._orden("controlvm", uuid, "screenshotpng", str(ruta))
            with Image.open(ruta) as imagen:
                return imagen.convert("RGB")
        except OSError as error:
            raise ErrorVirtualBox("sin_imagen", str(error)) from error
        finally:
            ruta.unlink(missing_ok=True)

    def enviar(self, uuid: str, *teclas: Tecla) -> None:
        self._orden("controlvm", uuid, "keyboardputscancode", *(c for tecla in teclas for c in tecla.scancodes()))

    def soltar_teclas(self, uuid: str) -> None:
        self._orden("controlvm", uuid, "keyboardputscancode", *soltar_todo())

    def texto_vga(self, uuid: str) -> str:
        return self._orden("debugvm", uuid, "info", "vgatext", "screen", espera=5)

    def estado_vga(self, uuid: str) -> str:
        return self._orden("debugvm", uuid, "info", "vga", espera=5)
