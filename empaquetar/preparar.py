"""Descarga y deja listos los programas de terceros que acompañan a GuíaBox (solo Windows).

Resultado: `tesseract/` y `terceros/nvdaControllerClient.dll` en la raíz del repositorio.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import pefile

RAIZ = Path(__file__).resolve().parent.parent
TESSERACT = (
    "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-ocr-w64-setup-5.5.0.20241111.exe",
    "f3fc4236425b690c8be756f35793f77394ee004be0a6460a440c754d892f68bc",
)
ESPANOL = (
    "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/spa.traineddata",
    "6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464",
)
CLIENTE_NVDA = (
    "https://download.nvaccess.org/releases/stable/nvda_2026.3.3_controllerClient.zip",
    "b15fc9eb7b17a27a52f4b5999d6e116ed7a7299aff5370ee275b2cc99191fd4f",
)


def bajar(origen: tuple[str, str], destino: Path) -> Path:
    url, esperado = origen
    pedido = urllib.request.Request(url, headers={"User-Agent": "guiabox-build"})
    with urllib.request.urlopen(pedido, timeout=120) as r:
        destino.write_bytes(r.read())
    suma = hashlib.sha256(destino.read_bytes()).hexdigest()
    print(f"{destino.name}: sha256 {suma}")
    if esperado and suma != esperado:
        raise SystemExit(f"La suma de {url} no coincide")
    return destino


def dependencias(programa: Path) -> set[Path]:
    """Las DLL que el programa necesita, seguidas de una en una."""
    halladas, pendientes = set(), [programa]
    while pendientes:
        with pefile.PE(str(pendientes.pop()), fast_load=True) as pe:
            pe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
            for entrada in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
                dll = programa.parent / entrada.dll.decode()
                if dll.is_file() and dll not in halladas:
                    halladas.add(dll)
                    pendientes.append(dll)
    return halladas


def preparar_tesseract(trabajo: Path) -> None:
    instalador = bajar(TESSERACT, trabajo / "tesseract.exe")
    abierto = trabajo / "abierto"
    subprocess.run(["7z", "x", "-y", f"-o{abierto}", str(instalador)], check=True, stdout=subprocess.DEVNULL)
    destino = RAIZ / "tesseract"
    shutil.rmtree(destino, ignore_errors=True)
    (destino / "tessdata" / "configs").mkdir(parents=True)
    programa = abierto / "tesseract.exe"
    for archivo in (programa, *sorted(dependencias(programa))):
        shutil.copy2(archivo, destino)
    shutil.copy2(abierto / "tessdata" / "configs" / "tsv", destino / "tessdata" / "configs")
    for licencia in (abierto / "doc").glob("*"):
        if licencia.name in ("LICENSE", "AUTHORS"):
            shutil.copy2(licencia, destino)
    bajar(ESPANOL, destino / "tessdata" / "spa.traineddata")


def preparar_nvda(trabajo: Path) -> None:
    destino = RAIZ / "terceros"
    destino.mkdir(exist_ok=True)
    with zipfile.ZipFile(bajar(CLIENTE_NVDA, trabajo / "nvda.zip")) as z:
        (destino / "nvdaControllerClient.dll").write_bytes(z.read("x64/nvdaControllerClient.dll"))
        licencia = next(n for n in z.namelist() if n.lower().endswith("license.txt"))
        (destino / "licencia-nvdaControllerClient.txt").write_bytes(z.read(licencia))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        preparar_tesseract(Path(carpeta))
        preparar_nvda(Path(carpeta))
