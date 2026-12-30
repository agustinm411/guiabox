"""Recorrido con NVDA de verdad y el programa ya empaquetado. Lo ejecuta GitHub Actions en Windows.

Uso: python pruebas/nvda_real.py CARPETA_NVDA_PORTATIL GuiaBox.exe complemento.nvda-addon CARPETA_DE_TRABAJO
Pulsa teclas reales y comprueba, en el registro de NVDA, qué se dijo. No reemplaza el oído de una persona.
"""

from __future__ import annotations

import ctypes
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import win32api
import win32con
import win32gui
from PIL import ImageGrab

NVDA, PROGRAMA, COMPLEMENTO, TRABAJO = (Path(p).resolve() for p in sys.argv[1:5])
CAPTURAS = Path(__file__).resolve().parent / "capturas"
REGISTRO = TRABAJO / "nvda.log"
FALSO = TRABAJO / "vbox"
VK = {"insert": 0x2D, "control": 0x11, "mayus": 0x10, "alt": 0x12, "tab": 9, "intro": 13, "escape": 27, "abajo": 0x28, "arriba": 0x26, "izquierda": 0x25, "derecha": 0x27, "espacio": 32}  # fmt: skip
VK |= {f"f{n}": 0x6F + n for n in range(1, 13)}
EXTENDIDAS = {"insert", "abajo", "arriba", "izquierda", "derecha"}
fallos: list[str] = []


def pulsar(combinacion: str) -> None:
    nombres = combinacion.split("+")

    def evento(nombre: str, sube: bool) -> None:
        vk = VK.get(nombre) or ord(nombre.upper())
        banderas = (win32con.KEYEVENTF_EXTENDEDKEY if nombre in EXTENDIDAS else 0) | (win32con.KEYEVENTF_KEYUP if sube else 0)
        win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), banderas, 0)
        time.sleep(0.03)

    for nombre in nombres:
        evento(nombre, False)
    for nombre in reversed(nombres):
        evento(nombre, True)


def dicho_desde(inicio: int) -> str:
    texto = REGISTRO.read_text(encoding="utf-8", errors="replace")[inicio:]
    return "\n".join(re.findall(r"^Speaking \[(.*)\]$", texto, re.M))


def marca() -> int:
    return len(REGISTRO.read_text(encoding="utf-8", errors="replace"))


def espera(nombre: str, condicion, segundos: float = 10, detalle=lambda: "") -> bool:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if condicion():
            print(f"BIEN   {nombre}", flush=True)
            return True
        time.sleep(0.2)
    print(f"FALLA  {nombre}\n       {detalle()}", flush=True)
    fallos.append(nombre)
    try:
        ImageGrab.grab().save(TRABAJO / f"fallo_{len(fallos):02}.png")
    except OSError as error:
        print("       sin captura:", error)
    return False


def al_pulsar(nombre: str, tecla: str, *textos: str, segundos: float = 10) -> None:
    """Pulsa y espera a que NVDA diga todos los textos."""
    inicio = marca()
    pulsar(tecla)
    espera(nombre, lambda: all(x in dicho_desde(inicio) for x in textos), segundos, lambda: f"se oyó: {dicho_desde(inicio)[-1500:]}")
    print(f"       NVDA: {dicho_desde(inicio)[:700]!r}")


def mostrar(captura: str) -> None:
    nuevo = FALSO / "nueva.png"
    shutil.copy(CAPTURAS / f"debian13_{captura}.png", nuevo)
    for _ in range(50):
        try:
            nuevo.replace(FALSO / "pantalla.png")
            return
        except PermissionError:
            time.sleep(0.05)


def teclas() -> list[str]:
    archivo = FALSO / "teclas.txt"
    return archivo.read_text().split("\n")[:-1] if archivo.is_file() else []


def al_frente(titulo: str) -> None:
    def buscar():
        halladas = []
        win32gui.EnumWindows(
            lambda h, _: titulo in win32gui.GetWindowText(h) and win32gui.IsWindowVisible(h) and halladas.append(h) or True, None
        )
        return halladas

    if not espera(f"ventana «{titulo}»", buscar, 40):
        return
    limite = time.monotonic() + 4
    while win32gui.GetForegroundWindow() not in buscar() and time.monotonic() < limite:
        time.sleep(0.2)
    if win32gui.GetForegroundWindow() not in buscar():
        win32api.keybd_event(0x12, 0, 0, 0)  # Windows solo cede el primer plano tras una pulsación
        try:
            win32gui.SetForegroundWindow(buscar()[0])
        except win32gui.error as error:
            print("       primer plano:", error)
        win32api.keybd_event(0x12, 0, 2, 0)


def preparar_nvda() -> None:
    config = NVDA / "userConfig"
    destino = config / "addons" / "guiaBox"
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    with zipfile.ZipFile(COMPLEMENTO) as z:
        z.extractall(destino)
    (config / "nvda.ini").write_text(
        "schemaVersion = 25\n[general]\n\tlanguage = es\n\tshowWelcomeDialogAtStartup = False\n\tplayStartAndExitSounds = False\n"
        "[update]\n\tautoCheck = False\n\taskedAllowUsageStats = True\n[speech]\n\tsynth = silence\n",
        encoding="utf-8",
    )
    (config / "gestures.ini").write_text(
        "[globalPlugins.guiaBox.GlobalPlugin]\n\tdecirEstado = kb:NVDA+control+shift+f9\n\tleerPantalla = kb:NVDA+control+shift+f10\n"
        "\trepetirAnuncio = kb:NVDA+control+shift+f8\n\tcambiarNivel = kb:NVDA+control+shift+f7\n\tdescribirPantalla = kb:NVDA+control+shift+f6\n",
        encoding="utf-8",
    )


def main() -> int:
    FALSO.mkdir(parents=True, exist_ok=True)
    (FALSO / "estado.txt").write_text("poweroff")
    mostrar("zona_horaria")
    preparar_nvda()
    nvda = subprocess.Popen([str(NVDA / "nvda.exe"), "-f", str(REGISTRO), "-l", "10"])
    dll = ctypes.WinDLL(str(PROGRAMA.parent / "_internal" / "nvdaControllerClient.dll"))
    if not espera("NVDA en marcha", lambda: dll.nvdaController_testIfRunning() == 0, 60):
        nvda.kill()
        return 1
    time.sleep(5)
    al_pulsar("complemento sin la aplicación", "insert+control+mayus+f9", "GuíaBox no está abierto")

    datos = Path(os.environ["APPDATA"]) / "GuiaBox"
    datos.mkdir(parents=True, exist_ok=True)
    (datos / "ajustes.json").write_text('{"idioma": "es"}', encoding="utf-8")
    entorno = os.environ | {"VBOX_FALSO": str(FALSO), "VBOX_MSI_INSTALL_PATH": str(FALSO)}
    inicio = marca()
    app = subprocess.Popen([str(PROGRAMA)], env=entorno)
    al_frente("GuíaBox")
    espera("lista anunciada", lambda: "Debian de prueba, apagada" in dicho_desde(inicio), 40, lambda: dicho_desde(inicio))
    print(f"       NVDA: {dicho_desde(inicio)[:900]!r}")
    espera("nada sin nombre al abrir", lambda: "desconocido" not in dicho_desde(inicio), 1, lambda: dicho_desde(inicio))

    al_pulsar("encender y leer la pantalla", "intro", "Santiago de Chile", "Probablemente activo", segundos=40)
    al_pulsar("flecha abajo lee otra línea", "abajo", "horaria")
    al_pulsar("leer la pantalla completa", "control+mayus+l", "Isla de Pascua")
    espera("modo lectura no envía teclas", lambda: not teclas(), 1, lambda: str(teclas()))
    al_pulsar("modo control", "f12", "Modo control")
    for tecla in ("abajo", "tab", "a"):
        pulsar(tecla)
    espera("teclas físicas en la máquina", lambda: " ".join(teclas()) == "e0 50 e0 d0 0f 8f 1e 9e", 15, lambda: str(teclas()))

    inicio = marca()
    mostrar("disco_confirmar_si")
    espera("aviso de riesgo", lambda: "podría borrar datos" in dicho_desde(inicio), 20, lambda: dicho_desde(inicio))
    antes = teclas()
    abierto = marca()

    def dicho_tras(texto):
        return texto in dicho_desde(abierto)

    al_pulsar("diálogo de confirmación leído por NVDA", "intro", "Confirmar acción de riesgo", "escribir los cambios", "No enviar")
    pulsar("tab")  # escrita a ciegas: el diálogo la descarta
    pulsar("intro")
    espera("lo escrito a ciegas no responde", lambda: teclas() == antes and not dicho_tras("No envié"), 1)
    time.sleep(1.5)
    al_pulsar("no enviar por defecto", "intro", "No envié la tecla")
    espera("ninguna tecla salió", lambda: teclas() == antes, 1, lambda: str(teclas()))

    al_pulsar("orden del complemento: estado", "insert+control+mayus+f9", "Debian de prueba: encendida")
    al_pulsar("orden del complemento: leer", "insert+control+mayus+f10", "¿Desea escribir los cambios")
    al_pulsar("orden del complemento: nivel", "insert+control+mayus+f7", "Detalle breve")
    al_pulsar("orden del complemento: IA sin permiso", "insert+control+mayus+f6", "consentimiento")
    al_pulsar("volver a lectura", "f12", "Modo lectura")
    espera("suelta todas las teclas", lambda: teclas()[-1].startswith("9d e0 9d b8"), 10, lambda: str(teclas()[-2:]))
    al_pulsar("ayuda de teclas", "f1", "Lista de teclas")
    pulsar("escape")
    time.sleep(1)
    al_pulsar("menú con la barra", "alt", "Máquina")
    pulsar("escape")
    pulsar("escape")

    (FALSO / "estado.txt").write_text("poweroff")
    inicio = marca()
    espera("apagado anunciado", lambda: "La máquina se apagó" in dicho_desde(inicio), 20, lambda: dicho_desde(inicio))
    time.sleep(2)
    al_frente("GuíaBox")
    pulsar("alt+f4")
    espera("la aplicación se cierra sola", lambda: app.poll() is not None, 15)
    app.kill()

    registro = REGISTRO.read_text(encoding="utf-8", errors="replace")
    errores = [b for b in re.split(r"\n(?=[A-Z]+ - )", registro) if b.startswith(("ERROR", "CRITICAL")) and "guiabox" in b.lower()]
    espera("sin errores del complemento en NVDA", lambda: not errores, 1, lambda: "\n".join(errores)[:3000])
    nvda.kill()
    print("FALLOS:", fallos or "ninguno")
    return bool(fallos)


if __name__ == "__main__":
    sys.exit(main())
