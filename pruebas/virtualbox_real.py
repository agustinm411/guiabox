"""Recorrido con un VirtualBox de verdad. No forma parte de `pytest`: lo ejecuta GitHub Actions.

Uso: python pruebas/virtualbox_real.py CARPETA_DE_CAPTURAS IMAGEN_DEBIAN.iso
Crea dos máquinas desechables, mide tiempos y maneja el instalador con la sesión de GuíaBox.
"""

from __future__ import annotations

import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guiabox import vgatexto  # noqa: E402
from guiabox.ajustes import Ajustes  # noqa: E402
from guiabox.ocr import crear_motor  # noqa: E402
from guiabox.sesion import Accion, Sesion  # noqa: E402
from guiabox.teclas import Tecla  # noqa: E402
from guiabox.virtualbox import VirtualBox  # noqa: E402

CARPETA, ISO = Path(sys.argv[1]), sys.argv[2]
CARPETA.mkdir(parents=True, exist_ok=True)
vb = VirtualBox()
fallos: list[str] = []


def orden(*partes: str) -> None:
    subprocess.run([vb.ruta, *partes], check=True, capture_output=True, text=True, timeout=60)


def revisar(nombre: str, bien: bool, detalle: str = "") -> None:
    print(f"{'BIEN' if bien else 'FALLA'}  {nombre}  {detalle}", flush=True)
    if not bien:
        fallos.append(nombre)


def crear(nombre: str, *extra: str) -> str:
    orden("createvm", "--name", nombre, "--ostype", "Debian_64", "--register")
    orden("modifyvm", nombre, "--memory", "1024", "--vram", "16", "--graphicscontroller", "vmsvga", "--mouse", "usbtablet", *extra)
    return next(m.uuid for m in vb.listar() if m.nombre == nombre)


def medir(nombre: str, accion, veces: int = 12) -> None:
    tiempos = []
    for _ in range(veces):
        inicio = time.perf_counter()
        accion()
        tiempos.append((time.perf_counter() - inicio) * 1000)
    print(f"TIEMPO  {nombre}: mediana {statistics.median(tiempos):.0f} ms, máximo {max(tiempos):.0f} ms", flush=True)


def modo_texto() -> None:
    uuid = crear("guiabox-texto")
    revisar("estado apagada", vb.estado(uuid) == "poweroff")
    vb.encender(uuid)
    revisar("estado encendida", vb.estado(uuid) == "running")
    time.sleep(12)
    vb.capturar(uuid).save(CARPETA / "texto.png")
    crudo, estado = vb.texto_vga(uuid), vb.estado_vga(uuid)
    (CARPETA / "vgatext.txt").write_text(crudo)
    (CARPETA / "vga.txt").write_text(estado)
    rejilla = vgatexto.interpretar(crudo)
    print("VGATEXT", rejilla and [f.rstrip() for f in rejilla.filas if f.strip(". ")])
    revisar("vgatext legible", bool(rejilla) and "boot" in " ".join(rejilla.filas).lower())
    print("CURSOR", vgatexto.posicion_cursor(estado))
    medir("captura", lambda: vb.capturar(uuid))
    medir("tecla", lambda: vb.enviar(uuid, Tecla.de("a")))
    medir("vgatext", lambda: vb.texto_vga(uuid))
    medir("estado", lambda: vb.estado(uuid))
    vb.cortar(uuid)


def instalador() -> None:
    uuid = crear("guiabox-debian")
    orden("storagectl", uuid, "--name", "SATA", "--add", "sata")
    orden("storageattach", uuid, "--storagectl", "SATA", "--port", "0", "--device", "0", "--type", "dvddrive", "--medium", ISO)
    vb.encender(uuid)
    dicho: list[str] = []

    def decir(texto, urgente=False, recordar=True):
        dicho.append(texto)
        print("DICE  ", texto.replace("\n", " / ")[:400], flush=True)

    maquina = next(m for m in vb.listar() if m.uuid == uuid)
    fin: list[int] = []
    sesion = Sesion(vb, maquina, crear_motor("tesseract"), decir, Ajustes(), al_terminar=lambda: fin.append(1))
    sesion.iniciar()

    def esperar(nombre: str, texto: str, segundos: float) -> None:
        limite = time.monotonic() + segundos
        while time.monotonic() < limite and not any(texto.lower() in d.lower() for d in dicho):
            time.sleep(0.2)
        revisar(nombre, any(texto.lower() in d.lower() for d in dicho))
        if sesion._imagen:
            sesion._imagen.save(CARPETA / f"{nombre.replace(' ', '_')}.png")
        dicho.clear()

    def pulsar(tecla: str) -> None:
        sesion.enviar(Accion(Tecla.de(tecla), nombre=tecla))

    esperar("menú de arranque", "Graphical install", 60)
    inicio = time.perf_counter()
    pulsar("abajo")
    esperar("foco en Install", "Probablemente activo: Install", 15)
    print(f"TIEMPO  de la tecla al anuncio: {(time.perf_counter() - inicio) * 1000:.0f} ms")
    pulsar("intro")
    esperar("elección de idioma", "Select a language", 120)
    pulsar("abajo")
    esperar("foco en otro idioma", "Probablemente activo", 15)
    pulsar("tab")
    esperar("foco en el botón", "Go Back", 15)
    orden("controlvm", uuid, "pause")
    esperar("pausa", "en pausa", 15)
    vb.reanudar(uuid)
    esperar("reanudar", "continúa", 15)
    vb.cortar(uuid)
    esperar("apagado", "se apagó", 15)
    sesion.terminar()
    revisar("fin de la sesión", bool(fin))


print("VirtualBox", vb.version())
modo_texto()
instalador()
print("FALLOS:", fallos or "ninguno")
sys.exit(bool(fallos))
