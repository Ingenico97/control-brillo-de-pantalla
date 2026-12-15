import ctypes
from ctypes import wintypes
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import colorchooser
import traceback
from PIL import Image, ImageTk
import ttkbootstrap as ttk

# Instancias dedicadas de DLLs de Windows (evita mutar la caché global de ctypes.windll)
usuario32 = ctypes.WinDLL("user32", use_last_error=True)
graficos32 = ctypes.WinDLL("gdi32", use_last_error=True)
administrador_ventanas = ctypes.WinDLL("dwmapi")
nucleo32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

# Tipos de retorno y argumentos explícitos para Windows de 64 bits
usuario32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
usuario32.GetAncestor.restype = wintypes.HWND
usuario32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
usuario32.GetWindowLongW.restype = wintypes.LONG
usuario32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
usuario32.SetWindowLongW.restype = wintypes.LONG
usuario32.GetDC.argtypes = [wintypes.HWND]
usuario32.GetDC.restype = wintypes.HDC
usuario32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
usuario32.ReleaseDC.restype = ctypes.c_int
usuario32.GetSystemMetrics.argtypes = [ctypes.c_int]
usuario32.GetSystemMetrics.restype = ctypes.c_int
usuario32.UpdateLayeredWindow.argtypes = [
    wintypes.HWND, wintypes.HDC, ctypes.c_void_p, ctypes.c_void_p,
    wintypes.HDC, ctypes.c_void_p, wintypes.COLORREF, ctypes.c_void_p, wintypes.DWORD,
]
usuario32.UpdateLayeredWindow.restype = wintypes.BOOL
usuario32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
usuario32.SetWindowPos.restype = wintypes.BOOL
usuario32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
usuario32.SetWindowDisplayAffinity.restype = wintypes.BOOL
usuario32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
usuario32.FindWindowW.restype = wintypes.HWND
usuario32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
usuario32.ShowWindow.restype = wintypes.BOOL
usuario32.SetForegroundWindow.argtypes = [wintypes.HWND]
usuario32.SetForegroundWindow.restype = wintypes.BOOL
usuario32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
usuario32.MessageBoxW.restype = ctypes.c_int
usuario32.LoadImageW.argtypes = [
    wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
usuario32.LoadImageW.restype = wintypes.HANDLE
usuario32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
usuario32.SendMessageW.restype = ctypes.c_ssize_t
usuario32.DestroyIcon.argtypes = [wintypes.HICON]
usuario32.DestroyIcon.restype = wintypes.BOOL

if hasattr(usuario32, "SetProcessDpiAwarenessContext"):
    usuario32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    usuario32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
if hasattr(usuario32, "SetProcessDPIAware"):
    usuario32.SetProcessDPIAware.argtypes = []
    usuario32.SetProcessDPIAware.restype = wintypes.BOOL

if hasattr(shell32, "SetCurrentProcessExplicitAppUserModelID"):
    shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [wintypes.LPCWSTR]
    shell32.SetCurrentProcessExplicitAppUserModelID.restype = ctypes.c_long

graficos32.CreateCompatibleDC.argtypes = [wintypes.HDC]
graficos32.CreateCompatibleDC.restype = wintypes.HDC
graficos32.CreateDIBSection.argtypes = [
    wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
]
graficos32.CreateDIBSection.restype = wintypes.HBITMAP
graficos32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
graficos32.SelectObject.restype = wintypes.HGDIOBJ
graficos32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
graficos32.DeleteObject.restype = wintypes.BOOL
graficos32.DeleteDC.argtypes = [wintypes.HDC]
graficos32.DeleteDC.restype = wintypes.BOOL

administrador_ventanas.DwmSetWindowAttribute.argtypes = [
    wintypes.HWND, wintypes.DWORD, wintypes.LPCVOID, wintypes.DWORD,
]
administrador_ventanas.DwmSetWindowAttribute.restype = ctypes.c_long

nucleo32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
nucleo32.CreateMutexW.restype = wintypes.HANDLE
nucleo32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
nucleo32.OpenMutexW.restype = wintypes.HANDLE
nucleo32.CloseHandle.argtypes = [wintypes.HANDLE]
nucleo32.CloseHandle.restype = wintypes.BOOL

# Constantes de la API de Windows para modificar el estilo y comportamiento de la ventana
VERSION_APP = "1.1.0"
TITULO_VENTANA = "Control Brillo de Pantalla"
APP_USER_MODEL_ID = "Ingenico97.ControlBrilloDePantalla"
NOMBRE_MUTEX = "Local\\BrilloControlPantallaMutex"
ERROR_YA_EXISTE = 183                      # ERROR_ALREADY_EXISTS
SYNCHRONIZE = 0x00100000
ANCESTRO_RAIZ = 2                          # GA_ROOT: ventana real de nivel superior sin subir a GW_OWNER
INDICE_ESTILO_EXTENDIDO = -20              # GWL_EXSTYLE
BANDERA_TRANSPARENTE_A_CLICS = 0x00000020  # WS_EX_TRANSPARENT: los clics atraviesan la ventana
BANDERA_HERRAMIENTA = 0x00000080           # WS_EX_TOOLWINDOW: no aparece en Alt+Tab ni barra de tareas
BANDERA_VENTANA_EN_CAPAS = 0x00080000      # WS_EX_LAYERED: transparencia por píxel
BANDERA_SIN_ACTIVAR = 0x08000000           # WS_EX_NOACTIVATE: no roba foco al sistema
ACTUALIZAR_CON_ALFA = 0x2                  # ULW_ALPHA: usar el canal alfa de cada píxel
ALFA_DEL_ORIGEN = 0x1                      # AC_SRC_ALPHA: los píxeles traen su propia transparencia
EXCLUIR_DE_CAPTURA = 0x00000011            # WDA_EXCLUDEFROMCAPTURE: invisible en capturas y reuniones
RESTAURAR_VENTANA = 9                      # SW_RESTORE
ICONO_ERROR = 0x10                         # MB_ICONERROR
POSICION_SIN_CAMBIOS = 0x0001 | 0x0002 | 0x0010  # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010

# Constantes de GetSystemMetrics para medir la pantalla virtual (todos los monitores juntos)
METRICA_ORIGEN_HORIZONTAL_VIRTUAL = 76  # SM_XVIRTUALSCREEN
METRICA_ORIGEN_VERTICAL_VIRTUAL = 77    # SM_YVIRTUALSCREEN
METRICA_ANCHO_VIRTUAL = 78              # SM_CXVIRTUALSCREEN
METRICA_ALTO_VIRTUAL = 79               # SM_CYVIRTUALSCREEN

# Constantes de DwmSetWindowAttribute para la barra de título oscura (Win10 20H1+ y Win10 anterior)
ATRIBUTO_MODO_OSCURO = 20
ATRIBUTO_MODO_OSCURO_LEGADO = 19

# Direcciones del oscurecimiento: el primer lado nombrado es el más oscuro
UNIFORME = "Uniforme"
ARRIBA_HACIA_ABAJO = "Arriba → abajo"
ABAJO_HACIA_ARRIBA = "Abajo → arriba"
IZQUIERDA_HACIA_DERECHA = "Izquierda → derecha"
DERECHA_HACIA_IZQUIERDA = "Derecha → izquierda"
DIRECCIONES = (UNIFORME, ARRIBA_HACIA_ABAJO, ABAJO_HACIA_ARRIBA, IZQUIERDA_HACIA_DERECHA, DERECHA_HACIA_IZQUIERDA)

# Valores iniciales, límites y rutas de datos locales
OPACIDAD_INICIAL = 0.5
OPACIDAD_MAXIMA = 0.9  # Nunca llega a 1.0 para que la pantalla no quede completamente tapada
COLOR_INICIAL = "#000000"
COLOR_AMBAR_RGB = (255, 140, 0)  # #FF8C00
CALIDEZ_INICIAL = 0.0            # 0.0 = Negro puro, 1.0 = Ámbar puro
CALIDEZ_NOCHE_CALIDA = 0.45      # Punto dulce entre negro y ámbar (#4D2A00): cálido sin lavar los negros
INTERVALO_VERIFICAR_PANTALLA_MS = 2000
INTERVALO_VERIFICAR_COMANDOS_MS = 150
LIMITE_LOG_BYTES = 256 * 1024
PATRON_COLOR_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

# Compatible tanto ejecutando como .py como empaquetado con PyInstaller (--onedir / --onefile)
BASE_RECURSOS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ARCHIVO_ICONO = BASE_RECURSOS / "brillo.ico"

CARPETA_DATOS = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Brillo"
ARCHIVO_CONFIG = CARPETA_DATOS / "config.json"
ARCHIVO_ESTADO = CARPETA_DATOS / "estado.json"
ARCHIVO_COMANDO = CARPETA_DATOS / "comando.json"
ARCHIVO_LOG = CARPETA_DATOS / "error.log"


class EncabezadoMapaDeBits(ctypes.Structure):
    """BITMAPINFOHEADER: describe la imagen que se entrega a Windows."""
    _fields_ = [
        ("tamano_estructura", wintypes.DWORD),
        ("ancho", wintypes.LONG),
        ("alto", wintypes.LONG),
        ("planos", wintypes.WORD),
        ("bits_por_pixel", wintypes.WORD),
        ("compresion", wintypes.DWORD),
        ("tamano_imagen", wintypes.DWORD),
        ("resolucion_horizontal", wintypes.LONG),
        ("resolucion_vertical", wintypes.LONG),
        ("colores_usados", wintypes.DWORD),
        ("colores_importantes", wintypes.DWORD),
    ]


class FuncionDeMezcla(ctypes.Structure):
    """BLENDFUNCTION: indica a Windows cómo mezclar la capa con lo que hay debajo."""
    _fields_ = [
        ("operacion", ctypes.c_ubyte),
        ("banderas", ctypes.c_ubyte),
        ("alfa_constante", ctypes.c_ubyte),
        ("formato_alfa", ctypes.c_ubyte),
    ]


# ---------------- UTILIDADES DE COLOR, SISTEMA, LOG Y CONFIGURACIÓN ----------------
def color_desde_calidez(calidez):
    """Mezcla perceptualmente Negro (#000000) y Ámbar (#FF8C00) con curva suave para no lavar los negros."""
    c = max(0.0, min(1.0, float(calidez)))
    factor = c ** 1.5
    rojo = round(COLOR_AMBAR_RGB[0] * factor)
    verde = round(COLOR_AMBAR_RGB[1] * factor)
    azul = round(COLOR_AMBAR_RGB[2] * factor)
    return f"#{rojo:02X}{verde:02X}{azul:02X}"


def escribir_json_atomico(ruta, datos):
    """Escribe un archivo JSON de forma atómica para evitar lecturas parciales entre procesos."""
    CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporal, ruta)


def registrar_mensaje_log(texto):
    """Guarda un mensaje técnico con marca de tiempo en %LOCALAPPDATA%\\Brillo\\error.log (con rotación)."""
    try:
        CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
        if ARCHIVO_LOG.exists() and ARCHIVO_LOG.stat().st_size > LIMITE_LOG_BYTES:
            ARCHIVO_LOG.write_text("", encoding="utf-8")
        marca = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with ARCHIVO_LOG.open("a", encoding="utf-8") as archivo:
            archivo.write(f"[{marca}] {texto}\n")
    except OSError:
        pass


def registrar_excepcion(origen, tipo_exc, valor_exc, traza_exc, mostrar_alerta=False):
    """Registra tracebacks en disco (vital bajo pythonw.exe / --noconsole donde stderr es None)."""
    detalle = "".join(traceback.format_exception(tipo_exc, valor_exc, traza_exc))
    registrar_mensaje_log(f"Error en {origen}:\n{detalle}")
    if mostrar_alerta:
        mensaje = (
            f"Ocurrió un error al ejecutar {TITULO_VENTANA}.\n\n"
            f"{tipo_exc.__name__}: {valor_exc}\n\n"
            f"Detalle guardado en:\n{ARCHIVO_LOG}"
        )
        usuario32.MessageBoxW(None, mensaje, TITULO_VENTANA, ICONO_ERROR)


def activar_dpi_awareness():
    """Declara conciencia de DPI por monitor (v2) para evitar desajustes en escalados >100%."""
    try:
        if hasattr(usuario32, "SetProcessDpiAwarenessContext"):
            if usuario32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
                return
        if hasattr(usuario32, "SetProcessDPIAware"):
            usuario32.SetProcessDPIAware()
    except OSError:
        pass


def registrar_identidad_barra_tareas():
    """Asigna un AppUserModelID propio para que la barra de tareas muestre nuestro ícono y no el de Python."""
    try:
        if hasattr(shell32, "SetCurrentProcessExplicitAppUserModelID"):
            shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except OSError:
        pass


def obtener_ventana_raiz(id_widget):
    """Obtiene el HWND de nivel superior propio de un widget Tk sin subir al propietario."""
    hwnd = usuario32.GetAncestor(id_widget, ANCESTRO_RAIZ)
    return hwnd or id_widget


def instancia_gui_activa():
    """Comprueba de forma autoritativa con el kernel de Windows si la GUI ya está en ejecución."""
    manejador = nucleo32.OpenMutexW(SYNCHRONIZE, False, NOMBRE_MUTEX)
    if manejador:
        nucleo32.CloseHandle(manejador)
        return True
    return False


def adquirir_instancia_unica():
    """Garantiza una sola instancia activa; si ya existe otra, la trae al frente y devuelve None."""
    ctypes.set_last_error(0)
    manejador_mutex = nucleo32.CreateMutexW(None, False, NOMBRE_MUTEX)
    error = ctypes.get_last_error()
    if manejador_mutex and error == ERROR_YA_EXISTE:
        nucleo32.CloseHandle(manejador_mutex)
        hwnd_existente = usuario32.FindWindowW("TkTopLevel", TITULO_VENTANA) or usuario32.FindWindowW(
            None, TITULO_VENTANA
        )
        if hwnd_existente:
            usuario32.ShowWindow(hwnd_existente, RESTAURAR_VENTANA)
            usuario32.SetForegroundWindow(hwnd_existente)
        return None
    return manejador_mutex


def cargar_configuracion():
    """Lee el último perfil usado desde %LOCALAPPDATA%\\Brillo\\config.json con validación."""
    valores = {
        "opacidad": OPACIDAD_INICIAL,
        "color": COLOR_INICIAL,
        "direccion": UNIFORME,
        "calidez": CALIDEZ_INICIAL,
    }
    try:
        if not ARCHIVO_CONFIG.exists():
            return valores
        datos = json.loads(ARCHIVO_CONFIG.read_text(encoding="utf-8"))
        if not isinstance(datos, dict):
            return valores

        opacidad = float(datos.get("opacidad", OPACIDAD_INICIAL))
        if 0.0 <= opacidad <= OPACIDAD_MAXIMA:
            valores["opacidad"] = opacidad

        color = str(datos.get("color", COLOR_INICIAL))
        if PATRON_COLOR_HEX.match(color):
            valores["color"] = color.upper()

        direccion = str(datos.get("direccion", UNIFORME))
        if direccion in DIRECCIONES:
            valores["direccion"] = direccion

        if "calidez" in datos and datos["calidez"] is not None:
            calidez = float(datos["calidez"])
            if 0.0 <= calidez <= 1.0:
                valores["calidez"] = calidez
        elif valores["color"] == "#FF8C00":
            valores["calidez"] = 1.0
    except (OSError, ValueError, TypeError):
        pass
    return valores


def guardar_configuracion(opacidad, color, direccion, calidez):
    """Persiste el perfil actual de forma silenciosa en %LOCALAPPDATA%\\Brillo\\config.json."""
    try:
        contenido = {
            "opacidad": round(max(0.0, min(OPACIDAD_MAXIMA, float(opacidad))), 4),
            "color": color,
            "direccion": direccion,
            "calidez": round(max(0.0, min(1.0, float(calidez))), 4),
        }
        escribir_json_atomico(ARCHIVO_CONFIG, contenido)
    except OSError:
        pass


def guardar_estado_vivo(activo, opacidad, color, direccion, calidez, pausada):
    """Publica el estado en vivo en %LOCALAPPDATA%\\Brillo\\estado.json para integraciones locales (MCP)."""
    try:
        contenido = {
            "activo": bool(activo),
            "pid": os.getpid() if activo else None,
            "opacidad_porcentaje": round(max(0.0, min(OPACIDAD_MAXIMA, float(opacidad))) * 100),
            "calidez_porcentaje": round(max(0.0, min(1.0, float(calidez))) * 100),
            "color": color,
            "direccion": direccion,
            "pausado": bool(pausada),
            "actualizado": datetime.now().isoformat(timespec="seconds"),
        }
        escribir_json_atomico(ARCHIVO_ESTADO, contenido)
    except OSError:
        pass


# ---------------- CLASE 1: CAPA DE OSCURECIMIENTO ----------------
class CapaOscurecimiento(tk.Toplevel):
    """Capa que cubre toda la pantalla, con oscurecimiento uniforme o en degradado, sin interceptar clics."""

    def __init__(self, ventana_raiz, opacidad=OPACIDAD_INICIAL, color=COLOR_INICIAL, direccion=UNIFORME):
        super().__init__(ventana_raiz)
        self.ventana_raiz = ventana_raiz
        self.opacidad_actual = opacidad
        self.color_actual = color
        self.direccion_actual = direccion
        self.pausada = False
        self.oculta_temporalmente = False
        self.identificador_ventana = None

        # Caché persistente de recursos GDI (se recrea solo al cambiar resolución o monitores)
        self._dc_memoria = None
        self._mapa_de_bits = None
        self._mapa_de_bits_anterior = None
        self._direccion_pixeles = ctypes.c_void_p()
        self._tamano_superficie = (0, 0)
        self._superficie_cargada = False
        self._ultimo_alfa = None
        self._id_sondeo_pantalla = None

        (
            self.origen_horizontal,
            self.origen_vertical,
            self.ancho,
            self.alto,
        ) = self._leer_metricas_pantalla()

        # Ventana sin bordes, siempre visible sobre el resto. Nace diminuta y fuera de la pantalla
        # para que no se vea un destello negro antes de pintarse con transparencia.
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.geometry("1x1+-32000+-32000")

        self.bind("<Destroy>", self._al_destruir)

        # Inicialización determinista (sin espera fija de 150 ms)
        self.update_idletasks()
        self._preparar_ventana()
        self._programar_sondeo_pantalla()

    @staticmethod
    def _leer_metricas_pantalla():
        """Lee origen y dimensiones de toda la pantalla virtual (todos los monitores)."""
        return (
            usuario32.GetSystemMetrics(METRICA_ORIGEN_HORIZONTAL_VIRTUAL),
            usuario32.GetSystemMetrics(METRICA_ORIGEN_VERTICAL_VIRTUAL),
            usuario32.GetSystemMetrics(METRICA_ANCHO_VIRTUAL),
            usuario32.GetSystemMetrics(METRICA_ALTO_VIRTUAL),
        )

    def _preparar_ventana(self):
        """Activa transparencia por píxel, paso de clics, exclusión de capturas y pinta la capa."""
        if not self.winfo_exists():
            return
        hwnd = obtener_ventana_raiz(self.winfo_id())
        if not hwnd:
            return
        self.identificador_ventana = hwnd

        estilo_actual = usuario32.GetWindowLongW(hwnd, INDICE_ESTILO_EXTENDIDO)
        nuevo_estilo = (
            estilo_actual
            | BANDERA_VENTANA_EN_CAPAS
            | BANDERA_TRANSPARENTE_A_CLICS
            | BANDERA_HERRAMIENTA
            | BANDERA_SIN_ACTIVAR
        )
        usuario32.SetWindowLongW(hwnd, INDICE_ESTILO_EXTENDIDO, nuevo_estilo)

        # Excluir la capa de capturas de pantalla y pantallas compartidas (Windows 10 2004+)
        usuario32.SetWindowDisplayAffinity(hwnd, EXCLUIR_DE_CAPTURA)

        self._actualizar_superficie()

    def _programar_sondeo_pantalla(self):
        """Comprueba periódicamente cambios de resolución o conexión/desconexión de monitores."""
        if not self.winfo_exists():
            return
        self._id_sondeo_pantalla = self.after(INTERVALO_VERIFICAR_PANTALLA_MS, self._verificar_cambio_pantalla)

    def _verificar_cambio_pantalla(self):
        """Actualiza la superficie automáticamente si cambia la topología de monitores."""
        self._id_sondeo_pantalla = None
        if not self.winfo_exists():
            return
        nuevas_metricas = self._leer_metricas_pantalla()
        if nuevas_metricas != (self.origen_horizontal, self.origen_vertical, self.ancho, self.alto):
            self.origen_horizontal, self.origen_vertical, self.ancho, self.alto = nuevas_metricas
            if self.ancho > 0 and self.alto > 0:
                self._actualizar_superficie()
        self._programar_sondeo_pantalla()

    def _alfa_efectivo(self):
        """Calcula el byte alfa (0–255) considerando pausa y ocultamiento temporal."""
        if self.pausada or self.oculta_temporalmente:
            return 0
        opacidad = max(0.0, min(OPACIDAD_MAXIMA, self.opacidad_actual))
        return round(255 * opacidad)

    def cambiar_opacidad(self, opacidad):
        """Actualiza la intensidad usando alfa_constante sin regenerar píxeles."""
        self.opacidad_actual = max(0.0, min(OPACIDAD_MAXIMA, float(opacidad)))
        self._actualizar_alfa_rapido()

    def cambiar_color(self, color_hexadecimal):
        """Aplica un nuevo color reconstruyendo la superficie base una sola vez."""
        if color_hexadecimal == self.color_actual and self._superficie_cargada:
            return
        self.color_actual = color_hexadecimal
        self._actualizar_superficie()

    def cambiar_direccion(self, direccion):
        """Aplica una de las DIRECCIONES reconstruyendo la superficie base una sola vez."""
        self.direccion_actual = direccion
        self._actualizar_superficie()

    def establecer_pausa(self, pausada):
        """Pausa o reanuda la capa sin perder la opacidad configurada."""
        self.pausada = bool(pausada)
        self._actualizar_alfa_rapido()

    def establecer_oculta_temporal(self, oculta):
        """Oculta temporalmente la capa (por ejemplo, al abrir el selector de color)."""
        self.oculta_temporalmente = bool(oculta)
        self._actualizar_alfa_rapido()

    def _liberar_superficie(self):
        """Libera de forma segura los objetos GDI cacheados."""
        if self._dc_memoria and self._mapa_de_bits_anterior:
            graficos32.SelectObject(self._dc_memoria, self._mapa_de_bits_anterior)
            self._mapa_de_bits_anterior = None
        if self._mapa_de_bits:
            graficos32.DeleteObject(self._mapa_de_bits)
            self._mapa_de_bits = None
        if self._dc_memoria:
            graficos32.DeleteDC(self._dc_memoria)
            self._dc_memoria = None
        self._direccion_pixeles = ctypes.c_void_p()
        self._tamano_superficie = (0, 0)
        self._superficie_cargada = False

    def _asegurar_superficie(self):
        """Crea o reutiliza el DIBSection y CompatibleDC para las dimensiones actuales."""
        if self.ancho <= 0 or self.alto <= 0:
            return False
        if (
            self._tamano_superficie == (self.ancho, self.alto)
            and self._dc_memoria
            and self._mapa_de_bits
            and self._direccion_pixeles.value
        ):
            return True

        self._liberar_superficie()

        encabezado = EncabezadoMapaDeBits(
            tamano_estructura=ctypes.sizeof(EncabezadoMapaDeBits),
            ancho=self.ancho,
            alto=-self.alto,  # Negativo: la imagen se recorre de arriba hacia abajo
            planos=1,
            bits_por_pixel=32,
        )

        contexto_pantalla = usuario32.GetDC(None)
        if not contexto_pantalla:
            registrar_mensaje_log(f"GetDC falló (error {ctypes.get_last_error()}).")
            return False

        contexto_memoria = None
        mapa_de_bits = None
        anterior = None
        direccion_pixeles = ctypes.c_void_p()
        exito = False
        try:
            contexto_memoria = graficos32.CreateCompatibleDC(contexto_pantalla)
            if not contexto_memoria:
                registrar_mensaje_log(f"CreateCompatibleDC falló (error {ctypes.get_last_error()}).")
                return False

            mapa_de_bits = graficos32.CreateDIBSection(
                contexto_memoria,
                ctypes.byref(encabezado),
                0,
                ctypes.byref(direccion_pixeles),
                None,
                0,
            )
            if not mapa_de_bits or not direccion_pixeles.value:
                registrar_mensaje_log(f"CreateDIBSection falló (error {ctypes.get_last_error()}).")
                return False

            anterior = graficos32.SelectObject(contexto_memoria, mapa_de_bits)
            if not anterior:
                registrar_mensaje_log(f"SelectObject falló (error {ctypes.get_last_error()}).")
                return False

            self._dc_memoria = contexto_memoria
            self._mapa_de_bits = mapa_de_bits
            self._mapa_de_bits_anterior = anterior
            self._direccion_pixeles = direccion_pixeles
            self._tamano_superficie = (self.ancho, self.alto)
            exito = True
            return True
        finally:
            usuario32.ReleaseDC(None, contexto_pantalla)
            if not exito:
                if contexto_memoria and anterior:
                    graficos32.SelectObject(contexto_memoria, anterior)
                if mapa_de_bits:
                    graficos32.DeleteObject(mapa_de_bits)
                if contexto_memoria:
                    graficos32.DeleteDC(contexto_memoria)

    def _generar_pixeles_base(self):
        """Arma la superficie base en BGRA premultiplicado a intensidad 1.0 (la opacidad global va en alfa_constante)."""
        rojo = int(self.color_actual[1:3], 16)
        verde = int(self.color_actual[3:5], 16)
        azul = int(self.color_actual[5:7], 16)

        if self.direccion_actual == UNIFORME:
            return bytes((azul, verde, rojo, 255)) * (self.ancho * self.alto)

        def pixel_con_factor(factor):
            alfa = round(255 * factor)
            return bytes((azul * alfa // 255, verde * alfa // 255, rojo * alfa // 255, alfa))

        es_vertical = self.direccion_actual in (ARRIBA_HACIA_ABAJO, ABAJO_HACIA_ARRIBA)
        largo = self.alto if es_vertical else self.ancho
        divisor = max(largo - 1, 1)

        # El factor baja en línea recta desde 1.0 (borde oscuro) hasta 0.0 (borde opuesto)
        factores = [1.0 - posicion / divisor for posicion in range(largo)]
        if self.direccion_actual in (ABAJO_HACIA_ARRIBA, DERECHA_HACIA_IZQUIERDA):
            factores.reverse()

        if es_vertical:
            return b"".join(pixel_con_factor(factor) * self.ancho for factor in factores)
        fila = b"".join(pixel_con_factor(factor) for factor in factores)
        return fila * self.alto

    def _subir_dc_a_ventana(self, alfa):
        """Sube el DC cacheado completo a Windows mediante UpdateLayeredWindow."""
        contexto_pantalla = usuario32.GetDC(None)
        if not contexto_pantalla:
            return False
        try:
            posicion_destino = wintypes.POINT(self.origen_horizontal, self.origen_vertical)
            tamano = wintypes.SIZE(self.ancho, self.alto)
            posicion_origen = wintypes.POINT(0, 0)
            mezcla = FuncionDeMezcla(operacion=0, banderas=0, alfa_constante=alfa, formato_alfa=ALFA_DEL_ORIGEN)

            ctypes.set_last_error(0)
            ok = usuario32.UpdateLayeredWindow(
                self.identificador_ventana,
                contexto_pantalla,
                ctypes.byref(posicion_destino),
                ctypes.byref(tamano),
                self._dc_memoria,
                ctypes.byref(posicion_origen),
                0,
                ctypes.byref(mezcla),
                ACTUALIZAR_CON_ALFA,
            )
            if not ok:
                registrar_mensaje_log(f"UpdateLayeredWindow (superficie) falló (error {ctypes.get_last_error()}).")
                return False
            self._superficie_cargada = True
            self._ultimo_alfa = alfa
            return True
        finally:
            usuario32.ReleaseDC(None, contexto_pantalla)

    def _actualizar_superficie(self):
        """Rellena el mapa de bits cacheado y lo entrega a Windows (solo al cambiar color, dirección o monitor)."""
        if self.identificador_ventana is None:
            return
        if not self._asegurar_superficie():
            return

        pixeles = self._generar_pixeles_base()
        esperado = self.ancho * self.alto * 4
        if len(pixeles) != esperado or not self._direccion_pixeles.value:
            return

        ctypes.memmove(self._direccion_pixeles, pixeles, esperado)
        self._subir_dc_a_ventana(self._alfa_efectivo())

    def _actualizar_alfa_rapido(self):
        """Actualiza solo alfa_constante al arrastrar el deslizador (0 bytes asignados, sin bucles)."""
        if self.identificador_ventana is None:
            return
        alfa = self._alfa_efectivo()
        if self._superficie_cargada and alfa == self._ultimo_alfa:
            return
        if not self._superficie_cargada:
            self._actualizar_superficie()
            return

        mezcla = FuncionDeMezcla(operacion=0, banderas=0, alfa_constante=alfa, formato_alfa=ALFA_DEL_ORIGEN)
        ctypes.set_last_error(0)
        ok = usuario32.UpdateLayeredWindow(
            self.identificador_ventana,
            None,
            None,
            None,
            None,
            None,
            0,
            ctypes.byref(mezcla),
            ACTUALIZAR_CON_ALFA,
        )
        if ok:
            self._ultimo_alfa = alfa
        else:
            # Respaldo usando el DC ya cacheado (tampoco regenera píxeles ni hace memmove)
            self._subir_dc_a_ventana(alfa)

    def _al_destruir(self, evento):
        """Cancela temporizadores y libera recursos GDI al cerrar la capa."""
        if evento.widget is not self:
            return
        if self._id_sondeo_pantalla is not None:
            try:
                self.after_cancel(self._id_sondeo_pantalla)
            except tk.TclError:
                pass
            self._id_sondeo_pantalla = None
        self._liberar_superficie()


# ---------------- CLASE 2: PANEL DE CONTROL ----------------
class PanelDeControl(ttk.Window):
    """Ventana principal con controles de oscuridad, calidez (Negro ↔ Ámbar), dirección y color."""

    def __init__(self):
        super().__init__(themename="darkly")
        # Iniciar oculto para configurar posición, tema oscuro e ícono sin parpadeo inicial
        self.withdraw()
        self.title(TITULO_VENTANA)
        self.resizable(False, False)
        self.attributes('-topmost', True)

        self._id_guardado_config = None
        self._id_aplicar_calidez = None
        self._id_sondeo_comandos = None
        self._actualizando_ui = False
        self._icono_tk = None
        self._hicon_pequeno = None
        self._hicon_grande = None
        self._config_inicial = cargar_configuracion()
        self.calidez_actual = self._config_inicial["calidez"]

        # Crear la capa vinculada a esta ventana como propietaria
        self.capa = CapaOscurecimiento(
            self,
            opacidad=self._config_inicial["opacidad"],
            color=self._config_inicial["color"],
            direccion=self._config_inicial["direccion"],
        )

        self._construir_interfaz()
        self._centrar_en_pantalla()
        self._oscurecer_barra_de_titulo()
        self._aplicar_icono_ventana()

        # Mantener siempre el panel por encima de la capa de oscurecimiento
        self.bind("<FocusIn>", lambda _e: self._mantener_capa_debajo())
        self.bind("<Map>", lambda _e: self._mantener_capa_debajo())
        self.bind("<Escape>", lambda _e: self.iconify())
        self.protocol("WM_DELETE_WINDOW", self._cerrar_aplicacion)

        self.deiconify()
        self._aplicar_icono_win32()
        self._mantener_capa_debajo()
        self._publicar_estado_vivo(activo=True)
        self._programar_sondeo_comandos()

    def report_callback_exception(self, exc, val, tb):
        """Captura errores dentro de eventos de Tkinter y los guarda en error.log."""
        registrar_excepcion("callback de interfaz", exc, val, tb, mostrar_alerta=False)

    def _aplicar_icono_ventana(self):
        """Reemplaza el ícono por defecto de ttkbootstrap en barra de título, Alt+Tab y barra de tareas."""
        if not ARCHIVO_ICONO.exists():
            return
        try:
            with Image.open(ARCHIVO_ICONO) as img:
                imagen_rgba = img.convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
            self._icono_tk = ImageTk.PhotoImage(imagen_rgba)
            self.iconphoto(True, self._icono_tk)
        except Exception as exc:
            registrar_mensaje_log(f"No se pudo aplicar iconphoto: {exc}")
        try:
            self.iconbitmap(str(ARCHIVO_ICONO))
        except tk.TclError:
            pass
        self._aplicar_icono_win32()

    def _aplicar_icono_win32(self):
        """Envía WM_SETICON (pequeño y grande) directamente al HWND raíz de Windows."""
        if not ARCHIVO_ICONO.exists():
            return
        self.update_idletasks()
        hwnd = obtener_ventana_raiz(self.winfo_id())
        if not hwnd:
            return
        ruta_str = str(ARCHIVO_ICONO)
        if not self._hicon_pequeno:
            self._hicon_pequeno = usuario32.LoadImageW(None, ruta_str, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        if not self._hicon_grande:
            self._hicon_grande = usuario32.LoadImageW(None, ruta_str, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
        if self._hicon_pequeno:
            usuario32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, self._hicon_pequeno)
        if self._hicon_grande:
            usuario32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, self._hicon_grande)

    def _liberar_iconos_win32(self):
        for attr in ("_hicon_pequeno", "_hicon_grande"):
            hicon = getattr(self, attr, None)
            if hicon:
                usuario32.DestroyIcon(hicon)
                setattr(self, attr, None)

    def _oscurecer_barra_de_titulo(self):
        """Pide a Windows que dibuje la barra de título en modo oscuro (con respaldo para Win10 < 20H1)."""
        self.update_idletasks()
        hwnd = obtener_ventana_raiz(self.winfo_id())
        if not hwnd:
            return
        activar = ctypes.c_int(1)
        resultado = administrador_ventanas.DwmSetWindowAttribute(
            hwnd, ATRIBUTO_MODO_OSCURO, ctypes.byref(activar), ctypes.sizeof(activar)
        )
        if resultado != 0:
            administrador_ventanas.DwmSetWindowAttribute(
                hwnd, ATRIBUTO_MODO_OSCURO_LEGADO, ctypes.byref(activar), ctypes.sizeof(activar)
            )

    def _mantener_capa_debajo(self):
        """Coloca la capa inmediatamente detrás del panel en el orden Z para que no lo oscurezca."""
        if not self.winfo_exists() or not getattr(self, "capa", None):
            return
        hwnd_capa = self.capa.identificador_ventana
        hwnd_panel = obtener_ventana_raiz(self.winfo_id())
        if hwnd_capa and hwnd_panel:
            usuario32.SetWindowPos(hwnd_capa, hwnd_panel, 0, 0, 0, 0, POSICION_SIN_CAMBIOS)

    def _centrar_en_pantalla(self):
        """Ubica el panel en el centro de la pantalla principal según el tamaño que piden sus controles."""
        self.update_idletasks()
        ancho_panel = self.winfo_reqwidth()
        alto_panel = self.winfo_reqheight()
        posicion_horizontal = (self.winfo_screenwidth() - ancho_panel) // 2
        posicion_vertical = (self.winfo_screenheight() - alto_panel) // 2
        self.geometry(f"+{posicion_horizontal}+{posicion_vertical}")

    def _construir_interfaz(self):
        """Crea y organiza todos los elementos visuales del panel de control."""
        contenedor = ttk.Frame(self, padding=15)
        contenedor.pack(fill='both', expand=True)

        opacidad_pct = round(self._config_inicial["opacidad"] * 100)
        calidez_pct = round(self.calidez_actual * 100)
        color_inicial = self._config_inicial["color"]
        direccion_inicial = self._config_inicial["direccion"]

        # --- Sección 1: Deslizador de Intensidad (Oscuridad) ---
        cabecera_intensidad = ttk.Frame(contenedor)
        cabecera_intensidad.pack(fill='x')
        ttk.Label(cabecera_intensidad, text="Oscuridad (Intensidad):", font=('', 10, 'bold')).pack(side='left')
        self.etiqueta_porcentaje = ttk.Label(
            cabecera_intensidad, text=f"{opacidad_pct}%", font=('', 10, 'bold'), bootstyle="info"
        )
        self.etiqueta_porcentaje.pack(side='right')

        self.deslizador_opacidad = ttk.Scale(
            contenedor,
            from_=0,
            to=OPACIDAD_MAXIMA * 100,
            value=opacidad_pct,
            orient='horizontal',
            length=310,
            command=self._al_mover_deslizador,
            bootstyle="info",
        )
        self.deslizador_opacidad.pack(fill='x', pady=(4, 14))

        # --- Sección 2: Mezcla Negro ↔ Ámbar (Calidez) ---
        cabecera_calidez = ttk.Frame(contenedor)
        cabecera_calidez.pack(fill='x')
        ttk.Label(cabecera_calidez, text="Calidez (Negro ↔ Ámbar):", font=('', 10, 'bold')).pack(side='left')
        self.etiqueta_calidez = ttk.Label(
            cabecera_calidez, text=f"{calidez_pct}%", font=('', 10, 'bold'), bootstyle="warning"
        )
        self.etiqueta_calidez.pack(side='right')

        self.deslizador_calidez = ttk.Scale(
            contenedor,
            from_=0,
            to=100,
            value=calidez_pct,
            orient='horizontal',
            length=310,
            command=self._al_mover_calidez,
            bootstyle="warning",
        )
        self.deslizador_calidez.pack(fill='x', pady=(4, 14))

        # --- Sección 3: Dirección del oscurecimiento ---
        ttk.Label(contenedor, text="Dirección (lado oscuro → lado claro):", font=('', 10, 'bold')).pack(anchor='w')

        self.selector_direccion = ttk.Combobox(contenedor, values=DIRECCIONES, state="readonly")
        self.selector_direccion.set(direccion_inicial)
        self.selector_direccion.bind("<<ComboboxSelected>>", self._al_cambiar_direccion)
        self.selector_direccion.pack(fill='x', pady=(4, 14))

        # --- Sección 4: Selector de Color libre ---
        ttk.Button(
            contenedor,
            text="Elegir Otro Color Personalizado",
            command=self._elegir_color,
            bootstyle="light-outline",
        ).pack(fill='x')

        # Rectángulo visual con borde sutil para distinguir incluso el negro puro sobre tema oscuro
        self.muestra_color = tk.Frame(
            contenedor,
            bg=color_inicial,
            height=24,
            highlightthickness=1,
            highlightbackground="#666666",
        )
        self.muestra_color.pack(fill='x', pady=(6, 14))

        # --- Sección 5: Modos Rápidos (Preajustes) ---
        ttk.Label(contenedor, text="Modos Rápidos:", font=('', 10, 'bold')).pack(anchor='w')

        contenedor_preajustes = ttk.Frame(contenedor)
        contenedor_preajustes.pack(fill='x', pady=(4, 14))
        for col in range(3):
            contenedor_preajustes.columnconfigure(col, weight=1)

        ttk.Button(
            contenedor_preajustes,
            text="Noche",
            command=lambda: self._aplicar_calidez_directa(0.0),
            bootstyle="light-outline",
        ).grid(row=0, column=0, sticky='ew', padx=(0, 4))

        ttk.Button(
            contenedor_preajustes,
            text="Noche Cálida",
            command=lambda: self._aplicar_calidez_directa(CALIDEZ_NOCHE_CALIDA),
            bootstyle="warning",
        ).grid(row=0, column=1, sticky='ew', padx=(0, 4))

        ttk.Button(
            contenedor_preajustes,
            text="Ámbar",
            command=lambda: self._aplicar_calidez_directa(1.0),
            bootstyle="warning-outline",
        ).grid(row=0, column=2, sticky='ew')

        # --- Acciones inferiores: Pausar y Salir ---
        contenedor_acciones = ttk.Frame(contenedor)
        contenedor_acciones.pack(fill='x')
        contenedor_acciones.columnconfigure(0, weight=1)
        contenedor_acciones.columnconfigure(1, weight=1)

        self.boton_pausa = ttk.Button(
            contenedor_acciones,
            text="Pausar Filtro",
            command=self._alternar_pausa,
            bootstyle="secondary",
        )
        self.boton_pausa.grid(row=0, column=0, sticky='ew', padx=(0, 4))

        ttk.Button(
            contenedor_acciones,
            text="Salir y Cerrar",
            command=self._cerrar_aplicacion,
            bootstyle="danger",
        ).grid(row=0, column=1, sticky='ew')

    def _publicar_estado_vivo(self, activo=True):
        guardar_estado_vivo(
            activo=activo,
            opacidad=self.capa.opacidad_actual,
            color=self.capa.color_actual,
            direccion=self.capa.direccion_actual,
            calidez=self.calidez_actual,
            pausada=self.capa.pausada,
        )

    def _programar_guardado_config(self):
        """Guarda la configuración tras una breve pausa para evitar escrituras excesivas al arrastrar."""
        if self._id_guardado_config is not None:
            try:
                self.after_cancel(self._id_guardado_config)
            except tk.TclError:
                pass
        self._id_guardado_config = self.after(300, self._ejecutar_guardado_config)

    def _ejecutar_guardado_config(self):
        self._id_guardado_config = None
        guardar_configuracion(
            self.capa.opacidad_actual,
            self.capa.color_actual,
            self.capa.direccion_actual,
            self.calidez_actual,
        )
        self._publicar_estado_vivo(activo=True)

    def _al_mover_deslizador(self, valor_como_texto):
        """Convierte el valor del deslizador (0–90) a opacidad (0.0–0.9) y actualiza sin lag."""
        if self._actualizando_ui:
            return
        porcentaje = float(valor_como_texto)
        self.etiqueta_porcentaje.configure(text=f"{round(porcentaje)}%")
        self.capa.cambiar_opacidad(porcentaje / 100.0)
        self._programar_guardado_config()

    def _al_mover_calidez(self, valor_como_texto):
        """Mezcla suavemente entre Negro (#000000) y Ámbar (#FF8C00) con coalescencia ligera."""
        if self._actualizando_ui:
            return
        calidez = float(valor_como_texto) / 100.0
        self.calidez_actual = calidez
        color = color_desde_calidez(calidez)
        self.etiqueta_calidez.configure(text=f"{round(calidez * 100)}%")
        self.muestra_color.configure(bg=color)

        # Limitar reconstrucción de superficie a ~33 fps mientras se arrastra el deslizador
        if self._id_aplicar_calidez is not None:
            try:
                self.after_cancel(self._id_aplicar_calidez)
            except tk.TclError:
                pass
        self._id_aplicar_calidez = self.after(25, lambda c=color: self._aplicar_color_calidez(c))

    def _aplicar_color_calidez(self, color_hexadecimal):
        self._id_aplicar_calidez = None
        self.capa.cambiar_color(color_hexadecimal)
        self._mantener_capa_debajo()
        self._programar_guardado_config()

    def _aplicar_calidez_directa(self, calidez):
        """Aplica inmediatamente un preajuste de la escala Negro ↔ Ámbar."""
        if self._id_aplicar_calidez is not None:
            try:
                self.after_cancel(self._id_aplicar_calidez)
            except tk.TclError:
                pass
            self._id_aplicar_calidez = None

        self.calidez_actual = max(0.0, min(1.0, float(calidez)))
        color = color_desde_calidez(self.calidez_actual)
        self._actualizando_ui = True
        try:
            self.deslizador_calidez.set(round(self.calidez_actual * 100))
        finally:
            self._actualizando_ui = False
        self.etiqueta_calidez.configure(text=f"{round(self.calidez_actual * 100)}%")
        self._aplicar_color(color)

    def _aplicar_opacidad_directa(self, opacidad):
        """Actualiza tanto el deslizador de opacidad como la capa desde comandos externos (MCP)."""
        opacidad_clamped = max(0.0, min(OPACIDAD_MAXIMA, float(opacidad)))
        porcentaje = round(opacidad_clamped * 100)
        self._actualizando_ui = True
        try:
            self.deslizador_opacidad.set(porcentaje)
        finally:
            self._actualizando_ui = False
        self.etiqueta_porcentaje.configure(text=f"{porcentaje}%")
        self.capa.cambiar_opacidad(opacidad_clamped)

    def _al_cambiar_direccion(self, _evento):
        """Aplica la dirección elegida y guarda la preferencia."""
        self.capa.cambiar_direccion(self.selector_direccion.get())
        self._mantener_capa_debajo()
        self._ejecutar_guardado_config()

    def _establecer_pausa_ui(self, pausada):
        self.capa.establecer_pausa(pausada)
        if self.capa.pausada:
            self.boton_pausa.configure(text="Reanudar Filtro", bootstyle="success")
        else:
            self.boton_pausa.configure(text="Pausar Filtro", bootstyle="secondary")
            self._mantener_capa_debajo()
        self._publicar_estado_vivo(activo=True)

    def _alternar_pausa(self):
        """Pausa o reanuda el oscurecimiento conservando la configuración."""
        self._establecer_pausa_ui(not self.capa.pausada)

    def _elegir_color(self):
        """Oculta brevemente la capa para elegir el color real sin tintado y luego lo aplica."""
        self.capa.establecer_oculta_temporal(True)
        try:
            _, color_hexadecimal = colorchooser.askcolor(
                color=self.capa.color_actual,
                title="Elegir Color de Oscurecimiento",
                parent=self,
            )
        finally:
            self.capa.establecer_oculta_temporal(False)
            self._mantener_capa_debajo()

        if color_hexadecimal:  # Es None si el usuario cancela el diálogo
            self.etiqueta_calidez.configure(text="Personalizado")
            self._aplicar_color(color_hexadecimal.upper())

    def _aplicar_color(self, color_hexadecimal):
        """Aplica un color a la capa, actualiza la muestra visual y guarda la configuración."""
        self.muestra_color.configure(bg=color_hexadecimal)
        self.capa.cambiar_color(color_hexadecimal)
        self._mantener_capa_debajo()
        self._ejecutar_guardado_config()

    # ---------------- CANAL IPC LOCAL PARA SERVIDOR MCP ----------------
    def _programar_sondeo_comandos(self):
        if not self.winfo_exists():
            return
        self._id_sondeo_comandos = self.after(INTERVALO_VERIFICAR_COMANDOS_MS, self._procesar_comando_externo)

    def _procesar_comando_externo(self):
        self._id_sondeo_comandos = None
        if not self.winfo_exists():
            return
        if ARCHIVO_COMANDO.exists():
            try:
                texto = ARCHIVO_COMANDO.read_text(encoding="utf-8")
                ARCHIVO_COMANDO.unlink(missing_ok=True)
                orden = json.loads(texto)
                if isinstance(orden, dict):
                    if self._ejecutar_orden_ipc(orden):
                        return  # La orden cerró la aplicación
            except (OSError, ValueError, TypeError) as exc:
                registrar_mensaje_log(f"Error procesando comando IPC: {exc}")
        self._programar_sondeo_comandos()

    def _ejecutar_orden_ipc(self, orden):
        accion = orden.get("accion")
        if accion == "cerrar":
            self._cerrar_aplicacion()
            return True

        if "opacidad_porcentaje" in orden and orden["opacidad_porcentaje"] is not None:
            self._aplicar_opacidad_directa(float(orden["opacidad_porcentaje"]) / 100.0)

        if "calidez_porcentaje" in orden and orden["calidez_porcentaje"] is not None:
            self._aplicar_calidez_directa(float(orden["calidez_porcentaje"]) / 100.0)
        elif "color" in orden and orden["color"]:
            color = str(orden["color"]).upper()
            if PATRON_COLOR_HEX.match(color):
                self.etiqueta_calidez.configure(text="Personalizado")
                self._aplicar_color(color)

        if "direccion" in orden and orden["direccion"] in DIRECCIONES:
            self.selector_direccion.set(orden["direccion"])
            self.capa.cambiar_direccion(orden["direccion"])

        if "pausado" in orden and orden["pausado"] is not None:
            self._establecer_pausa_ui(bool(orden["pausado"]))

        self._mantener_capa_debajo()
        self._ejecutar_guardado_config()
        return False

    def _cerrar_aplicacion(self):
        """Guarda la configuración final, marca estado inactivo y cierra limpiamente."""
        for attr in ("_id_guardado_config", "_id_aplicar_calidez", "_id_sondeo_comandos"):
            aid = getattr(self, attr, None)
            if aid is not None:
                try:
                    self.after_cancel(aid)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        guardar_configuracion(
            self.capa.opacidad_actual,
            self.capa.color_actual,
            self.capa.direccion_actual,
            self.calidez_actual,
        )
        self._publicar_estado_vivo(activo=False)
        self._liberar_iconos_win32()
        self.destroy()


# ---------------- SERVIDOR MCP LOCAL (JSON-RPC 2.0 SOBRE STDIO) ----------------
MCP_PROTOCOL_VERSION = "2024-11-05"
MODOS_RAPIDOS_MCP = {
    "noche": 0,
    "noche_calida": round(CALIDEZ_NOCHE_CALIDA * 100),
    "ambar": 100,
}

HERRAMIENTAS_MCP = [
    {
        "name": "obtener_estado",
        "description": "Obtiene el estado actual del filtro de brillo de pantalla (activo, oscuridad, calidez Negro-Ámbar, color, dirección y pausa).",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "ajustar_brillo",
        "description": "Ajusta la oscuridad (0-90%), la calidez Negro ↔ Ámbar (0-100%), un color hexadecimal personalizado y/o la dirección del degradado. Inicia el filtro automáticamente si estaba cerrado.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "opacidad_porcentaje": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 90,
                    "description": "Nivel de oscuridad de 0 (transparente) a 90 (máximo permitido).",
                },
                "calidez_porcentaje": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Mezcla entre Negro (0) y Ámbar (100). 45 corresponde a Noche Cálida.",
                },
                "color": {
                    "type": "string",
                    "pattern": "^#[0-9A-Fa-f]{6}$",
                    "description": "Color hexadecimal personalizado (#RRGGBB). Se ignora si se indica calidez_porcentaje.",
                },
                "direccion": {
                    "type": "string",
                    "enum": list(DIRECCIONES),
                    "description": "Uniforme o degradado desde un borde de la pantalla.",
                },
                "iniciar_si_cerrado": {
                    "type": "boolean",
                    "default": True,
                    "description": "Si es true y el programa no está abierto, lo inicia automáticamente.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "aplicar_modo",
        "description": "Aplica uno de los modos rápidos: 'noche' (negro puro), 'noche_calida' (mezcla equilibrada Negro+Ámbar) o 'ambar' (modo lectura).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "modo": {
                    "type": "string",
                    "enum": ["noche", "noche_calida", "ambar"],
                    "description": "Modo predefinido a aplicar.",
                },
                "opacidad_porcentaje": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 90,
                    "description": "Opcional: ajustar también el porcentaje de oscuridad.",
                },
            },
            "required": ["modo"],
            "additionalProperties": False,
        },
    },
    {
        "name": "pausar_filtro",
        "description": "Pausa o reanuda temporalmente el filtro de pantalla sin perder la configuración.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pausado": {
                    "type": "boolean",
                    "description": "true para pausar (pantalla normal), false para reanudar el filtro.",
                },
            },
            "required": ["pausado"],
            "additionalProperties": False,
        },
    },
    {
        "name": "cerrar_filtro",
        "description": "Cierra limpiamente la ventana y el filtro de Control Brillo de Pantalla.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
]


def _leer_estado_para_mcp():
    activa = instancia_gui_activa()
    config = cargar_configuracion()
    base = {
        "activo": activa,
        "opacidad_porcentaje": round(config["opacidad"] * 100),
        "calidez_porcentaje": round(config["calidez"] * 100),
        "color": config["color"],
        "direccion": config["direccion"],
        "pausado": False,
    }
    try:
        if ARCHIVO_ESTADO.exists():
            datos = json.loads(ARCHIVO_ESTADO.read_text(encoding="utf-8"))
            if isinstance(datos, dict):
                base.update(datos)
                base["activo"] = activa
    except (OSError, ValueError, TypeError):
        pass
    return base


def _iniciar_gui_en_segundo_plano():
    """Lanza la ventana GUI sin consola desde el proceso MCP (compatible con .exe y .py)."""
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if getattr(sys, "frozen", False):
        ruta_actual = Path(sys.executable)
        ruta_gui = ruta_actual.with_name("ControlBrilloDePantalla.exe")
        comando = [str(ruta_gui if ruta_gui.exists() else ruta_actual)]
    else:
        ejecutable = Path(sys.executable)
        pythonw = ejecutable.with_name("pythonw.exe")
        comando = [str(pythonw if pythonw.exists() else ejecutable), str(Path(__file__).resolve())]
    proc = subprocess.Popen(comando, creationflags=flags, close_fds=True)
    # Esperar hasta que la GUI termine de inicializar y publique su estado vivo con su PID
    for _ in range(60):
        if instancia_gui_activa() and ARCHIVO_ESTADO.exists():
            try:
                datos = json.loads(ARCHIVO_ESTADO.read_text(encoding="utf-8"))
                if datos.get("activo") and datos.get("pid") == proc.pid:
                    return True
            except (OSError, ValueError):
                pass
        time.sleep(0.1)
    return instancia_gui_activa()


def _enviar_comando_a_gui(orden, iniciar_si_cerrado=False):
    if not instancia_gui_activa():
        if not iniciar_si_cerrado:
            return {"ok": False, "mensaje": "Control Brillo de Pantalla no está abierto.", "estado": _leer_estado_para_mcp()}
        # Guardar preferencias iniciales en config.json antes de lanzar la GUI
        cfg = cargar_configuracion()
        if "opacidad_porcentaje" in orden and orden["opacidad_porcentaje"] is not None:
            cfg["opacidad"] = max(0.0, min(OPACIDAD_MAXIMA, float(orden["opacidad_porcentaje"]) / 100.0))
        if "calidez_porcentaje" in orden and orden["calidez_porcentaje"] is not None:
            cfg["calidez"] = max(0.0, min(1.0, float(orden["calidez_porcentaje"]) / 100.0))
            cfg["color"] = color_desde_calidez(cfg["calidez"])
        elif "color" in orden and orden["color"] and PATRON_COLOR_HEX.match(str(orden["color"])):
            cfg["color"] = str(orden["color"]).upper()
        if "direccion" in orden and orden["direccion"] in DIRECCIONES:
            cfg["direccion"] = orden["direccion"]
        guardar_configuracion(cfg["opacidad"], cfg["color"], cfg["direccion"], cfg["calidez"])
        iniciada = _iniciar_gui_en_segundo_plano()
        if not iniciada:
            return {"ok": False, "mensaje": "No se pudo iniciar Control Brillo de Pantalla.", "estado": _leer_estado_para_mcp()}
        if orden.get("pausado") is None:
            return {"ok": True, "estado": _leer_estado_para_mcp()}

    orden_con_id = dict(orden)
    orden_con_id["id"] = time.time_ns()
    escribir_json_atomico(ARCHIVO_COMANDO, orden_con_id)

    # Esperar brevemente a que la GUI consuma el archivo comando.json
    for _ in range(25):
        if not ARCHIVO_COMANDO.exists():
            time.sleep(0.05)
            break
        time.sleep(0.05)
    return {"ok": True, "estado": _leer_estado_para_mcp()}


def _ejecutar_herramienta_mcp(nombre, argumentos):
    args = argumentos if isinstance(argumentos, dict) else {}
    if nombre == "obtener_estado":
        return _leer_estado_para_mcp()
    if nombre == "ajustar_brillo":
        iniciar = bool(args.get("iniciar_si_cerrado", True))
        return _enviar_comando_a_gui({"accion": "ajustar", **args}, iniciar_si_cerrado=iniciar)
    if nombre == "aplicar_modo":
        modo = str(args.get("modo", "")).lower()
        if modo not in MODOS_RAPIDOS_MCP:
            raise ValueError(f"Modo desconocido: {modo}. Usa: noche, noche_calida o ambar.")
        orden = {"accion": "ajustar", "calidez_porcentaje": MODOS_RAPIDOS_MCP[modo]}
        if "opacidad_porcentaje" in args and args["opacidad_porcentaje"] is not None:
            orden["opacidad_porcentaje"] = args["opacidad_porcentaje"]
        return _enviar_comando_a_gui(orden, iniciar_si_cerrado=True)
    if nombre == "pausar_filtro":
        return _enviar_comando_a_gui({"accion": "ajustar", "pausado": bool(args.get("pausado", True))}, iniciar_si_cerrado=False)
    if nombre == "cerrar_filtro":
        if not instancia_gui_activa():
            return {"ok": True, "mensaje": "Ya estaba cerrado.", "estado": _leer_estado_para_mcp()}
        return _enviar_comando_a_gui({"accion": "cerrar"}, iniciar_si_cerrado=False)
    raise ValueError(f"Herramienta desconocida: {nombre}")


def _escribir_respuesta_mcp(mensaje):
    linea = json.dumps(mensaje, ensure_ascii=False) + "\n"
    sys.stdout.write(linea)
    sys.stdout.flush()


def ejecutar_servidor_mcp():
    """Servidor MCP estándar (JSON-RPC 2.0 por stdio, estrictamente local, cero dependencias externas)."""
    if sys.stdin is None or sys.stdout is None:
        registrar_mensaje_log("Modo --mcp iniciado sin canales stdio disponibles.")
        return

    for linea in sys.stdin:
        linea = linea.strip()
        if not linea:
            continue
        req_id = None
        try:
            solicitud = json.loads(linea)
            req_id = solicitud.get("id")
            metodo = solicitud.get("method", "")
            params = solicitud.get("params") or {}

            # Notificaciones JSON-RPC (sin id) no llevan respuesta
            if req_id is None:
                continue

            if metodo == "initialize":
                resultado = {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "control-brillo-de-pantalla", "version": VERSION_APP},
                }
            elif metodo == "ping":
                resultado = {}
            elif metodo == "tools/list":
                resultado = {"tools": HERRAMIENTAS_MCP}
            elif metodo == "tools/call":
                nombre_tool = params.get("name", "")
                args_tool = params.get("arguments") or {}
                datos = _ejecutar_herramienta_mcp(nombre_tool, args_tool)
                resultado = {
                    "content": [{"type": "text", "text": json.dumps(datos, ensure_ascii=False, indent=2)}],
                    "isError": False,
                }
            else:
                _escribir_respuesta_mcp({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Método no soportado: {metodo}"},
                })
                continue

            _escribir_respuesta_mcp({"jsonrpc": "2.0", "id": req_id, "result": resultado})
        except Exception as exc:
            registrar_mensaje_log(f"Error en servidor MCP: {exc}")
            if req_id is not None:
                _escribir_respuesta_mcp({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32000, "message": str(exc)},
                })


# ---------------- PUNTO DE ENTRADA PRINCIPAL ----------------
def main():
    if "--mcp" in sys.argv[1:] or (
        getattr(sys, "frozen", False) and Path(sys.executable).stem.lower().endswith("mcp")
    ):
        ejecutar_servidor_mcp()
        return

    sys.excepthook = lambda t, v, tb: registrar_excepcion("hilo principal", t, v, tb, mostrar_alerta=True)
    activar_dpi_awareness()
    registrar_identidad_barra_tareas()

    manejador_mutex = adquirir_instancia_unica()
    if manejador_mutex is None:
        return  # Ya hay otra instancia ejecutándose y fue traída al frente

    try:
        panel = PanelDeControl()
        panel.mainloop()
    except Exception:
        registrar_excepcion("arranque", *sys.exc_info(), mostrar_alerta=True)
    finally:
        nucleo32.CloseHandle(manejador_mutex)


if __name__ == "__main__":
    main()
