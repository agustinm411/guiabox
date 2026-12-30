"""Texto y foco sobre capturas reales del instalador de Debian 13.8 en español."""

from functools import lru_cache

import pytest

from guiabox import cambios, foco, imagen, riesgo
from guiabox.ocr import crear_motor, leer_imagen

from .apoyo import captura, ventana_windows


@lru_cache
def leida(nombre):
    im = captura(nombre)
    return imagen.a_matriz(im), leer_imagen(im, crear_motor("tesseract"))


ESPERADO = {
    "nombre_continuar": ["Por favor, introduzca el nombre de la máquina.", "Nombre de la máquina:"],
    "zona_horaria": ["Seleccione su zona horaria:", "Santiago de Chile", "Isla de Pascua"],
    "disco_confirmar_no": ["¿Desea escribir los cambios en los discos?"],
    "clave_error": ["Vuelva a introducir la contraseña para su verificación:"],
    "arranque_b": ["Graphical install", "Install", "Install with speech synthesis"],
}


@pytest.mark.parametrize("nombre", ESPERADO)
def test_texto_en_espanol(nombre):
    _, p = leida(nombre)
    for frase in ESPERADO[nombre]:
        assert any(cambios.parecidas(frase, linea.texto, 0.9) for linea in p.lineas), (frase, p.texto)


FOCO_SOLO = {
    "arranque_a": "Graphical install",
    "arranque_b": "Install",
    "idioma_b": "Esperanto - Esperanto",
    "idioma_boton": "Go Back",
    "red_metodo": "Configurar la red manualmente",
    "menu_a": "Configurar la red",
    "menu_b": "Configurar usuarios y contraseñas",
    "zona_horaria": "Santiago de Chile",
    "nombre_continuar": "Continuar",
    "nombre_retroceder": "Retroceder",
    "disco_metodo": "Guiado - utilizar todo el disco",
    "disco_esquema": "Todos los ficheros en una partición (recomendado para novatos)",
    "disco_resumen": "Finalizar el particionado y escribir los cambios en el disco",
    "disco_confirmar_no": "No",
    "disco_confirmar_si": "Sí",
}


@pytest.mark.parametrize("nombre", FOCO_SOLO)
def test_foco_con_una_captura(nombre):
    m, p = leida(nombre)
    hallado = foco.deducir(None, m, p, [], False)
    assert hallado and hallado.texto == FOCO_SOLO[nombre]


@pytest.mark.parametrize(
    "antes,despues,texto",
    [
        ("arranque_a", "arranque_b", "Install"),
        ("idioma_b", "idioma_boton", "Go Back"),
        ("nombre_campo", "nombre_continuar", "Continuar"),
        ("nombre_continuar", "nombre_retroceder", "Retroceder"),
        ("menu_a", "menu_b", "Configurar usuarios y contraseñas"),
        ("disco_confirmar_no", "disco_confirmar_si", "Sí"),
    ],
)
def test_foco_tras_tecla(antes, despues, texto):
    ma, pa = leida(antes)
    mb, pb = leida(despues)
    zonas = imagen.zonas_cambiadas(ma, mb)
    assert foco.deducir(ma, mb, pb, zonas, True).texto == texto
    assert not cambios.comparar(pa, pb, zonas).pantalla_nueva


def test_casilla_tras_tecla():
    ma, _ = leida("casilla_a")
    mb, pb = leida("casilla_b")
    hallado = foco.deducir(ma, mb, pb, imagen.zonas_cambiadas(ma, mb), True)
    assert "contraseña en claro" in hallado.texto and hallado.motivo == "casilla"


@pytest.mark.parametrize("nombre", ["avance_36", "avance_43", "transicion"])
def test_no_inventa_foco(nombre):
    m, p = leida(nombre)
    assert foco.deducir(None, m, p, [], False) is None


@pytest.mark.parametrize("nombre", ["disco_metodo", "disco_elegir", "disco_resumen", "disco_confirmar_no", "disco_confirmar_si"])
def test_riesgo_en_capturas(nombre):
    assert riesgo.frases_de_riesgo(leida(nombre)[1].texto)


@pytest.mark.parametrize("nombre", ["zona_horaria", "nombre_campo", "red_metodo", "clave_campo", "arranque_a", "idioma_b"])
def test_sin_riesgo_en_capturas(nombre):
    assert not riesgo.frases_de_riesgo(leida(nombre)[1].texto)


def test_cuenta_regresiva_real_no_se_anuncia():
    ma, pa = leida("arranque_cuenta")
    mb, pb = leida("arranque_a")
    assert cambios.comparar(pa, pb, imagen.zonas_cambiadas(ma, mb)).vacio


def test_barra_de_avance():
    ma, pa = leida("avance_36")
    mb, pb = leida("avance_43")
    c = cambios.comparar(pa, pb, imagen.zonas_cambiadas(ma, mb))
    assert c.porcentaje == 43 and not c.pantalla_nueva


def _windows(**k):
    im = ventana_windows(**k)
    return imagen.a_matriz(im), leer_imagen(im, crear_motor("tesseract"))


@pytest.mark.parametrize(
    "antes,despues,texto",
    [
        ("instalar", "reparar", "Reparar mi PC"),
        ("reparar", "instalar", "Instalar Windows 11"),
        ("casilla", "atras", "Atrás"),
        ("atras", "siguiente", "Siguiente"),
        ("siguiente", "casilla", "Acepto que se eliminará todo"),
    ],
)
def test_foco_con_marco_sintetico(antes, despues, texto):
    ma, _ = _windows(foco=antes)
    mb, pb = _windows(foco=despues)
    hallado = foco.deducir(ma, mb, pb, imagen.zonas_cambiadas(ma, mb), True)
    assert hallado and texto in hallado.texto


def test_riesgo_en_windows_sintetico():
    assert riesgo.frases_de_riesgo(_windows()[1].texto)


@pytest.mark.parametrize("nombre,valor", [("avance_36", 36), ("avance_43", 43), ("sistema_base", 48)])
def test_avance_por_la_barra_aunque_falte_el_numero(nombre, valor):
    from dataclasses import replace

    _, p = leida(nombre)
    sin_numero = tuple(linea for linea in p.lineas if "%" not in linea.texto)
    assert cambios.avance(replace(p, lineas=sin_numero)) == valor


def test_sin_barra_no_hay_avance():
    from dataclasses import replace

    for nombre in ("zona_horaria", "nombre_campo", "clave_campo", "disco_metodo", "casilla_b"):
        assert cambios.avance(replace(leida(nombre)[1], lineas=())) is None, nombre
