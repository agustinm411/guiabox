# GuíaBox para NVDA
# Copyright (C) 2026 GuíaBox contributors
# Licencia GPL, versión 2 o posterior. Consulte COPYING.txt.

"""Comunicación con la aplicación GuíaBox: una tubería con nombre de Windows, sin red."""

import ctypes
import json
import msvcrt
import os
import time
from ctypes import wintypes

VERSION = 1
MAXIMO = 1 << 20
ESPERA_TURNO = 2.0

_LEER_ESCRIBIR = 0xC0000000
_ABRIR_EXISTENTE = 3
# El otro extremo no podrá actuar con los permisos de NVDA.
_ANONIMO = 0x00100000
_NO_EXISTE = 2
_OCUPADA = 231

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateFileW.restype = wintypes.HANDLE
_kernel32.CreateFileW.argtypes = (
	wintypes.LPCWSTR,
	wintypes.DWORD,
	wintypes.DWORD,
	wintypes.LPVOID,
	wintypes.DWORD,
	wintypes.DWORD,
	wintypes.HANDLE,
)


class GuiaBoxCerrado(Exception):
	pass


class VersionDistinta(Exception):
	pass


def _nombre() -> str:
	sesion = wintypes.DWORD()
	_kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sesion))
	return rf"\\.\pipe\GuiaBox-{sesion.value}"


def _abrir():
	limite = time.monotonic() + ESPERA_TURNO
	while True:
		manejador = _kernel32.CreateFileW(_nombre(), _LEER_ESCRIBIR, 0, None, _ABRIR_EXISTENTE, _ANONIMO, None)
		if manejador not in (None, wintypes.HANDLE(-1).value):
			return os.fdopen(msvcrt.open_osfhandle(manejador, os.O_BINARY), "r+b", buffering=0)
		error = ctypes.get_last_error()
		if error == _OCUPADA and time.monotonic() < limite:
			time.sleep(0.05)
			continue
		if error == _NO_EXISTE:
			raise GuiaBoxCerrado
		raise ctypes.WinError(error)


def pedir(orden: str) -> str:
	"""Envía una orden y devuelve el texto para la persona. Bloquea: úsese fuera del hilo principal."""
	with _abrir() as tuberia:
		tuberia.write(json.dumps({"orden": orden}).encode("utf-8") + b"\n")
		datos = b""
		while not datos.endswith(b"\n") and len(datos) < MAXIMO:
			trozo = tuberia.read(65536)
			if not trozo:
				break
			datos += trozo
	respuesta = json.loads(datos.decode("utf-8"))
	if respuesta["version"] != VERSION:
		raise VersionDistinta
	return str(respuesta["texto"])
