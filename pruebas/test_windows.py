"""Lo que solo se puede comprobar en un Windows real."""

import sys
import threading
import time
import uuid

import pytest

if sys.platform != "win32":
    pytest.skip("solo Windows", allow_module_level=True)

from guiabox import cambios, canal, secretos, teclado  # noqa: E402
from guiabox.ocr import ErrorOCR, WindowsOCR, leer_imagen  # noqa: E402
from guiabox.salida import NVDA, VozWindows, pantalla_segura  # noqa: E402

from .apoyo import captura  # noqa: E402


@pytest.fixture
def servidor():
    s = canal.Servidor(lambda orden: f"ñandú {orden}", rf"\\.\pipe\GuiaBox-prueba-{uuid.uuid4()}")
    s.iniciar()
    time.sleep(0.3)
    yield s
    s.cerrar()
    assert not s._hilo.is_alive()


def _pedir(nombre, datos):
    limite = time.monotonic() + 5
    while True:
        try:
            with open(nombre, "r+b", buffering=0) as tuberia:
                tuberia.write(datos)
                return tuberia.read(65536).decode("utf-8")
        except OSError:
            if time.monotonic() > limite:
                raise
            time.sleep(0.05)


def test_canal_real(servidor):
    for _ in range(5):
        assert "ñandú leer" in _pedir(servidor._nombre, b'{"orden": "leer"}\n')
    assert '"ok": false' in _pedir(servidor._nombre, b"basura\n")


def test_canal_sobrevive_a_quien_se_va_sin_preguntar(servidor):
    with open(servidor._nombre, "r+b", buffering=0):
        pass
    assert "ñandú estado" in _pedir(servidor._nombre, b'{"orden": "estado"}\n')


def test_clave_en_el_administrador_de_credenciales(monkeypatch):
    monkeypatch.setattr(secretos, "DESTINO", f"GuiaBox/prueba-{uuid.uuid4()}")
    assert secretos.leer_clave() is None
    secretos.guardar_clave(" sk-ant-prueba ")
    assert secretos.leer_clave() == "sk-ant-prueba"
    secretos.borrar_clave()
    secretos.borrar_clave()
    assert secretos.leer_clave() is None


def test_interfaz_de_nvda_cargada():
    nvda = NVDA()
    assert nvda._dll is not None
    assert nvda.activo() in (True, False)


def test_voz_de_windows():
    resultado = []

    def hablar():
        voz = VozWindows()
        resultado.append(voz.decir("Hola", True))
        voz.callar()
        voz.cerrar()

    hilo = threading.Thread(target=hablar)
    hilo.start()
    hilo.join(20)
    assert resultado, "la voz no respondió"
    if not resultado[0]:
        pytest.skip("este Windows no tiene voces o audio")


def test_pantalla_segura():
    assert pantalla_segura() is False


def test_ocr_de_windows():
    try:
        motor = WindowsOCR()
    except ErrorOCR as error:
        pytest.skip(str(error))
    texto = leer_imagen(captura("arranque_b"), motor).texto
    assert any(cambios.parecidas("Install with speech synthesis", r, 0.85) for r in texto.splitlines()), texto


def test_teclas_reales():
    """Pulsaciones de verdad: comprueba los códigos físicos que entrega Windows."""
    import wx

    app = wx.GetApp() or wx.App(False)
    marco = wx.Frame(None)
    campo = wx.TextCtrl(marco, style=wx.TE_READONLY)
    vistas = []
    marco.Bind(wx.EVT_CHAR_HOOK, lambda e: teclado.es_modificador(e) and e.Skip() or vistas.append(teclado.tecla_fisica(e)))
    marco.Show()
    marco.Raise()
    campo.SetFocus()
    simulador = wx.UIActionSimulator()

    def ceder(segundos=0.3):
        limite = time.monotonic() + segundos
        while time.monotonic() < limite:
            app.Yield(True)
            time.sleep(0.01)

    ceder(1)
    for codigo, mods in ((wx.WXK_DOWN, 0), (wx.WXK_TAB, 0), (ord("A"), wx.MOD_SHIFT), (wx.WXK_RETURN, 0), (ord("S"), wx.MOD_ALT)):
        simulador.Char(codigo, mods)
        ceder()
    marco.Destroy()
    ceder()
    if not vistas:
        pytest.skip("este escritorio no entrega el foco a la ventana")
    nombres = [("+".join((*x.modificadores, x.nombre))) for x in vistas if x and x.nombre not in ("mayus", "alt")]
    assert nombres == ["abajo", "tab", "mayus+a", "intro", "alt+s"]
