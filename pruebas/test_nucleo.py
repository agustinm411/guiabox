import subprocess

import pytest

from guiabox import cambios, riesgo, textos, vgatexto
from guiabox.ajustes import Ajustes
from guiabox.canal import responder
from guiabox.modelo import Caja, Linea, Palabra, Pantalla, agrupar_en_lineas
from guiabox.teclas import Tecla, soltar_todo
from guiabox.virtualbox import ErrorVirtualBox, VirtualBox, disco_fisico, leer_propiedades


def P(texto, x=0, y=0, ancho=None, alto=16):
    return Palabra(texto, Caja(x, y, ancho or 8 * len(texto), alto))


def pantalla(*renglones):
    return Pantalla(1280, 800, tuple(Linea((P(r, 0, 16 * i),)) for i, r in enumerate(renglones)))


# --- teclas ---


def test_scancodes_de_combinacion():
    assert Tecla.de("control+alt+suprimir").scancodes() == ["1d", "38", "e0", "53", "e0", "d3", "b8", "9d"]
    assert Tecla.de("a").scancodes() == ["1e", "9e"]
    assert Tecla.de("f12").scancodes() == ["58", "d8"]


def test_toda_tecla_se_suelta():
    from guiabox.teclas import CODIGOS

    for nombre in CODIGOS:
        codigos = [int(c, 16) for c in Tecla.de(nombre).scancodes() if c != "e0"]
        assert codigos[1] == codigos[0] | 0x80
    assert "9d" in soltar_todo() and "aa" in soltar_todo()


@pytest.mark.parametrize(
    "nombre,confirma",
    [
        ("intro", True),
        ("intro_num", True),
        ("espacio", True),
        ("alt+s", True),
        ("control+x", True),
        ("f10", True),
        ("tab", False),
        ("abajo", False),
        ("a", False),
        ("mayus+tab", False),
        ("alt+tab", False),
    ],
)
def test_teclas_que_confirman(nombre, confirma):
    assert Tecla.de(nombre).puede_confirmar is confirma


# --- virtualbox ---


class Orden:
    def __init__(self, respuestas):
        self.respuestas, self.llamadas = respuestas, []

    def __call__(self, orden, espera):
        self.llamadas.append(orden[1:])
        for clave, valor in self.respuestas.items():
            if clave in " ".join(orden[1:]):
                if isinstance(valor, Exception):
                    raise valor
                codigo, salida, error = valor
                return subprocess.CompletedProcess(orden, codigo, salida, error)
        raise AssertionError(orden)


INFO = """name="Debian \\"prueba\\""
VMState="running"
VMStateChangeTime="2026-12-29T10:00:00.000000000"
audio="default"
"SATA-0-0"="/home/x/disco.vdi"
"SATA-ImageUUID-0-0"="abc"
SharedFolderNameMachineMapping1="datos"
SharedFolderPathMachineMapping1="C:\\\\Datos"
"""


def test_listar_y_detalles():
    uuid = "12345678-1234-1234-1234-123456789abc"
    vb = VirtualBox("VBoxManage", Orden({"list vms": (0, f'"Mi VM {{rara}}" {{{uuid}}}\n', ""), "showvminfo": (0, INFO, "")}))
    (vm,) = vb.listar()
    assert (vm.nombre, vm.uuid, vm.encendida) == ("Mi VM {rara}", uuid, True)
    d = vb.detalles(uuid)
    assert d.carpetas == ("C:\\Datos",) and d.audio and not d.discos_fisicos
    assert leer_propiedades(INFO)["name"] == 'Debian "prueba"'


@pytest.mark.parametrize(
    "respuesta,clave",
    [
        (FileNotFoundError(), "vbox_no_instalado"),
        (subprocess.TimeoutExpired("x", 1), "vbox_no_responde"),
        ((1, "", "VBoxManage: error: Machine 'x' is not currently running."), "vm_apagada"),
        ((1, "", "Details: code VBOX_E_OBJECT_NOT_FOUND"), "vm_no_existe"),
        ((1, "", "otra cosa"), "vbox_error"),
    ],
)
def test_errores_de_virtualbox(respuesta, clave):
    vb = VirtualBox("VBoxManage", Orden({"controlvm": respuesta}))
    with pytest.raises(ErrorVirtualBox) as error:
        vb.enviar("x", Tecla.de("a"))
    assert error.value.clave == clave


def test_sin_virtualbox(monkeypatch):
    monkeypatch.setattr("guiabox.virtualbox.buscar_vboxmanage", lambda: None)
    with pytest.raises(ErrorVirtualBox, match="vbox_no_instalado"):
        VirtualBox().version()


def test_version_probada():
    assert VirtualBox.version_probada("7.2.24r170000")
    assert not VirtualBox.version_probada("7.1.4")


def test_disco_fisico(tmp_path):
    real = tmp_path / "real.vmdk"
    real.write_text('createType="fullDevice"\nRW 100 FLAT "\\\\.\\PhysicalDrive0" 0')
    comun = tmp_path / "comun.vmdk"
    comun.write_text('createType="monolithicSparse"')
    assert disco_fisico(str(real)) and not disco_fisico(str(comun)) and not disco_fisico(str(tmp_path / "x.vdi"))


# --- memoria de texto ---


def salida_vga(filas, columnas=40):
    raya = "-" * 16
    return "\n".join([f"{raya} {columnas}x{len(filas)} {raya}", *(f.ljust(columnas) for f in filas), "-" * columnas, ""])


def test_vgatext_no_es_texto():
    assert vgatexto.interpretar("Not in text mode!\n") is None
    assert vgatexto.interpretar("") is None


def test_vgatext_completa_tildes_con_ocr():
    rejilla = vgatexto.interpretar(salida_vga([".........", ".Instalaci.n de Espa.a.", "Fin."]))
    ocr = Pantalla(320, 48, agrupar_en_lineas([P("Instalación", 8, 16), P("España", 128, 16)]))
    p = vgatexto.a_pantalla(rejilla, 320, 48, ocr)
    assert [linea.texto for linea in p.lineas] == ["Instalación de España", "Fin."]
    assert p.fuente == "vgatext"


def test_vgatext_sin_ocr_no_inventa():
    rejilla = vgatexto.interpretar(salida_vga(["Instalaci.n"]))
    assert vgatexto.a_pantalla(rejilla, 320, 16).texto == "Instalaci.n"


def test_posicion_del_cursor():
    # 80 columnas por 8 bytes: cbLine 0x280; fila 2, columna 5
    texto = "cbLine:   0x280\noffStart: 0x0 (line 0)\noffCursr: 0x528\n"
    assert vgatexto.posicion_cursor(texto) == (2, 5)
    assert vgatexto.posicion_cursor("nada") is None


# --- cambios ---


def test_ruido_de_ocr_no_se_anuncia():
    a, b = pantalla("Configurar la red manualmente"), pantalla("Configurar la red rnanualmente")
    assert cambios.comparar(a, b, []).vacio


def test_reloj_y_cuenta_regresiva_no_se_anuncian():
    a, b = pantalla("Inicio en 28 segundos", "Hora 10:20:01"), pantalla("Inicio en 27 segundos", "Hora 10:20:02")
    assert cambios.comparar(a, b, []).vacio


def test_opcion_parecida_si_se_anuncia():
    c = cambios.comparar(pantalla("Disco 1", "Otro"), pantalla("Disco 1", "Particionado manual"), [])
    assert c.texto == "Particionado manual" and not c.pantalla_nueva


def test_porcentaje():
    c = cambios.comparar(pantalla("Copiando", "36%"), pantalla("Copiando", "43%"), [])
    assert c.porcentaje == 43 and not c.lineas


def test_pantalla_nueva():
    assert cambios.comparar(pantalla("Uno dos tres", "cuatro"), pantalla("Elija el idioma", "Español", "Inglés"), []).pantalla_nueva


# --- riesgo ---


@pytest.mark.parametrize(
    "texto",
    [
        "¿Desea escribir los cambios en los discos?",
        "Tenga en cuenta que se borrarán todos los datos en el disco",
        "Se formatearán las siguientes particiones:",
        "Se tormatearán las siguientes particiones:",  # error real del OCR
        "Acepto que se eliminará todo, incluidos archivos y aplicaciones",
        "¿Dónde quieres instalar Windows?",
        "Seleccionar la ubicación para instalar Windows 11",
        "Write the changes to disks?",
        "Erase disk and install Ubuntu",
        "All data on this drive will be lost",
        "Warning: this will destroy\nall data on the partition",
        "mkfs.ext4 /dev/sda1",
    ],
)
def test_reconoce_riesgo(texto):
    assert riesgo.frases_de_riesgo(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Seleccione su zona horaria:\nSantiago de Chile",
        "Nombre de la máquina:\ndebian",
        "Elija la información del idioma",
        "Instalación completada\nEs hora de reiniciar",
        "Se ha producido un error al introducir la contraseña",
        "Choose the language to be used for the installation process.",
    ],
)
def test_no_exagera_riesgo(texto):
    assert riesgo.frases_de_riesgo(texto) == []


def test_pregunta_si_no():
    assert riesgo.pregunta_si_no("¿Continuar? [s/N]") and not riesgo.pregunta_si_no("Continuar")


# --- textos, ajustes y canal ---


def test_catalogos_completos():
    from string import Formatter

    es, en = textos.CATALOGOS["es"], textos.CATALOGOS["en"]
    assert es.keys() == en.keys()
    for clave in es:
        campos = [{c for _, c, _, _ in Formatter().parse(x[clave]) if c} for x in (es, en)]
        assert campos[0] == campos[1], clave


def test_todas_las_claves_usadas_existen():
    import re
    from pathlib import Path

    codigo = "".join(p.read_text(encoding="utf-8") for p in Path("guiabox").rglob("*.py"))
    usadas = set(re.findall(r'\bt\(\s*"(\w+)"', codigo)) | set(re.findall(r'Error(?:IA|VirtualBox)\(\s*"(\w+)"', codigo))
    assert usadas <= textos.CATALOGOS["es"].keys()


def test_ajustes_ida_y_vuelta(tmp_path):
    ruta = tmp_path / "a" / "ajustes.json"
    Ajustes(nivel="breve", velocidad_voz=3, consentimiento_ia=True).guardar(ruta)
    assert Ajustes.cargar(ruta) == Ajustes(nivel="breve", velocidad_voz=3, consentimiento_ia=True)


@pytest.mark.parametrize("contenido", ["", "[]", "{mal", '{"nivel": 5, "voz": "raro", "consentimiento_ia": "si"}'])
def test_ajustes_danados_usan_valores_iniciales(tmp_path, contenido):
    ruta = tmp_path / "ajustes.json"
    ruta.write_text(contenido)
    assert Ajustes.cargar(ruta) == Ajustes()


def test_canal():
    import json

    assert json.loads(responder(b'{"orden": "leer"}', lambda o: f"hola ñ {o}")) == {"version": 1, "ok": True, "texto": "hola ñ leer"}
    for mala in (b"", b"[]", b"\xff", b'{"orden": "formatear"}', b'{"orden": ["leer"]}'):
        assert json.loads(responder(mala, lambda o: "x"))["ok"] is False

    def falla(_):
        raise RuntimeError

    assert json.loads(responder(b'{"orden": "leer"}', falla))["ok"] is False
