"""La ventana real contra el VirtualBox simulado."""

import os
import sys
import time

import pytest

wx = pytest.importorskip("wx")
if sys.platform != "win32" and not os.environ.get("DISPLAY"):
    pytest.skip("hace falta una pantalla", allow_module_level=True)

from guiabox import aplicacion, dialogos, ia, secretos  # noqa: E402
from guiabox.ajustes import Ajustes  # noqa: E402
from guiabox.salida import Anunciador  # noqa: E402
from guiabox.textos import t  # noqa: E402

from .apoyo import MotorConMemoria, VirtualBoxSimulado  # noqa: E402
from .test_salida_ia import Falso  # noqa: E402
from .test_sesion import PASOS  # noqa: E402


@pytest.fixture(scope="module")
def wxapp():
    return wx.App(False)


class Banco:
    def __init__(self, wxapp, monkeypatch, tmp_path, pantalla="zona_horaria", **ajustes):
        from guiabox.ventana import Ventana

        monkeypatch.setattr("guiabox.ajustes.carpeta_datos", lambda: tmp_path)
        monkeypatch.setattr(aplicacion, "crear_motor", lambda _: MotorConMemoria())
        monkeypatch.setattr("guiabox.ventana.hay_lector", lambda: True)
        self.vbox = VirtualBoxSimulado(pantalla, PASOS)
        self.vbox.estado_actual = "poweroff"
        self.nvda = Falso()
        voz = Anunciador(self.nvda, Falso(), segura=lambda: False)
        self.app = aplicacion.Aplicacion(Ajustes(**({"idioma": "es"} | ajustes)), voz, self.vbox)
        self.v = Ventana(self.app)
        self.v.Show()
        self.foco = self.v.lista
        monkeypatch.setattr(self.v, "FindFocus", lambda: self.foco)
        self.hasta(lambda: self.v.maquinas)

    def hasta(self, condicion, segundos=8):
        limite = time.monotonic() + segundos
        while not condicion():
            assert time.monotonic() < limite, "no ocurrió a tiempo"
            wx.GetApp().Yield(True)
            wx.GetApp().ProcessPendingEvents()
            time.sleep(0.01)

    def conectar(self):
        self.v.conectar()
        self.hasta(lambda: self.app.sesion and self.v.texto.GetValue())
        self.app.sesion.INTERVALO = 0.05
        self.foco = self.v.texto

    def ir_a(self, texto):
        """Pone el cursor en un texto; en Windows las posiciones no coinciden con el valor."""
        for renglon, linea in enumerate(self.v.texto.GetValue().split("\n")):
            if texto in linea:
                self.v.texto.SetInsertionPoint(self.v.texto.XYToPosition(linea.index(texto), renglon))
                return renglon
        raise AssertionError(texto)

    def tecla(self, codigo, control=False, mayus=False):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        evento.SetControlDown(control)
        evento.SetShiftDown(mayus)
        evento.SetEventObject(self.v)
        self.v._tecla(evento)
        return evento

    def orden(self, letra):
        self.oido()
        self.tecla(ord(letra), True, True)
        self.app.anunciador.esperar()
        return self.oido()

    def oido(self):
        self.app.anunciador.esperar()
        texto = " | ".join(d for d, _ in self.nvda.dicho)
        self.nvda.dicho.clear()
        return texto

    def control(self):
        self.tecla(wx.WXK_F12)
        self.foco = self.v.control


@pytest.fixture
def banco(wxapp, monkeypatch, tmp_path):
    creados = []

    def crear(*a, **k):
        creados.append(Banco(wxapp, monkeypatch, tmp_path, *a, **k))
        return creados[-1]

    yield crear
    for b in creados:
        b.app.cerrar()
        b.v.Destroy()
        wx.GetApp().Yield(True)


def test_lista_y_encendido(banco):
    b = banco()
    assert b.v.lista.GetStrings() == ["Prueba, apagada", "Otra, apagada"]
    b.conectar()
    oido = b.oido()
    assert "Encendiendo Prueba" in oido and "Santiago de Chile" in oido
    assert "Santiago de Chile" in b.v.texto.GetValue() and b.vbox.estado_actual == "running"


def test_modo_lectura_no_envia_nada_y_control_si(banco):
    b = banco()
    b.conectar()
    for codigo in (wx.WXK_DOWN, wx.WXK_RETURN, ord("A")):
        assert b.tecla(codigo).GetSkipped()  # las atiende el cuadro de texto
    assert b.vbox.enviadas == []
    b.control()
    assert "Modo control" in b.oido() and b.v.control.IsShown()
    for codigo in (wx.WXK_DOWN, wx.WXK_TAB, ord("A")):
        assert not b.tecla(codigo).GetSkipped()
    b.hasta(lambda: len(b.vbox.enviadas) == 3)
    assert b.vbox.enviadas == ["abajo", "tab", "a"]
    antes = b.vbox.soltadas
    b.tecla(wx.WXK_F12)
    b.hasta(lambda: b.vbox.soltadas > antes)
    assert "f12" not in b.vbox.enviadas and b.v.texto.IsShown()


def test_ordenes_de_lectura(banco):
    b = banco()
    b.conectar()
    b.ir_a("Santiago")
    assert b.orden("E") == "S mayúscula, a, n, t, i, a, g, o"
    assert "Isla de Pascua" in b.orden("L")
    assert b.orden("O") == "Probablemente activo: Santiago de Chile."
    assert "Prueba: encendida. Modo lectura." in b.orden("S")
    assert b.orden("N") == "Detalle breve." and b.app.ajustes.nivel == "breve"
    assert b.orden("R") == "Detalle breve."
    assert "Modo privado activado" in b.orden("P")


def test_las_ordenes_no_llegan_a_la_maquina(banco):
    b = banco()
    b.conectar()
    b.control()
    for letra in "LUOERNSP":
        b.orden(letra)
    assert b.vbox.enviadas == []


def test_el_cursor_se_mantiene_al_cambiar_la_pantalla(banco):
    b = banco("arranque_a")
    b.conectar()
    texto = b.v.texto.GetValue()
    renglon = b.ir_a("Help")
    b.vbox.actual = "arranque_cuenta"
    b.hasta(lambda: "in 28" in b.v.texto.GetValue())
    assert b.v.texto.GetLineText(b.v.texto.PositionToXY(b.v.texto.GetInsertionPoint())[2]) == texto.split("\n")[renglon]


def test_dialogo_de_riesgo(banco, monkeypatch):
    b = banco("disco_confirmar_si")
    textos = []
    monkeypatch.setattr(dialogos, "confirmar_riesgo", lambda padre, texto: textos.append(texto) or False)
    b.conectar()
    b.control()
    b.tecla(wx.WXK_RETURN)
    b.hasta(lambda: textos)
    assert "¿Enviar la tecla Intro a la máquina?" in textos[0]
    b.hasta(lambda: t("riesgo_cancelado") in b.oido())
    assert b.vbox.enviadas == []
    monkeypatch.setattr(dialogos, "confirmar_riesgo", lambda padre, texto: True)
    b.tecla(wx.WXK_RETURN)
    b.hasta(lambda: b.vbox.enviadas == ["intro"])


def test_clic_en_la_palabra(banco, monkeypatch):
    clics = []
    b = banco()
    b.conectar()
    b.app.sesion._hacer_clic = lambda uuid, x, y: clics.append((x, y))
    b.ir_a("Pascua")
    b.orden("C")
    b.hasta(lambda: clics)
    palabra = next(p for linea in b.app.sesion.pantalla.lineas for p in linea.palabras if p.texto == "Pascua")
    assert clics == [palabra.caja.centro]


def test_apagado_vuelve_a_la_lista(banco):
    b = banco()
    b.conectar()
    b.app.sesion.REVISAR_ESTADO = 0
    b.vbox.estado_actual = "poweroff"
    b.hasta(lambda: b.app.sesion is None and b.v.lista_panel.IsShown())
    assert t("apagada") in b.oido()


def test_consentimiento_y_clave(banco, monkeypatch):
    b = banco()
    b.conectar()
    monkeypatch.setattr(secretos, "leer_clave", lambda: "clave")
    monkeypatch.setattr(ia, "describir", lambda *a: "Una lista de zonas.")
    b.app.sesion._obtener_clave = lambda: "clave"
    monkeypatch.setattr(dialogos, "preguntar", lambda *a, **k: False)
    b.orden("D")
    assert not b.app.ajustes.consentimiento_ia
    monkeypatch.setattr(dialogos, "preguntar", lambda *a, **k: True)
    assert "Pidiendo la descripción" in b.orden("D")
    assert b.app.ajustes.consentimiento_ia
    b.hasta(lambda: "Una lista de zonas" in b.oido() or not b.app.sesion._ia_en_curso.is_set())


def test_asistente_de_clave(banco):
    b = banco()
    guardadas, respuestas = [], [ia.ErrorIA("ia_clave_invalida"), None]

    def comprobar(clave):
        if error := respuestas.pop(0):
            raise error

    d = dialogos.AsistenteClave(b.v, b.v.autovoz, b.app.decir, comprobar, guardadas.append)
    cerrado = []
    d.EndModal = cerrado.append
    assert not d.clave.IsShown() and "Paso 1 de 4" in d.texto.GetValue()
    for n in range(1, 4):
        d.mostrar(n)
    assert d.clave.IsShown() and not d.siguiente.IsShown()
    d.clave.SetValue("corta")
    d.al_guardar()
    assert "no parece una clave completa" in b.oido()
    d.clave.SetValue(" sk-ant-de-prueba-0123456789 ")
    d.al_guardar()
    b.hasta(lambda: d.guardar.IsEnabled())
    assert "rechazó la clave" in b.oido() and not guardadas
    d.al_guardar()
    b.hasta(lambda: cerrado)
    assert guardadas == ["sk-ant-de-prueba-0123456789"]
    d.Destroy()


def test_ajustes_se_guardan(banco, tmp_path):
    b = banco()
    d = dialogos.DialogoAjustes(b.v, b.app.ajustes, b.v.autovoz)
    d.listas["nivel"].SetSelection(1)
    d.registro.SetValue(True)
    d.aplicar()
    d.Destroy()
    assert b.app.guardar()
    assert Ajustes.cargar(tmp_path / "ajustes.json").nivel == "breve"


def test_ordenes_del_complemento(banco):
    b = banco()
    assert b.app.atender("leer") == t("no_conectado")
    b.conectar()
    assert "Santiago de Chile" in b.app.atender("leer")
    assert "encendida" in b.app.atender("estado")
    assert b.app.atender("nivel") == "Detalle breve."
    assert b.app.atender("repetir")
    assert b.app.atender("describir") == t("ia_sin_consentimiento")


def test_autovoz_sin_lector(banco, monkeypatch):
    b = banco()
    monkeypatch.setattr("guiabox.ventana.hay_lector", lambda: False)
    b.nvda.funciona = False
    b.app.anunciador.esperar()
    b.v.autovoz._foco(type("E", (), {"Skip": lambda s: None, "GetWindow": lambda s: b.v.lista})())
    b.app.anunciador.esperar()
    assert "Máquinas virtuales: Prueba, apagada" in b.app.anunciador.respaldo.dicho[-1][0]


def test_en_ingles(banco):
    b = banco(idioma="en")
    assert b.v.lista.GetStrings()[0] == "Prueba, powered off"
    assert b.v.GetMenuBar().GetMenuLabelText(0) == "Machine"


def test_controles_con_nombre(banco):
    """Todo lo que recibe foco debe tener un nombre para el lector de pantalla."""
    b = banco()
    from guiabox.autovoz import nombre

    ventanas = [b.v, dialogos.DialogoAjustes(b.v, b.app.ajustes, b.v.autovoz), dialogos.AsistenteClave(b.v, b.v.autovoz, b.app.decir)]

    def recorrer(w):
        yield w
        for hijo in w.GetChildren():
            yield from recorrer(hijo)

    genericos = {"", "text", "choice", "listBox", "wxSpinCtrl", "check", "button"}
    for ventana in ventanas:
        for control in recorrer(ventana):
            if isinstance(control, (wx.TextCtrl, wx.Choice, wx.ListBox, wx.SpinCtrl)) and control.GetParent().__class__ is not wx.SpinCtrl:
                assert control.GetName() not in genericos, control
            elif isinstance(control, (wx.CheckBox, wx.Button)):
                assert nombre(control).split(",")[0]
    for d in ventanas[1:]:
        d.Destroy()


def test_la_lista_nunca_queda_vacia(wxapp, monkeypatch, tmp_path):
    b = Banco(wxapp, monkeypatch, tmp_path)
    b.vbox.listar = lambda: []
    b.v.actualizar()
    b.hasta(lambda: not b.v.maquinas)
    assert b.v.lista.GetStrings() == ["Sin máquinas"]
    assert not b.v.boton_conectar.IsEnabled()
    b.v.conectar()
    assert b.app.sesion is None
    b.v.Destroy()


def _tecla_en(dialogo, codigo):
    evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    evento.SetKeyCode(codigo)
    evento.SetEventObject(dialogo)
    dialogo._tecla(evento)
    return evento.GetSkipped()


def test_la_pregunta_descarta_lo_que_ya_se_venia_escribiendo(wxapp):
    dichos = []

    class Voz:
        decir = staticmethod(dichos.append)

        def seguir(self, ventana):
            pass

    padre = wx.Frame(None)
    padre.autovoz = Voz()
    d = dialogos.Pregunta(padre, "Título", "¿Enviar?", "Enviar", "No enviar")
    d.PAUSA = 0.2
    d._desde = time.monotonic() + 0.2
    assert not _tecla_en(d, wx.WXK_TAB) and not _tecla_en(d, wx.WXK_RETURN)
    time.sleep(0.25)
    assert _tecla_en(d, wx.WXK_TAB)
    assert d.GetEscapeId() == wx.ID_NO and d.GetAffirmativeId() == wx.ID_NO
    d._presentar()
    assert "¿Enviar?" in dichos[-1] and "No enviar" in dichos[-1]
    padre.Destroy()


def test_la_pregunta_responde(wxapp):
    for boton, esperado in ((wx.ID_YES, True), (wx.ID_NO, False)):

        def pulsar(boton=boton):
            d = next(v for v in wx.GetTopLevelWindows() if isinstance(v, dialogos.Pregunta) and v.IsModal())
            evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton)
            d.FindWindow(boton).ProcessEvent(evento)

        wx.CallLater(300, pulsar)
        assert dialogos.preguntar(None, "T", "¿Seguro?", "Sí", "No") is esperado
