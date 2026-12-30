"""VirtualBox simulado y pantallas sintéticas para las pruebas."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from guiabox.virtualbox import Detalles, ErrorVirtualBox, Maquina

CAPTURAS = Path(__file__).parent / "capturas"
MAQUINA = Maquina("Prueba", "00000000-0000-0000-0000-000000000001", "running")


def captura(nombre: str) -> Image.Image:
    with Image.open(CAPTURAS / f"debian13_{nombre}.png") as imagen:
        return imagen.convert("RGB")


class VirtualBoxSimulado:
    """Muestra capturas reales y cambia de una a otra según la tecla recibida."""

    def __init__(self, inicial: str, pasos: dict[tuple[str, str], str] | None = None) -> None:
        self.actual = inicial
        self.pasos = pasos or {}
        self.enviadas: list[str] = []
        self.soltadas = 0
        self.estado_actual = "running"
        self.discos: tuple[str, ...] = ()
        self.carpetas: tuple[str, ...] = ()
        self.falla: str | None = None
        self.imagenes: dict[str, Image.Image] = {}

    def _imagen(self, nombre: str) -> Image.Image:
        if nombre not in self.imagenes:
            self.imagenes[nombre] = captura(nombre)
        return self.imagenes[nombre]

    def detalles(self, uuid):
        return Detalles(self.estado_actual, "", self.discos, self.carpetas)

    def estado(self, uuid):
        return self.estado_actual

    def capturar(self, uuid):
        if self.falla:
            raise ErrorVirtualBox(self.falla)
        if self.estado_actual == "poweroff":
            raise ErrorVirtualBox("vm_apagada")
        return self._imagen(self.actual).copy()

    def enviar(self, uuid, *teclas):
        for tecla in teclas:
            self.enviadas.append(tecla.nombre)
            self.actual = self.pasos.get((self.actual, tecla.nombre), self.actual)

    def version(self):
        return "7.2.24r170000"

    def version_probada(self, version):
        return True

    def listar(self):
        return [Maquina("Prueba", MAQUINA.uuid, self.estado_actual), Maquina("Otra", "2", "poweroff")]

    def encender(self, uuid):
        self.estado_actual = "running"

    def cortar(self, uuid):
        self.estado_actual = "poweroff"

    boton_encendido = cortar

    def reanudar(self, uuid):
        self.estado_actual = "running"

    def cerrar(self):
        pass

    def soltar_teclas(self, uuid):
        self.soltadas += 1

    def texto_vga(self, uuid):
        return "Not in text mode!\n"

    def estado_vga(self, uuid):
        return ""


def _letra(tamano: int):
    return ImageFont.truetype(str(Path(__file__).parent / "DejaVuSans.ttf"), tamano)


def ventana_windows(foco: str = "siguiente", casilla: bool = False, titulo: str = "Seleccionar opción de instalación") -> Image.Image:
    """Imitación del instalador de Windows 11: el foco es un marco negro. No es una captura real."""
    im = Image.new("RGB", (1024, 768), (60, 20, 90))
    d = ImageDraw.Draw(im)
    d.rectangle((112, 84, 912, 684), fill=(255, 255, 255))
    d.text((152, 130), titulo, font=_letra(26), fill=(0, 60, 130))
    d.text((190, 240), "Instalar Windows 11", font=_letra(16), fill=(20, 20, 20))
    d.text((190, 290), "Reparar mi PC", font=_letra(16), fill=(20, 20, 20))
    d.rectangle((160, 420, 176, 436), outline=(90, 90, 90))
    if casilla:
        d.line((163, 428, 167, 433, 174, 423), fill=(0, 0, 0), width=2)
    d.text((190, 418), "Acepto que se eliminará todo, incluidos archivos y aplicaciones", font=_letra(16), fill=(20, 20, 20))
    botones = {
        "atras": ((640, 620, 750, 654), "Atrás", (225, 225, 225), (0, 0, 0)),
        "siguiente": ((780, 620, 890, 654), "Siguiente", (0, 95, 184), (255, 255, 255)),
    }
    marcos = {"instalar": (184, 234, 380, 266), "reparar": (184, 284, 330, 316), "casilla": (184, 412, 790, 444)}
    for clave, (caja, texto, fondo, tinta) in botones.items():
        d.rounded_rectangle(caja, 4, fill=fondo)
        d.text((caja[0] + 16, caja[1] + 7), texto, font=_letra(15), fill=tinta)
        marcos[clave] = (caja[0] - 4, caja[1] - 4, caja[2] + 4, caja[3] + 4)
    d.rectangle(marcos[foco], outline=(0, 0, 0), width=2)
    return im


class MotorConMemoria:
    """El OCR real, sin repetir el trabajo sobre una misma imagen."""

    nombre = "tesseract"
    _leidas: dict[bytes, list] = {}

    def __init__(self) -> None:
        from guiabox.ocr import crear_motor

        self.motor = crear_motor("tesseract")

    def reconocer(self, imagen):
        clave = imagen.tobytes()
        if clave not in self._leidas:
            self._leidas[clave] = self.motor.reconocer(imagen)
        return list(self._leidas[clave])


class Reloj:
    def __init__(self) -> None:
        self.ahora = 1000.0

    def __call__(self) -> float:
        return self.ahora
