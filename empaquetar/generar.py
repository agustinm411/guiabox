"""Genera lo que el paquete necesita: manual en HTML y datos de versión del ejecutable."""

from __future__ import annotations

import sys
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from guiabox import VERSION  # noqa: E402

PAGINA = """<!DOCTYPE html>
<html lang="{idioma}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{titulo}</title><style>body{{max-width:45rem;margin:2rem auto;padding:0 1rem;font:1.1rem/1.6 system-ui;color-scheme:light dark}}
table{{border-collapse:collapse}}td,th{{border:1px solid;padding:.4rem;text-align:left}}</style></head><body><main>
{cuerpo}
</main></body></html>
"""


def main() -> None:
    destino = RAIZ / "build" / "manual"
    destino.mkdir(parents=True, exist_ok=True)
    for origen, idioma, nombre in (("manual.md", "es-CL", "manual.html"), ("manual_en.md", "en", "manual_en.html")):
        texto = (RAIZ / "docs" / origen).read_text(encoding="utf-8")
        titulo = texto.splitlines()[0].lstrip("# ")
        cuerpo = markdown.markdown(texto, extensions=["tables", "toc", "sane_lists"])
        (destino / nombre).write_text(PAGINA.format(idioma=idioma, titulo=titulo, cuerpo=cuerpo), encoding="utf-8")
    numeros = tuple(int(n) for n in VERSION.split(".")) + (0,)
    datos = {
        "CompanyName": "GuíaBox", "FileDescription": "GuíaBox", "FileVersion": VERSION, "ProductName": "GuíaBox",
        "ProductVersion": VERSION, "LegalCopyright": "GPL-2.0-or-later", "OriginalFilename": "GuiaBox.exe",
    }  # fmt: skip
    campos = ", ".join(f"StringStruct({c!r}, {v!r})" for c, v in datos.items())
    (RAIZ / "build" / "version.txt").write_text(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={numeros}, prodvers={numeros}), kids=["
        f"StringFileInfo([StringTable('040A04B0', [{campos}])]), VarFileInfo([VarStruct('Translation', [1034, 1200])])])",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
