"""La sesión completa contra un VirtualBox simulado que muestra capturas reales."""

import pytest
from PIL import Image

from guiabox import ia
from guiabox.ajustes import Ajustes
from guiabox.sesion import CONTROL, LECTURA, Accion, Sesion
from guiabox.teclas import Tecla
from guiabox.textos import t, usar_idioma

from .apoyo import MAQUINA, MotorConMemoria, Reloj, VirtualBoxSimulado

PASOS = {
    ("arranque_a", "abajo"): "arranque_b",
    ("arranque_b", "arriba"): "arranque_a",
    ("nombre_campo", "tab"): "nombre_continuar",
    ("nombre_continuar", "tab"): "nombre_retroceder",
    ("disco_confirmar_no", "tab"): "disco_confirmar_si",
    ("disco_confirmar_si", "intro"): "sistema_base",
    ("casilla_a", "espacio"): "casilla_b",
}


class Mesa:
    """Una sesión sin hilos: cada `vuelta` equivale a un ciclo de observación."""

    def __init__(self, pantalla, **ajustes):
        usar_idioma("es")
        self.reloj, self.dicho, self.preguntas, self.clics = Reloj(), [], [], []
        self.terminada = 0
        self.vbox = VirtualBoxSimulado(pantalla, PASOS)
        self.s = Sesion(
            self.vbox,
            MAQUINA,
            MotorConMemoria(),
            self._decir,
            Ajustes(**ajustes),
            al_preguntar=self.preguntas.append,
            al_terminar=self._fin,
            hacer_clic=lambda u, x, y: self.clics.append((x, y)),
            obtener_clave=lambda: "clave-de-prueba",
            reloj=self.reloj,
        )
        self.s.ASENTAR = self.s.TRAS_CONFIRMAR = 0

    def _decir(self, texto, urgente=False, recordar=True):
        self.dicho.append(texto)

    def _fin(self):
        self.terminada += 1

    def vuelta(self, n=1, segundos=1.0):
        for _ in range(n):
            self.reloj.ahora += segundos
            self.s.paso()

    def pulsar(self, combinacion):
        self.s.enviar(Accion(Tecla.de(combinacion), nombre=combinacion))
        self.vuelta()

    def oido(self):
        texto, self.dicho = " | ".join(self.dicho), []
        return texto


@pytest.fixture
def mesa():
    return Mesa


# --- anuncios ---


def test_pantalla_nueva_guiada(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    oido = m.oido()
    assert "Pantalla nueva: Configurar el reloj" in oido
    assert "Probablemente activo: Santiago de Chile" in oido
    assert "Botones: Retroceder" in oido
    assert "Pulsa F12" in oido
    m.vuelta(3)
    assert m.oido() == ""


def test_nivel_breve_es_mas_corto(mesa):
    m = mesa("zona_horaria", nivel="breve")
    m.vuelta()
    oido = m.oido()
    assert "Santiago de Chile" in oido and "Pantalla nueva" not in oido and "F12" not in oido


def test_mover_la_opcion_anuncia_solo_el_foco(mesa):
    m = mesa("arranque_a")
    m.vuelta()
    assert "pulsa S y luego Intro" in m.oido()
    m.pulsar("abajo")
    m.vuelta()
    assert m.oido() == "Probablemente activo: Install."


def test_tecla_sin_efecto(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.oido()
    m.pulsar("avpag")
    m.vuelta(3)
    assert m.oido() == t("tecla_sin_efecto")


def test_cuenta_regresiva_no_molesta(mesa):
    m = mesa("arranque_cuenta")
    m.vuelta()
    m.oido()
    m.vbox.actual = "arranque_a"
    m.vuelta(2)
    assert "segundos" not in m.oido()


def test_avance_por_tramos(mesa):
    m = mesa("avance_36")
    m.vuelta()
    m.oido()
    m.vbox.actual = "avance_43"
    m.vuelta()
    assert m.oido() == "Descargando tzsetup-udeb. 43 por ciento."


def test_avance_breve_sin_nombres_de_archivo(mesa):
    m = mesa("avance_36", nivel="breve")
    m.vuelta()
    m.oido()
    m.vbox.actual = "avance_43"
    m.vuelta()
    assert m.oido() == ""  # en breve se anuncia cada 25 por ciento


def test_mucho_rato_sin_cambios(mesa):
    m = mesa("sistema_base")
    m.vuelta()
    m.oido()
    m.vuelta(1, segundos=130)
    assert m.oido() == "La pantalla lleva 2 minutos sin cambios."
    m.vuelta(1, segundos=30)
    assert m.oido() == ""


def test_reinicio(mesa):
    m = mesa("sistema_base")
    m.vuelta()
    m.oido()
    m.vbox.actual = "arranque_a"
    m.vuelta()
    assert "parece haberse reiniciado" in m.oido()


def test_pantalla_negra_y_sin_texto(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.oido()
    m.vbox.imagenes["negra"] = Image.new("RGB", (1280, 800))
    m.vbox.actual = "negra"
    m.vuelta(2)
    assert m.s.leer_todo() == t("pantalla_vacia")
    foto = Image.linear_gradient("L").resize((1280, 800)).convert("RGB")
    m.vbox.imagenes["foto"], m.vbox.actual = foto, "foto"
    m.oido()
    m.vuelta()
    assert t("sin_texto") not in m.oido()
    m.vuelta(1, segundos=10)
    assert t("sin_texto") in m.oido()


def test_cambio_de_resolucion(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.oido()
    m.vbox.imagenes["chica"] = m.vbox._imagen("disco_metodo").crop((0, 0, 1280, 720))
    m.vbox.actual = "chica"
    m.vuelta()
    assert t("resolucion") in m.oido()


# --- riesgo ---


def test_nada_se_confirma_sin_un_si(mesa):
    m = mesa("disco_confirmar_si")
    m.vuelta()
    assert "Atención: en esta pantalla podría borrar datos" in m.oido()
    m.pulsar("intro")
    (pregunta,) = m.preguntas
    assert "¿Desea escribir los cambios en los discos?" in pregunta.texto
    assert "Probablemente activo: Sí" in pregunta.texto and "¿Enviar la tecla intro" in pregunta.texto
    m.vuelta(5)
    assert m.vbox.enviadas == []
    m.s.responder(False)
    m.vuelta(2)
    assert m.vbox.enviadas == [] and t("riesgo_cancelado") in m.oido()


def test_con_un_si_se_envia_una_vez(mesa):
    m = mesa("disco_confirmar_si")
    m.vuelta()
    m.pulsar("intro")
    m.s.responder(True)
    m.vuelta(3)
    assert m.vbox.enviadas == ["intro"] and "Instalando el sistema base" in m.s.leer_todo()


def test_si_la_pantalla_cambia_al_confirmar_no_se_envia(mesa):
    m = mesa("disco_confirmar_no")
    m.vuelta()
    m.pulsar("intro")
    assert "Probablemente activo: No" in m.preguntas[0].texto
    m.vbox.actual = "disco_confirmar_si"
    m.s.responder(True)
    m.vuelta(2)
    assert m.vbox.enviadas == [] and t("riesgo_cambio") in m.oido()


def test_riesgo_aparecido_despues_de_la_ultima_lectura(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.vbox.actual = "disco_confirmar_si"  # nadie la ha leído todavía
    m.pulsar("intro")
    assert len(m.preguntas) == 1 and m.vbox.enviadas == []


def test_lo_escrito_detras_se_descarta(mesa):
    m = mesa("disco_confirmar_si")
    m.vuelta()
    for tecla in ("intro", "intro", "espacio"):
        m.s.enviar(Accion(Tecla.de(tecla), nombre=tecla))
    m.vuelta()
    m.s.enviar(Accion(Tecla.de("intro"), nombre="intro"))
    m.s.responder(False)
    m.vuelta(4)
    assert m.vbox.enviadas == [] and len(m.preguntas) == 1


def test_lo_escrito_antes_de_confirmar_llega_en_orden(mesa):
    m = mesa("nombre_continuar")
    m.vuelta()
    for tecla in ("a", "b", "intro"):
        m.s.enviar(Accion(Tecla.de(tecla), nombre=tecla))
    m.vuelta()
    assert m.vbox.enviadas == ["a", "b"]
    m.vuelta()
    assert m.vbox.enviadas == ["a", "b", "intro"]


def test_letra_que_confirma_en_consola_pregunta(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    from guiabox.modelo import Caja, Linea, Palabra

    m.s.pantalla = type(m.s.pantalla)(1, 1, (Linea((Palabra("¿Borrar todos los datos del disco? [s/N]", Caja(0, 0, 9, 9)),)),))
    m.pulsar("s")
    assert len(m.preguntas) == 1 and m.vbox.enviadas == []


def test_pantalla_ilegible_pregunta(mesa):
    m = mesa("zona_horaria")
    m.vbox.imagenes["negra"] = Image.new("RGB", (1280, 800))
    m.vbox.actual = "negra"
    m.vuelta()
    m.pulsar("intro")
    assert m.preguntas[0].texto == t("riesgo_ilegible", tecla="la tecla intro")
    m.s.responder(True)
    m.vuelta()
    assert m.vbox.enviadas == ["intro"]


def test_captura_fallida_pregunta(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.vbox.falla = "vbox_no_responde"
    m.pulsar("intro")
    assert len(m.preguntas) == 1 and m.vbox.enviadas == []


def test_sin_riesgo_no_estorba(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.pulsar("intro")
    m.pulsar("abajo")
    assert m.vbox.enviadas == ["intro", "abajo"] and not m.preguntas


def test_moverse_en_pantalla_de_riesgo_no_pregunta(mesa):
    m = mesa("disco_confirmar_no")
    m.vuelta()
    m.oido()
    m.pulsar("tab")
    m.vuelta()
    assert m.vbox.enviadas == ["tab"] and m.oido() == "Probablemente activo: Sí." and not m.preguntas


def test_clic_en_pantalla_de_riesgo_pregunta(mesa):
    m = mesa("disco_confirmar_no")
    m.vuelta()
    punto = next(p.caja.centro for linea in m.s.pantalla.lineas for p in linea.palabras if p.texto == "Particionado")
    m.s.enviar(Accion(clic=punto, destino="Particionado"))
    m.vuelta()
    assert "un clic" in m.preguntas[0].texto and m.clics == []
    m.s.responder(True)
    m.vuelta()
    assert m.clics == [punto]


# --- modos, estado y privacidad ---


def test_volver_a_lectura_suelta_teclas_y_vacia_la_cola(mesa):
    m = mesa("zona_horaria")
    m.s.cambiar_modo(CONTROL)
    m.s.enviar(Accion(Tecla.de("a"), nombre="a"))
    m.s.cambiar_modo(LECTURA)
    m.vuelta()
    assert m.vbox.enviadas == [] and m.vbox.soltadas == 1


def test_conexiones_reales(mesa):
    m = mesa("zona_horaria")
    m.vbox.discos, m.vbox.carpetas = (r"C:\real.vmdk",), (r"C:\Datos",)
    m.s.avisar_conexiones()
    oido = m.oido()
    assert "disco físico" in oido and r"C:\Datos" in oido


def test_apagado_y_pausa(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.oido()
    m.vbox.estado_actual = "paused"
    m.vuelta(1, segundos=5)
    assert t("pausada") in m.oido()
    m.vbox.estado_actual = "poweroff"
    m.vuelta(1, segundos=5)
    assert t("apagada") in m.oido() and m.terminada == 1


def test_fallos_seguidos_se_avisan_una_vez(mesa):
    m = mesa("zona_horaria")
    m.vuelta()
    m.oido()
    m.vbox.falla = "vbox_error"
    m.vuelta(10)
    assert m.oido() == t("leyendo_error")
    m.vbox.falla = None
    m.vuelta()
    assert m.s._errores == 0


def test_modo_privado_no_lee_lo_escrito_ni_envia_capturas(mesa, monkeypatch):
    monkeypatch.setattr(ia, "describir", lambda *a, **k: pytest.fail("se envió una captura"))
    m = mesa("nombre_campo", consentimiento_ia=True)
    m.vuelta()
    m.s.cambiar_privado()
    m.oido()
    m.vbox.actual = "nombre_retroceder"
    m.vuelta()
    assert "Retroceder" in m.oido()
    assert m.s.describir() == t("ia_privado")


def _esperar_ia(m):
    import time

    for _ in range(200):
        if not m.s._ia_en_curso.is_set() and m.dicho:
            return
        time.sleep(0.01)


def test_descripcion_con_ia(mesa, monkeypatch):
    m = mesa("zona_horaria")
    m.vuelta()
    m.oido()
    assert m.s.describir() == t("ia_sin_consentimiento")
    m.s.ajustes.consentimiento_ia = True
    monkeypatch.setattr(ia, "describir", lambda imagen, clave, idioma: "Una lista.")
    assert m.s.describir() == t("ia_pidiendo")
    _esperar_ia(m)
    assert m.oido() == "Descripción de IA, puede contener errores: Una lista."

    def falla(*_):
        raise ia.ErrorIA("ia_sin_internet")

    monkeypatch.setattr(ia, "describir", falla)
    m.s.describir()
    _esperar_ia(m)
    assert m.oido() == t("ia_sin_internet")


def test_hilo_real_inicia_y_termina(mesa):
    m = mesa("zona_horaria")
    import time

    m.s.INTERVALO = 0.02
    m.s.iniciar()
    limite = time.monotonic() + 15
    while not m.dicho and time.monotonic() < limite:
        time.sleep(0.02)
    m.s.terminar(15)
    assert not m.s._hilo.is_alive() and m.dicho and m.vbox.soltadas == 1


def test_todo_en_ingles(mesa):
    m = mesa("disco_confirmar_no")
    usar_idioma("en")
    m.vuelta()
    oido = m.oido()
    usar_idioma("es")
    assert "New screen" in oido and "Probably active: No" in oido and "could erase data" in oido
