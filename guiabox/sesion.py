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
from .modelo import Caja, Pantalla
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


CANCELADA = Pregunta(Accion(), (), None, "")


def _escribe(accion: Accion) -> bool:
    tecla = accion.tecla
    return (
        tecla is not None
        and (len(tecla.nombre) == 1 or tecla.nombre in ("espacio", "retroceso", ""))
        and "control" not in tecla.modificadores
    )


def _es_si(accion: Accion) -> bool:
    return accion.tecla is not None and accion.tecla.nombre in ("y", "s")


class Sesion:
    INTERVALO = 0.6
    ASENTAR = 0.18
    PAUSA_ESCRITURA = 0.15
    TRAS_CONFIRMAR = 0.6
    ESPERA_EFECTO = 1.8
    REVISAR_ESTADO = 2.5
    SIN_TEXTO = 6.0
    INTENTOS = 3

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
        self._turno = self._turno_actual = 0  # salir del modo control anula lo que esté en camino
        self._sin_efecto = False  # la última tecla que confirma aún no cambió la pantalla
        self._escribiendo = self._hubo_escritura = False
        self._lecturas = 0
        self._zonas_escritas: list[Caja] = []  # en modo privado, dónde apareció lo escrito
        self._renglones_escritos: set[str] = set()

    # --- interfaz para la ventana y el canal (cualquier hilo) --------------------

    @property
    def guiado(self) -> bool:
        return self.ajustes.nivel == "guiado"

    def iniciar(self) -> None:
        self._hilo = threading.Thread(target=self._bucle, name="sesion", daemon=True)
        self._hilo.start()

    def terminar(self, espera: float = 1) -> None:
        """Desde aquí no se envía ni se anuncia nada, aunque el hilo termine después una lectura."""
        self._fin.set()
        self._aviso.set()
        if self._hilo and self._hilo is not threading.current_thread():
            self._hilo.join(timeout=espera)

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
                self._turno += 1
                self._soltar = True
            self._aviso.set()
        self.decir(t(f"modo_{modo}" if self.guiado else f"modo_{modo}_breve"), urgente=True)

    def cambiar_privado(self) -> None:
        self.privado = not self.privado
        self._zonas_escritas, self._renglones_escritos = [], set()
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

    def _delicada(self, accion: Accion, escribiendo: bool) -> bool:
        """Lo que se envía solo después de releer la pantalla."""
        if accion.puede_confirmar:
            return True
        # Una letra suelta puede responder a una pregunta de consola que todavía no se leyó.
        return _es_si(accion) and (not escribiendo or riesgo.pregunta_si_no(self.pantalla.texto))

    def _siguiente(self) -> list[Accion]:
        """La próxima acción o, si se escribió rápido, todas las seguidas que no confirman nada."""
        tanda: list[Accion] = []
        with self._candado:
            self._turno_actual = self._turno
            escribiendo = self._escribiendo
            while self._acciones and len(tanda) < 20:
                delicada = self._delicada(self._acciones[0], escribiendo)
                if tanda and delicada:
                    break
                tanda.append(self._acciones.popleft())
                escribiendo = _escribe(tanda[-1])
                if delicada:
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
        if self._delicada(tanda[0], self._escribiendo):
            pregunta = self._evaluar(tanda[0])
            if pregunta is CANCELADA:
                return
            if pregunta:
                self._plantear(pregunta)
                return
        self._entregar(*tanda)

    def _plantear(self, pregunta: Pregunta) -> None:
        with self._candado:
            self._acciones.clear()  # lo escrito a ciegas detrás no debe llegar a la máquina
            if self._fin.is_set() or self._turno != self._turno_actual:
                return
            self._pregunta, self._respuesta = pregunta, None
        self._al_preguntar(pregunta)

    def _evaluar(self, accion: Accion) -> Pregunta | None:
        """Relee la pantalla y decide si hace falta confirmar. Ante la duda, pregunta."""
        nombre = t("un_clic") if accion.clic else t("la_tecla", tecla=accion.nombre)
        for _ in range(self.INTENTOS):
            leidas = self._lecturas
            legible = self._releer_seguro()
            if accion.clic and not self._sigue_ahi(accion):
                self.decir(t("clic_cambio"), urgente=True)
                return CANCELADA
            if not legible:
                return Pregunta(accion, (), None, t("riesgo_ilegible", tecla=nombre))
            if not accion.puede_confirmar and not riesgo.pregunta_si_no(self.pantalla.texto):
                return None  # una letra que no responde a ninguna pregunta
            frases = tuple(riesgo.frases_de_riesgo(self.pantalla.texto))
            if frases:
                activo = self.opcion_activa() if accion.clic is None else t("clic_hecho", texto=accion.destino)
                cuerpo = "\n".join(linea.texto for linea in self.pantalla.lineas if not cambios.es_pie(linea))
                return Pregunta(accion, frases, self._huella(), t("riesgo_pregunta", texto=cuerpo, activo=activo, tecla=nombre))
            if self._sin_efecto:
                return Pregunta(accion, (), self._huella(), t("riesgo_sin_efecto", tecla=nombre))
            # Reconocer el texto tarda: la pantalla pudo cambiar mientras tanto.
            if self._lecturas == leidas or not self._cambio_desde_la_lectura():
                return None
        return Pregunta(accion, (), self._huella(), t("riesgo_inestable", tecla=nombre))

    def _sigue_ahi(self, accion: Accion) -> bool:
        """El texto elegido para el clic sigue en el mismo punto."""
        x, y = accion.clic
        destino = cambios.normalizar(accion.destino)
        for linea in self.pantalla.lineas:
            for palabra in linea.palabras:
                c = palabra.caja
                if c.x <= x <= c.x1 and c.y <= y <= c.y1 and destino in cambios.normalizar(palabra.texto):
                    return True
        return False

    def _cambio_desde_la_lectura(self) -> bool:
        try:
            zonas = imagen.zonas_cambiadas(self._matriz, imagen.a_matriz(self.vbox.capturar(self.maquina.uuid)))
        except ErrorVirtualBox:
            return True
        return bool(zonas) and not imagen.es_parpadeo(zonas)

    def _huella(self) -> tuple[str, ...]:
        activo = cambios.normalizar(self.foco.texto) if self.foco else ""
        titulo = cambios.normalizar(cambios.titulo(self.pantalla) or "")
        return (activo, titulo, *(cambios.normalizar(f) for f in riesgo.frases_de_riesgo(self.pantalla.texto)))

    def _releer_seguro(self) -> bool:
        try:
            return self._releer()
        except (ErrorVirtualBox, ErrorOCR):
            return False

    def _releer(self) -> bool:
        """Captura hasta que la imagen se asiente. Falso si no se pudo leer nada.

        Una pantalla vacía también es dudosa: la tecla podría quedar en espera y
        confirmar el cuadro que aparezca después.
        """
        falta = self.TRAS_CONFIRMAR - (self._reloj() - self._ultima_confirmacion)
        if falta > 0:
            self._fin.wait(falta)
        self._observar()
        for _ in range(8):  # el efecto de la tecla anterior puede tardar en verse
            if not self._sin_efecto:
                break
            self._fin.wait(self.ASENTAR)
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
        if not self._sigue_igual(pregunta):
            self.decir(t("riesgo_cambio"), urgente=True)
            return False
        self._entregar(pregunta.accion)
        return False

    def _sigue_igual(self, pregunta: Pregunta) -> bool:
        """Tras el sí, la pantalla debe ser la misma por la que se preguntó."""
        for _ in range(self.INTENTOS):
            leidas = self._lecturas
            if (self._huella() if self._releer_seguro() else None) != pregunta.huella:
                return False
            if pregunta.accion.clic and not self._sigue_ahi(pregunta.accion):
                return False
            if self._lecturas == leidas or not self._cambio_desde_la_lectura():
                return True
        return True  # se mueve sin parar, pero dijo lo mismo en todas las lecturas

    def _entregar(self, *tanda: Accion) -> None:
        accion = tanda[-1]
        if self._fin.is_set() or self._turno != self._turno_actual:
            return  # la persona salió del modo control o se desconectó mientras se releía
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
            nombre = accion.tecla.nombre if accion.tecla else ""
            escrito = nombre == "espacio" and self._escribiendo or accion.tecla and "altgr" in accion.tecla.modificadores
            self._sin_efecto = not escrito
        self._escribiendo = _escribe(accion)
        self._hubo_escritura |= any(_escribe(a) for a in tanda)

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
        if self._fin.is_set():
            return
        self._lecturas += 1
        self._sin_efecto = False
        cambio = cambios.comparar(None if antes_matriz is None or otra_resolucion else antes, pantalla, zonas)
        accion, self._tras_tecla = self._tras_tecla, None
        reciente = self._reloj() - self._ultima_tecla < 4
        nuevo_foco = foco.deducir(antes_matriz, matriz, pantalla, zonas, accion is not None or reciente)

        self._imagen, self._matriz, self.pantalla = nueva, matriz, pantalla
        # La huella de una franja fija puede faltar en un cambio menor: se conserva lo último deducido.
        foco_previo = self.foco
        # Si una tecla cambió justo esa zona, lo anterior ya no vale: mejor decir que no se sabe.
        movido = self.foco and (accion is not None or reciente) and any(self.foco.caja.cruza(z) for z in zonas)
        if nuevo_foco or cambio.pantalla_nueva or otra_resolucion or movido or (self.foco and self.foco.texto not in pantalla.texto):
            self.foco = nuevo_foco
        self._anotar_escrito(cambio, zonas, antes)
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

    # modo privado

    def _anotar_escrito(self, cambio: Cambio, zonas: list[Caja], antes: Pantalla) -> None:
        """Recuerda dónde apareció lo escrito en modo privado, para no anunciarlo después."""
        escribio, self._hubo_escritura = self._hubo_escritura, False
        if not self.privado:
            return
        if cambio.pantalla_nueva:
            self._zonas_escritas = []
        if not escribio:
            return
        if not cambio.pantalla_nueva:
            self._zonas_escritas += zonas
        previos = [cambios.normalizar(linea.texto) for linea in antes.lineas]
        for linea in self.pantalla.lineas:
            texto = cambios.normalizar(linea.texto)
            # En una consola, lo escrito alarga un renglón que ya estaba.
            alargado = texto not in previos and any(p and texto.startswith(p) for p in previos)
            if texto and (alargado or any(linea.caja.cruza(z) for z in self._zonas_escritas)):
                self._renglones_escritos.add(texto)

    def _es_escrito(self, texto: str) -> bool:
        texto = cambios.normalizar(texto)
        return self.privado and any(r in texto or texto.startswith(r) or r.startswith(texto) for r in self._renglones_escritos if texto)

    def _foco_hablado(self) -> str:
        """La opción activa para un anuncio; en modo privado, nunca el contenido de un campo."""
        if not self.foco or not self.privado:
            return texto_foco(self.foco)
        if self.foco.motivo == "cursor" or self._escribiendo:
            return ""
        if any(self.foco.caja.cruza(z) for z in self._zonas_escritas):
            return t("campo_privado")
        return texto_foco(self.foco)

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
        copiando = cambios.avance(pantalla) is not None and len(cambio.lineas) <= 2
        # En modo privado lo escrito podría verse en pantalla: solo se anuncian foco y pantallas nuevas.
        if cambio.lineas and not self.privado:
            lineas = [linea.texto for linea in cambio.lineas]
            self.ultimo_cambio = cambios.unir(lineas)
            if self.foco:
                lineas = [x for x in lineas if cambios.normalizar(self.foco.texto) not in cambios.normalizar(x)]
            if not copiando or avance and self.guiado:
                partes.append(self._recortar(lineas))
        if self._foco_cambio(foco_previo):
            partes.append(self._foco_hablado())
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
        titulo, cuerpo = cambios.titulo(pantalla), [x for x in cambios.cuerpo(pantalla) if not self._es_escrito(x)]
        if titulo and self._es_escrito(titulo):
            titulo = ""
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
            partes.append(self._foco_hablado())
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
