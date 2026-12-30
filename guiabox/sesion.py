"""Sesión con una máquina: observa su pantalla, anuncia lo importante y le envía teclas.

Todo el contacto con la VM ocurre en un solo hilo. Así una tecla nunca se cruza con una
captura, y antes de cada confirmación se relee la pantalla que la persona va a confirmar.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from PIL import Image

from . import cambios, foco, ia, imagen, perfiles, raton, riesgo, vgatexto
from .ajustes import Ajustes
from .cambios import Cambio
from .foco import Foco
from .modelo import Pantalla
from .ocr import ErrorOCR, Motor, leer_imagen
from .registro import log
from .teclas import Tecla
from .textos import idioma, t
from .virtualbox import ErrorVirtualBox, Maquina, VirtualBox

LECTURA, CONTROL = "lectura", "control"
APAGADOS = {"poweroff", "aborted", "saved", "aborted-saved", "teleported"}


@dataclass(frozen=True)
class Accion:
    """Algo que la persona quiere enviar a la VM."""

    tecla: Tecla | None = None
    clic: tuple[int, int] | None = None
    nombre: str = ""
    destino: str = ""

    @property
    def puede_confirmar(self) -> bool:
        return self.clic is not None or (self.tecla is not None and self.tecla.puede_confirmar)


@dataclass(frozen=True)
class Pregunta:
    """Confirmación pendiente ante una pantalla de riesgo o ilegible."""

    accion: Accion
    frases: tuple[str, ...]
    huella: tuple[str, ...] | None
    texto: str


class Sesion:
    INTERVALO = 0.6
    ASENTAR = 0.18
    PAUSA_ESCRITURA = 0.35
    TRAS_CONFIRMAR = 0.6
    ESPERA_EFECTO = 1.8
    REVISAR_ESTADO = 2.5
    SIN_TEXTO = 6.0

    def __init__(
        self,
        vbox: VirtualBox,
        maquina: Maquina,
        motor: Motor,
        decir: Callable[..., None],
        ajustes: Ajustes,
        al_cambiar: Callable[[Pantalla], None] = lambda p: None,
        al_preguntar: Callable[[Pregunta], None] = lambda p: None,
        al_terminar: Callable[[], None] = lambda: None,
        obtener_clave: Callable[[], str | None] = lambda: None,
        hacer_clic: Callable[[str, int, int], None] = raton.hacer_clic,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self.vbox, self.maquina, self.motor, self.decir, self.ajustes = vbox, maquina, motor, decir, ajustes
        self._al_cambiar, self._al_preguntar, self._al_terminar = al_cambiar, al_preguntar, al_terminar
        self._obtener_clave, self._hacer_clic, self._reloj = obtener_clave, hacer_clic, reloj

        self.modo = LECTURA
        self.privado = False
        self.estado = maquina.estado
        self.pantalla = Pantalla()
        self.foco: Foco | None = None
        self.perfil: perfiles.Perfil | None = None
        self.ultimo_cambio = ""

        self._imagen: Image.Image | None = None
        self._matriz: np.ndarray | None = None
        self._acciones: deque[Accion] = deque()
        self._pregunta: Pregunta | None = None
        self._respuesta: bool | None = None
        self._soltar = False
        self._candado = threading.Lock()
        self._aviso = threading.Event()
        self._fin = threading.Event()
        self._hilo: threading.Thread | None = None
        self._ia_en_curso = threading.Event()

        ahora = reloj()
        self._ultimo_movimiento = ahora
        self._proximo_aviso_quieta = float(ajustes.segundos_sin_cambios)
        self._ultima_revision = -1e9
        self._ultima_confirmacion = -1e9
        self._ultima_tecla = -1e9
        self._tras_tecla: Accion | None = None
        self._ultimo_avance: int | None = None
        self._errores = 0
        self._falta_texto = False
        self._dicho: set[str] = set()

    # --- interfaz para la ventana y el canal (cualquier hilo) --------------------

    @property
    def guiado(self) -> bool:
        return self.ajustes.nivel == "guiado"

    def iniciar(self) -> None:
        self._hilo = threading.Thread(target=self._bucle, name="sesion", daemon=True)
        self._hilo.start()

    def terminar(self) -> None:
        self._fin.set()
        self._aviso.set()
        if self._hilo and self._hilo is not threading.current_thread():
            self._hilo.join(timeout=5)

    def enviar(self, accion: Accion) -> None:
        with self._candado:
            if self._pregunta is None:
                self._acciones.append(accion)
        self._aviso.set()

    @property
    def viva(self) -> bool:
        return not self._fin.is_set()

    @property
    def pendientes(self) -> int:
        return len(self._acciones)

    def responder(self, si: bool) -> None:
        with self._candado:
            if self._pregunta is not None:
                self._respuesta = si
        self._aviso.set()

    def cambiar_modo(self, modo: str) -> None:
        if modo == self.modo:
            return
        self.modo = modo
        if modo == LECTURA:
            with self._candado:
                self._acciones.clear()
                self._soltar = True
            self._aviso.set()
        self.decir(t(f"modo_{modo}" if self.guiado else f"modo_{modo}_breve"), urgente=True)

    def cambiar_privado(self) -> None:
        self.privado = not self.privado
        self.decir(t("privado_si" if self.privado else "privado_no"), urgente=True)

    def leer_todo(self) -> str:
        return cambios.unir([linea.texto for linea in self.pantalla.lineas]) or self._sin_texto()

    def ultima_zona(self) -> str:
        return self.ultimo_cambio or t("sin_zona")

    def opcion_activa(self) -> str:
        return texto_foco(self.foco) if self.foco else t("activo_desconocido")

    def texto_estado(self) -> str:
        clave = f"estado_{self.estado}"
        try:
            estado = t(clave)
        except KeyError:
            estado = t("estado_otro", estado=self.estado)
        detalle = " ".join(filter(None, [t("privado_si") if self.privado else "", self.perfil.nombre + "." if self.perfil else ""]))
        return t("estado", nombre=self.maquina.nombre, estado=estado, modo=t(f"modo_{self.modo}_breve"), detalle=detalle).strip()

    def describir(self) -> str:
        """Empieza una descripción con IA y devuelve el aviso inmediato."""
        if self.privado:
            return t("ia_privado")
        if not self.ajustes.consentimiento_ia:
            return t("ia_sin_consentimiento")
        if self._imagen is None:
            return t("sin_imagen")
        clave = self._obtener_clave()
        if not clave:
            return t("ia_sin_clave")
        if self._ia_en_curso.is_set():
            return t("ia_ocupada")
        self._ia_en_curso.set()
        threading.Thread(target=self._describir, args=(self._imagen, clave), name="ia", daemon=True).start()
        return t("ia_pidiendo")

    # --- hilo de trabajo ----------------------------------------------------------

    def _describir(self, captura: Image.Image, clave: str) -> None:
        try:
            if self.privado:  # pudo activarse justo después de pedirla
                self.decir(t("ia_privado"))
                return
            texto = t("ia_respuesta", texto=ia.describir(captura, clave, idioma()))
        except ia.ErrorIA as error:
            log.warning("Descripción de IA: %s", error.clave)
            texto = t(error.clave)
        except Exception:
            log.exception("Falló la descripción de IA")
            texto = t("ia_error")
        finally:
            self._ia_en_curso.clear()
        self.decir(texto)

    def _bucle(self) -> None:
        self.avisar_conexiones()
        while not self._fin.is_set():
            espera = self.paso()
            if self._fin.is_set():
                break
            self._aviso.wait(espera)
            self._aviso.clear()
        if self.estado not in APAGADOS:
            self._soltar_teclas()

    def paso(self) -> float:
        """Una vuelta de trabajo. Devuelve cuánto esperar antes de la siguiente."""
        try:
            self._revisar_estado()
            if self._fin.is_set():
                return 0
            if self._soltar:
                self._soltar = False
                self._soltar_teclas()
            if self._atender_pregunta():
                return self.INTERVALO
            if tanda := self._siguiente():
                self._procesar(tanda)
                return 0.05 if self._acciones else self.PAUSA_ESCRITURA
            self._observar()
            self._errores = 0
        except (ErrorVirtualBox, ErrorOCR) as error:
            self._anotar_error(error)
        except Exception:
            log.exception("Error inesperado en la sesión")
            self._anotar_error(ErrorOCR("inesperado"))
        return self.ASENTAR if self._tras_tecla else self.INTERVALO

    def _delicada(self, accion: Accion) -> bool:
        return accion.puede_confirmar or self._letra_confirma(accion)

    def _siguiente(self) -> list[Accion]:
        """La próxima acción o, si se escribió rápido, todas las seguidas que no confirman nada."""
        tanda: list[Accion] = []
        with self._candado:
            while self._acciones and len(tanda) < 20:
                if tanda and self._delicada(self._acciones[0]):
                    break
                tanda.append(self._acciones.popleft())
                if self._delicada(tanda[0]):
                    break
        return tanda

    def _anotar_error(self, error: Exception) -> None:
        self._errores += 1
        log.warning("Lectura fallida: %s", getattr(error, "clave", type(error).__name__))
        if getattr(error, "clave", "") == "vm_apagada":
            self._ultima_revision = -1e9  # el estado se anuncia en la próxima vuelta
        if self._errores == 4:
            self.decir(t("leyendo_error"))

    # estado de la máquina

    def avisar_conexiones(self) -> None:
        try:
            detalles = self.vbox.detalles(self.maquina.uuid)
        except ErrorVirtualBox:
            return
        self.estado = detalles.estado
        if detalles.discos_fisicos:
            self.decir(t("disco_fisico"), urgente=True)
        if detalles.carpetas:
            self.decir(t("carpeta_compartida", carpetas=", ".join(detalles.carpetas)))

    def _revisar_estado(self) -> None:
        if self._reloj() - self._ultima_revision < self.REVISAR_ESTADO:
            return
        self._ultima_revision = self._reloj()
        nuevo = self.vbox.estado(self.maquina.uuid)
        anterior, self.estado = self.estado, nuevo
        if nuevo in APAGADOS:
            self.decir(t("apagada"), urgente=True)
            self._fin.set()
            self._al_terminar()
        elif nuevo != anterior and nuevo == "paused":
            self.decir(t("pausada"), urgente=True)
        elif nuevo != anterior and nuevo == "gurumeditation":
            self.decir(t("error_fatal"), urgente=True)
        elif anterior == "paused" and nuevo == "running":
            self.decir(t("reanudada"))

    # envío de teclas

    def _soltar_teclas(self) -> None:
        try:
            self.vbox.soltar_teclas(self.maquina.uuid)
        except ErrorVirtualBox as error:
            log.warning("No se pudieron soltar las teclas: %s", error.clave)

    def _procesar(self, tanda: list[Accion]) -> None:
        if self._delicada(tanda[0]) and (pregunta := self._evaluar(tanda[0])):
            with self._candado:
                self._acciones.clear()  # lo escrito a ciegas detrás no debe llegar a la máquina
                self._pregunta, self._respuesta = pregunta, None
            self._al_preguntar(pregunta)
            return
        self._entregar(*tanda)

    def _letra_confirma(self, accion: Accion) -> bool:
        return accion.tecla is not None and accion.tecla.nombre in ("y", "s") and riesgo.pregunta_si_no(self.pantalla.texto)

    def _evaluar(self, accion: Accion) -> Pregunta | None:
        """Relee la pantalla y decide si hace falta confirmar. Ante la duda, pregunta."""
        try:
            legible = self._releer()
        except (ErrorVirtualBox, ErrorOCR):
            legible = False
        nombre = t("un_clic") if accion.clic else t("la_tecla", tecla=accion.nombre)
        if not legible:
            return Pregunta(accion, (), None, t("riesgo_ilegible", tecla=nombre))
        frases = tuple(riesgo.frases_de_riesgo(self.pantalla.texto))
        if not frases:
            return None
        activo = self.opcion_activa() if accion.clic is None else t("clic_hecho", texto=accion.destino)
        cuerpo = "\n".join(linea.texto for linea in self.pantalla.lineas if not cambios.es_pie(linea))
        return Pregunta(accion, frases, self._huella(), t("riesgo_pregunta", texto=cuerpo, activo=activo, tecla=nombre))

    def _huella(self) -> tuple[str, ...]:
        activo = cambios.normalizar(self.foco.texto) if self.foco else ""
        return (activo, *(cambios.normalizar(f) for f in riesgo.frases_de_riesgo(self.pantalla.texto)))

    def _releer(self) -> bool:
        """Captura hasta que la imagen se asiente. Falso si no se pudo leer nada.

        Una pantalla vacía también es dudosa: la tecla podría quedar en espera y
        confirmar el cuadro que aparezca después.
        """
        falta = self.TRAS_CONFIRMAR - (self._reloj() - self._ultima_confirmacion)
        if falta > 0:
            self._fin.wait(falta)
        self._observar()
        return not self.pantalla.vacia

    def _atender_pregunta(self) -> bool:
        """Verdadero mientras se espera la respuesta de la persona."""
        with self._candado:
            pregunta, respuesta = self._pregunta, self._respuesta
            if pregunta is None:
                return False
            if respuesta is None:
                return True
            self._pregunta = self._respuesta = None
        if not respuesta:
            self.decir(t("riesgo_cancelado"), urgente=True)
            return False
        if pregunta.huella is not None:
            try:
                igual = self._releer() and self._huella() == pregunta.huella
            except (ErrorVirtualBox, ErrorOCR):
                igual = False
            if not igual:
                self.decir(t("riesgo_cambio"), urgente=True)
                return False
        self._entregar(pregunta.accion)
        return False

    def _entregar(self, *tanda: Accion) -> None:
        accion = tanda[-1]
        try:
            if accion.clic:
                self._hacer_clic(self.maquina.uuid, *accion.clic)
                self.decir(t("clic_hecho", texto=accion.destino))
            else:
                self.vbox.enviar(self.maquina.uuid, *(a.tecla for a in tanda if a.tecla))
        except ErrorVirtualBox as error:
            log.warning("Envío fallido: %s", error.clave)
            self.decir(t(error.clave) if error.clave.startswith(("clic", "vm_")) else t("tecla_no_enviada"), urgente=True)
            return
        self._ultima_tecla = self._reloj()
        self._tras_tecla = accion
        if accion.puede_confirmar:
            self._ultima_confirmacion = self._ultima_tecla

    # observación

    def _observar(self) -> None:
        nueva = self.vbox.capturar(self.maquina.uuid)
        matriz = imagen.a_matriz(nueva)
        zonas = [] if self._matriz is None else imagen.zonas_cambiadas(self._matriz, matriz)
        if self._matriz is not None and (not zonas or (imagen.es_parpadeo(zonas) and not self._tras_tecla)):
            self._sin_novedad()
            return
        for _ in range(4):  # deja que termine de dibujarse
            self._fin.wait(self.ASENTAR)
            siguiente = self.vbox.capturar(self.maquina.uuid)
            otra = imagen.a_matriz(siguiente)
            movimiento = imagen.zonas_cambiadas(matriz, otra)
            nueva, matriz = siguiente, otra
            if not movimiento or imagen.es_parpadeo(movimiento):
                break
        self._leer(nueva, matriz)

    def _sin_novedad(self) -> None:
        ahora = self._reloj()
        if self._tras_tecla and ahora - self._ultima_tecla > self.ESPERA_EFECTO:
            accion, self._tras_tecla = self._tras_tecla, None
            escribe = accion.tecla is not None and len(accion.tecla.nombre) == 1
            if self.guiado and not self.privado and not escribe:
                self.decir(t("tecla_sin_efecto"), recordar=False)
        quieta = ahora - self._ultimo_movimiento
        if self._falta_texto and quieta > self.SIN_TEXTO:
            self._falta_texto = False
            self.decir(self._sin_texto())
        if quieta >= self._proximo_aviso_quieta and self.estado == "running":
            self._proximo_aviso_quieta = quieta * 2
            n = max(1, round(quieta / 60))
            self.decir(t("sin_cambios", minutos=t("un_minuto") if n == 1 else t("minutos", n=n)), recordar=False)

    def _leer(self, nueva: Image.Image, matriz: np.ndarray) -> None:
        antes_matriz, antes = self._matriz, self.pantalla
        zonas = [] if antes_matriz is None else imagen.zonas_cambiadas(antes_matriz, matriz)
        otra_resolucion = antes_matriz is not None and antes_matriz.shape != matriz.shape
        pantalla = self._texto(nueva)
        cambio = cambios.comparar(None if antes_matriz is None or otra_resolucion else antes, pantalla, zonas)
        accion, self._tras_tecla = self._tras_tecla, None
        reciente = self._reloj() - self._ultima_tecla < 4
        nuevo_foco = foco.deducir(antes_matriz, matriz, pantalla, zonas, accion is not None or reciente)

        self._imagen, self._matriz, self.pantalla = nueva, matriz, pantalla
        # La huella de una franja fija puede faltar en un cambio menor: se conserva lo último deducido.
        foco_previo = self.foco
        if nuevo_foco or cambio.pantalla_nueva or otra_resolucion or (self.foco and self.foco.texto not in pantalla.texto):
            self.foco = nuevo_foco
        self._ultimo_movimiento = self._reloj()
        self._proximo_aviso_quieta = float(self.ajustes.segundos_sin_cambios)
        self._al_cambiar(pantalla)
        self._anunciar(cambio, foco_previo, otra_resolucion, antes)

    def _texto(self, captura: Image.Image) -> Pantalla:
        if imagen.sin_contenido(imagen.a_matriz(captura)):
            return Pantalla(captura.width, captura.height)
        pantalla = leer_imagen(captura, self.motor)
        # Los modos de texto VGA miden 720 o 640 de ancho y 350 a 480 de alto.
        if captura.width in (640, 720) and captura.height <= 480:
            try:
                rejilla = vgatexto.interpretar(self.vbox.texto_vga(self.maquina.uuid))
                if rejilla:
                    cursor = vgatexto.posicion_cursor(self.vbox.estado_vga(self.maquina.uuid))
                    exacta = vgatexto.a_pantalla(rejilla, captura.width, captura.height, pantalla, cursor)
                    return exacta if exacta.lineas else pantalla
            except ErrorVirtualBox as error:
                log.info("vgatext no disponible: %s", error.clave)
        return pantalla

    # anuncios

    def _sin_texto(self) -> str:
        if self._matriz is not None and imagen.sin_contenido(self._matriz):
            return t("pantalla_vacia")
        return t("sin_texto_ia" if self.ajustes.consentimiento_ia and not self.privado else "sin_texto")

    def _una_vez(self, clave: str, texto: str) -> str:
        if not texto or clave in self._dicho:
            return ""
        self._dicho.add(clave)
        return texto

    def _anunciar(self, cambio: Cambio, foco_previo: Foco | None, otra_resolucion: bool, antes: Pantalla) -> None:
        pantalla = self.pantalla
        if self._reinicio(pantalla, antes):
            self.perfil = None
            self._dicho.clear()
            self.decir(t("reinicio"), urgente=True)
        elif otra_resolucion:
            self.decir(t("resolucion"), recordar=False)
        if pantalla.vacia:
            # Entre dos pantallas suele haber un instante sin texto: se avisa solo si persiste.
            self._falta_texto = True
            return
        self._falta_texto = False
        if cambio.pantalla_nueva:
            self._ultimo_avance = cambio.porcentaje
            self._anunciar_pantalla()
            return
        partes = []
        avance = self._avance(cambio.porcentaje) if cambio.porcentaje is not None else ""
        # Durante una copia los nombres de archivo cambian sin parar: solo acompañan a un avance.
        copiando = cambios.porcentaje(pantalla.texto) is not None and len(cambio.lineas) <= 2
        # En modo privado lo escrito podría verse en pantalla: solo se anuncian foco y pantallas nuevas.
        if cambio.lineas and not self.privado:
            lineas = [linea.texto for linea in cambio.lineas]
            self.ultimo_cambio = cambios.unir(lineas)
            if self.foco:
                lineas = [x for x in lineas if cambios.normalizar(self.foco.texto) not in cambios.normalizar(x)]
            if not copiando or avance and self.guiado:
                partes.append(self._recortar(lineas))
        if self._foco_cambio(foco_previo):
            partes.append(texto_foco(self.foco))
        partes.append(avance)
        texto = _con_puntos(partes)
        if texto:
            self.decir(texto, urgente=self._reloj() - self._ultima_tecla < 3)

    def _foco_cambio(self, previo: Foco | None) -> bool:
        if not self.foco:
            return False
        return previo is None or (previo.texto, previo.marcado, previo.caja) != (self.foco.texto, self.foco.marcado, self.foco.caja)

    def _avance(self, valor: int) -> str:
        salto = 10 if self.guiado else 25
        previo = self._ultimo_avance
        if previo is not None and valor >= previo and valor // salto == previo // salto and valor != 100:
            return ""
        self._ultimo_avance = valor
        return t("avance", n=valor)

    def _recortar(self, lineas: list[str], maximo: int = 14) -> str:
        if len(lineas) <= maximo:
            return cambios.unir(lineas)
        return cambios.unir(lineas[:6]) + ". " + t("lineas_mas", n=len(lineas) - 6)

    def _anunciar_pantalla(self) -> None:
        pantalla = self.pantalla
        titulo, cuerpo = cambios.titulo(pantalla), cambios.cuerpo(pantalla)
        self.ultimo_cambio = self.leer_todo()
        self.perfil = perfiles.reconocer(pantalla.texto, self.perfil)
        perfil = self.perfil
        peligro = riesgo.frases_de_riesgo(pantalla.texto)
        partes = [t("riesgo") if peligro else ""]
        partes.append(t("pantalla_nueva", titulo=titulo) if self.guiado and titulo else titulo and f"{titulo}.")
        partes.append(self._recortar(cuerpo))
        botones = cambios.botones(pantalla)
        if botones and self.guiado:
            partes.append(t("opciones", opciones=", ".join(botones)))
        if self.foco:
            partes.append(texto_foco(self.foco))
        if perfil:
            ingles = idioma() == "en"
            # El aviso de voz propia sirve en los dos niveles; el resto es guía.
            partes.append(self._una_vez(f"voz {perfil.nombre}", perfil.voz_en if ingles else perfil.voz_es))
            if self.guiado:
                if paso := perfil.paso(titulo, pantalla.texto):
                    partes.append(paso.en if ingles else paso.es)
                partes.append(self._una_vez(f"teclas {perfil.nombre}", perfil.teclas_en if ingles else perfil.teclas_es))
        if self.guiado:
            if self.modo == LECTURA:
                partes.append(self._una_vez("control", t("sugerir_control")))
            if not self.privado and perfiles.CONTRASENA.search(pantalla.texto):
                partes.append(self._una_vez("privado", t("sugerir_privado")))
        self.decir(_con_puntos(partes), urgente=bool(peligro) or self._reloj() - self._ultima_tecla < 6)

    @staticmethod
    def _reinicio(ahora: Pantalla, antes: Pantalla) -> bool:
        """VirtualBox no informa los reinicios del invitado: se deducen por el texto de arranque."""

        def arranca(p: Pantalla) -> bool:
            return bool(perfiles.ARRANQUE.search(p.texto) or _arranque_debian(p.texto))

        return not antes.vacia and arranca(ahora) and not arranca(antes)


def _arranque_debian(texto: str) -> bool:
    return perfiles.reconocer(texto) is perfiles.DEBIAN_ARRANQUE


def _con_puntos(partes: list[str]) -> str:
    salida = []
    for parte in partes:
        parte = (parte or "").strip()
        if parte:
            salida.append(parte if parte[-1] in ".:;?!" else parte + ".")
    return " ".join(salida)


def texto_foco(foco: Foco | None) -> str:
    if foco is None:
        return ""
    clave = {None: "activo", True: "activo_marcado", False: "activo_desmarcado"}[foco.marcado]
    return t(clave, texto=foco.texto)
