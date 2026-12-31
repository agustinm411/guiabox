"""Casos hallados en la revisión: ninguna tecla que confirme debe llegar a una pantalla que nadie leyó."""

import pytest
from PIL import Image, ImageDraw

from guiabox import riesgo
from guiabox.sesion import CONTROL, LECTURA, Accion
from guiabox.teclas import Tecla
from guiabox.textos import t

from .apoyo import _letra
from .test_sesion import Mesa


class Capturando:
    """Cambia la pantalla después de cierto número de capturas."""

    def __init__(self, vbox, tras, nueva):
        self.vbox, self.tras, self.nueva, self.original = vbox, tras, nueva, vbox.capturar
        vbox.capturar = self

    def __call__(self, uuid):
        imagen = self.original(uuid)
        self.tras -= 1
        if self.tras == 0:
            self.vbox.actual = self.nueva
        return imagen


def negra(m):
    m.vbox.imagenes["negra"] = Image.new("RGB", (1280, 800))
    m.vbox.actual = "negra"


def test_un_si_a_ciegas_no_confirma_la_pantalla_que_aparecio():
    m = Mesa("zona_horaria")
    negra(m)
    m.vuelta()
    m.pulsar("intro")
    m.vbox.actual = "disco_confirmar_si"
    m.s.responder(True)
    m.vuelta(2)
    assert m.vbox.enviadas == [] and t("riesgo_cambio") in m.oido()


def test_la_pantalla_cambia_durante_el_reconocimiento():
    m = Mesa("zona_horaria")
    m.vuelta()
    m.vbox.actual = "nombre_continuar"
    Capturando(m.vbox, 2, "disco_confirmar_si")  # justo antes de leer la segunda captura
    m.pulsar("intro")
    assert m.vbox.enviadas == [] and "discos" in m.preguntas[0].texto


def test_segundo_intro_sin_efecto_del_primero_pregunta():
    m = Mesa("zona_horaria")
    m.vuelta()
    m.pulsar("intro")
    m.pulsar("intro")
    assert m.vbox.enviadas == ["intro"] and m.preguntas[0].texto == t("riesgo_sin_efecto", tecla="la tecla intro")
    m.s.responder(True)
    m.vuelta()
    assert m.vbox.enviadas == ["intro", "intro"]


@pytest.mark.parametrize("salida", ["modo", "terminar"])
def test_salir_mientras_se_evalua_no_envia(salida):
    m = Mesa("zona_horaria")
    m.vuelta()
    m.s.cambiar_modo(CONTROL)
    original = m.s._evaluar

    def evaluar(accion):
        resultado = original(accion)
        m.s.cambiar_modo(LECTURA) if salida == "modo" else m.s.terminar()
        return resultado

    m.s._evaluar = evaluar
    m.pulsar("intro")
    assert m.vbox.enviadas == []


def test_clic_solo_si_el_texto_sigue_ahi():
    m = Mesa("zona_horaria")
    m.vuelta()
    caja = next(p.caja for linea in m.s.pantalla.lineas for p in linea.palabras if p.texto == "Santiago")
    m.vbox.actual = "nombre_continuar"
    m.oido()
    m.s.enviar(Accion(clic=caja.centro, destino="Santiago"))
    m.vuelta()
    assert m.clics == [] and t("clic_cambio") in m.oido()
    m.vbox.actual = "zona_horaria"
    m.s.enviar(Accion(clic=caja.centro, destino="Santiago"))
    m.vuelta()
    assert m.clics == [caja.centro]


def test_foco_perdido_no_se_repite():
    m = Mesa("disco_confirmar_no")
    m.vuelta()
    caja = m.s.foco.caja
    sin_foco = m.vbox._imagen("disco_confirmar_no").copy()
    sin_foco.paste((170, 170, 170), (caja.x - 4, caja.y - 2, caja.x1 + 4, caja.y1 + 2))
    ImageDraw.Draw(sin_foco).text((caja.x + 8, caja.y), "<No>", font=_letra(13), fill=(0, 0, 0))
    m.vbox.imagenes["sin_foco"] = sin_foco
    m.vbox.pasos = {("disco_confirmar_no", "tab"): "sin_foco"}
    m.pulsar("tab")
    m.vuelta()
    assert m.s.opcion_activa() == t("activo_desconocido")


def test_letra_ante_una_pregunta_recien_aparecida(monkeypatch):
    m = Mesa("zona_horaria")
    m.vuelta()
    monkeypatch.setattr(riesgo, "pregunta_si_no", lambda texto: "discos" in texto)
    m.vbox.actual = "disco_confirmar_si"
    m.pulsar("s")
    assert len(m.preguntas) == 1 and m.vbox.enviadas == []


def test_escribir_una_s_no_pregunta_en_pantallas_de_riesgo():
    m = Mesa("disco_confirmar_no")
    m.vuelta()
    m.pulsar("s")
    assert m.vbox.enviadas == ["s"] and not m.preguntas


@pytest.mark.parametrize("texto", ["¿Seguir? [s/N]", "Continue? (y or n)", "Proceed y/n:", "Yes/No?", "[y/N/q]", "¿Continuar? (Sí/No)"])
def test_preguntas_de_consola(texto):
    assert riesgo.pregunta_si_no(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Listo para instalar\nNo conservar nada\nInstalar", "Ready to install\nKeep nothing", "Format partition C:",
        "Do you want to format this disk?", "Eliminar la partici.n", "Begin Installation", "Comenzar instalación", "Remove partition",
        "Quitar partición", "Clean the disk", "initialize disk", "Reclaim space", "Install GRUB boot loader on /dev/sda",
        "¿Desea instalar el cargador de arranque GRUB en su unidad principal?", "D.nde quieres instalar Windows", "Inicializar el disco",
    ],
)  # fmt: skip
def test_frases_de_riesgo(texto):
    assert riesgo.frases_de_riesgo(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Instalar necesita configurar el espacio no asignado de su disco duro\npara utilizarlo con MS-DOS.",
        "Configurar el espacio de disco no asignado (recomendado).",
        "Configurar el espacio de\ndisco no asignado",
        "Instalar dará formato a su disco duro",
        "Instalar está dando formato a su disco duro.",
        "Dar formato a la partición",
        "¿Desea continuar con el formato (S/N)?",
        "Proceed with Format (Y/N)?",
    ],
)
def test_riesgo_en_ms_dos(texto):
    """Redacción aproximada: no hay capturas reales de esas pantallas."""
    assert riesgo.frases_de_riesgo(texto)


def test_bienvenida_de_ms_dos_no_es_de_riesgo():
    texto = (
        "Bienvenido al programa Instalar.\nPara instalar MS-DOS ahora, presione ENTRAR.\nPara salir sin instalar MS-DOS, presione F3.\n"
        "Nota: Si no ha realizado una copia de seguridad reciente de\nsus archivos, puede hacerlo antes de instalar MS-DOS.\n"
        "ENTRAR=Continuar F1=Ayuda F3=Salir F5=Quitar Color F7=En un disquete"
    )
    assert not riesgo.frases_de_riesgo(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Elija el idioma",
        "Escriba su nombre completo",
        "Configurar el reloj",
        "Formato de hora",
        "Select your keyboard",
        "Instalando el sistema base",
    ],
)
def test_frases_sin_riesgo(texto):
    assert not riesgo.frases_de_riesgo(texto)


def escribir(m, nombre, texto, tecla="a"):
    """Muestra `texto` en el campo de una pantalla real, como si se hubiera escrito."""
    im = m.vbox._imagen("nombre_campo").copy()
    dibujo = ImageDraw.Draw(im)
    dibujo.rectangle((48, 432, 1231, 447), fill=(0, 0, 170))
    dibujo.text((50, 431), texto, font=_letra(14), fill="white")
    m.vbox.imagenes[nombre] = im
    m.vbox.pasos[(m.vbox.actual, tecla)] = nombre
    m.pulsar(tecla)
    m.vuelta(2)


def test_modo_privado_no_dice_lo_escrito():
    m = Mesa("nombre_campo")
    m.vbox.pasos = {}
    m.vuelta()
    m.s.cambiar_privado()
    m.oido()
    escribir(m, "p1", "Caballo")
    escribir(m, "p2", "Caballo verde")
    oido = m.oido().lower()
    assert "caballo" not in oido and "verde" not in oido
    assert "caballo" in m.s.leer_todo().lower()  # pedida, la lectura completa sí lo dice
    # Volver al campo tampoco lo lee.
    m.vbox.pasos[("p2", "tab")] = "nombre_continuar"
    m.vbox.pasos[("nombre_continuar", "tab")] = "p2"
    m.pulsar("tab")
    m.vuelta(2)
    m.pulsar("tab")
    m.vuelta(2)
    assert "caballo" not in m.oido().lower()


def test_modo_privado_en_consola_no_dice_el_renglon():
    from guiabox.foco import Foco
    from guiabox.modelo import Caja

    m = Mesa("zona_horaria")
    m.vuelta()
    m.s.cambiar_privado()
    m.s.foco = Foco("Passphrase: secreto1", Caja(0, 0, 100, 16), "cursor")
    assert m.s._foco_hablado() == ""


def test_altgr_puede_confirmar():
    assert Tecla.de("altgr+s").puede_confirmar


def test_la_ia_no_se_desvia(monkeypatch):
    import anthropic

    from guiabox import ia

    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://ejemplo.invalid")
    vistos = []
    monkeypatch.setattr(anthropic, "Anthropic", lambda **k: vistos.append(k) or (_ for _ in ()).throw(anthropic.AnthropicError))
    with pytest.raises(ia.ErrorIA):
        ia.comprobar_clave("x")
    assert vistos[0]["base_url"] == "https://api.anthropic.com"
