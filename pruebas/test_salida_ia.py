import base64
import io

import anthropic
import httpx2 as httpx
import pytest
from PIL import Image

from guiabox import ia
from guiabox.salida import NVDA, Anunciador


class Falso:
    def __init__(self, funciona=True):
        self.funciona, self.dicho, self.callado = funciona, [], 0

    def activo(self):
        return self.funciona

    def decir(self, texto, urgente):
        if self.funciona:
            self.dicho.append((texto, urgente))
        return self.funciona

    def callar(self):
        self.callado += 1

    def cerrar(self):
        pass


@pytest.fixture
def voz():
    a = Anunciador(Falso(), Falso(), segura=lambda: False)
    a.AGRUPAR = 0.03
    yield a
    a.cerrar()


def test_agrupa_lo_no_urgente(voz):
    voz.decir("uno")
    voz.decir("dos")
    voz.esperar()
    assert voz.nvda.dicho == [("uno dos", False)]


def test_urgente_no_espera_ni_se_mezcla(voz):
    voz.decir("uno")
    voz.decir("alto", urgente=True)
    voz.esperar()
    assert voz.nvda.dicho == [("uno", False), ("alto", True)] and voz.ultimo == "alto"


def test_si_nvda_muere_sigue_windows_y_repite(voz):
    voz.decir("primero")
    voz.esperar()
    voz.nvda.funciona = False
    voz.decir("segundo")
    voz.esperar()
    assert voz.respaldo.dicho == [("primero segundo", False)] and not voz.usa_nvda()
    voz.nvda.funciona = True
    voz.decir("tercero")
    voz.esperar()
    assert voz.nvda.dicho[-1] == ("tercero", False)


def test_preferencia_por_la_voz_de_windows():
    a = Anunciador(Falso(), Falso(), "windows", segura=lambda: False)
    a.decir("hola")
    a.esperar()
    a.cerrar()
    assert a.nvda.dicho == [] and a.respaldo.dicho


def test_no_habla_en_pantalla_segura():
    a = Anunciador(Falso(), Falso(), segura=lambda: True)
    a.decir("secreto")
    a.esperar()
    a.cerrar()
    assert not a.nvda.dicho and not a.respaldo.dicho


def test_callar_vacia_la_cola(voz):
    voz.AGRUPAR = 1
    voz.decir("largo")
    voz.callar()
    voz.esperar()
    assert voz.nvda.callado == 1


def test_nvda_ausente():
    assert not NVDA().activo() and not NVDA().decir("x", False)


# --- IA con respuestas simuladas del servicio ---


def cliente(estado=200, cuerpo=None, error=None):
    vistas = []

    def atender(peticion):
        vistas.append(peticion)
        if error:
            raise error
        return httpx.Response(estado, json=cuerpo, request=peticion)

    c = anthropic.Anthropic(api_key="x", max_retries=0, http_client=httpx.Client(transport=httpx.MockTransport(atender)))
    return c, vistas


def mensaje(texto="Una pantalla.", parada="end_turn"):
    contenido = [{"type": "text", "text": texto}] if texto else []
    return {
        "id": "m",
        "type": "message",
        "role": "assistant",
        "model": ia.MODELO,
        "content": contenido,
        "stop_reason": parada,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


IMAGEN = Image.new("RGB", (2560, 1440), "white")


def test_describe_y_envia_solo_la_captura():
    import json

    c, vistas = cliente(cuerpo=mensaje())
    assert ia.describir(IMAGEN, "x", "es", c) == "Una pantalla."
    pedido = json.loads(vistas[0].content)
    assert pedido["model"] == "claude-haiku-5-5"
    imagen, texto = pedido["messages"][0]["content"]
    assert texto["text"] == "Describe esta pantalla."
    with Image.open(io.BytesIO(base64.b64decode(imagen["source"]["data"]))) as im:
        assert max(im.size) == 1568 and not im.info


def problema(tipo, texto=""):
    return {"type": "error", "error": {"type": tipo, "message": texto}}


@pytest.mark.parametrize(
    "opciones,clave",
    [
        ({"estado": 401, "cuerpo": problema("authentication_error")}, "ia_clave_invalida"),
        ({"estado": 403, "cuerpo": problema("permission_error")}, "ia_clave_invalida"),
        ({"estado": 429, "cuerpo": problema("rate_limit_error")}, "ia_limite"),
        ({"estado": 400, "cuerpo": problema("invalid_request_error", "Your credit balance is too low")}, "ia_saldo"),
        ({"estado": 529, "cuerpo": problema("overloaded_error")}, "ia_error"),
        ({"error": httpx.ConnectError("sin red")}, "ia_sin_internet"),
        ({"error": httpx.ReadTimeout("tarde")}, "ia_tarde"),
        ({"cuerpo": mensaje(parada="refusal")}, "ia_rechazo"),
        ({"cuerpo": mensaje(texto="")}, "ia_vacia"),
    ],
)
def test_fallos_de_ia(opciones, clave):
    c, _ = cliente(**opciones)
    with pytest.raises(ia.ErrorIA) as error:
        ia.describir(IMAGEN, "x", "es", c)
    assert error.value.clave == clave


def test_sin_clave():
    with pytest.raises(ia.ErrorIA) as error:
        ia.describir(IMAGEN, None)
    assert error.value.clave == "ia_sin_clave"
