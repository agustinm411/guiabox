# Se ejecuta con: pyinstaller empaquetar/guiabox.spec
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

raiz = Path(SPECPATH).parent
a = Analysis(
    [str(raiz / "empaquetar" / "inicio.py")],
    pathex=[str(raiz)],
    datas=[
        (str(raiz / "tesseract"), "tesseract"),
        (str(raiz / "terceros" / "nvdaControllerClient.dll"), "."),
        (str(raiz / "build" / "manual"), "manual"),
        (str(raiz / "LICENSE"), "licencias"),
        (str(raiz / "docs" / "terceros.md"), "licencias"),
        (str(raiz / "terceros" / "licencia-nvdaControllerClient.txt"), "licencias"),
        (str(raiz / "tesseract" / "LICENSE"), "licencias/tesseract"),
    ],
    hiddenimports=[*collect_submodules("winrt"), "win32cred", "win32pipe", "win32file", "win32timezone", "win32com.client", "pythoncom"],
    excludes=["tkinter", "pytest", "setuptools"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="GuiaBox", console=False, version=str(raiz / "build" / "version.txt"))
COLLECT(exe, a.binaries, a.datas, name="GuiaBox", upx=False)
