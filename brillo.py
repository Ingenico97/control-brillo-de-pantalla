import ctypes
from ctypes import wintypes
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import tkinter as tk
from tkinter import colorchooser
import traceback
import ttkbootstrap as ttk

# Instancias dedicadas de DLLs de Windows (evita mutar la caché global de ctypes.windll)
usuario32 = ctypes.WinDLL("user32", use_last_error=True)
graficos32 = ctypes.WinDLL("gdi32", use_last_error=True)
administrador_ventanas = ctypes.WinDLL("dwmapi")
nucleo32 = ctypes.WinDLL("kernel32", use_last_error=True)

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

if hasattr(usuario32, "SetProcessDpiAwarenessContext"):
    usuario32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    usuario32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
if hasattr(usuario32, "SetProcessDPIAware"):
    usuario32.SetProcessDPIAware.argtypes = []
    usuario32.SetProcessDPIAware.restype = wintypes.BOOL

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
nucleo32.CloseHandle.argtypes = [wintypes.HANDLE]
nucleo32.CloseHandle.restype = wintypes.BOOL

# Constantes de la API de Windows para modificar el estilo y comportamiento de la ventana
TITULO_VENTANA = "Control de Pantalla"
NOMBRE_MUTEX = "Local\\BrilloControlPantallaMutex"
ERROR_YA_EXISTE = 183                      # ERROR_ALREADY_EXISTS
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
LIMITE_LOG_BYTES = 256 * 1024
PATRON_COLOR_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

# Compatible tanto ejecutando como .py como empaquetado con PyInstaller (--onedir / --onefile)
BASE_RECURSOS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ARCHIVO_ICONO = BASE_RECURSOS / "brillo.ico"

CARPETA_DATOS = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Brillo"
ARCHIVO_CONFIG = CARPETA_DATOS / "config.json"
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


def obtener_ventana_raiz(id_widget):
    """Obtiene el HWND de nivel superior propio de un widget Tk sin subir al propietario."""
    hwnd = usuario32.GetAncestor(id_widget, ANCESTRO_RAIZ)
    return hwnd or id_widget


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
        CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
        contenido = {
            "opacidad": round(max(0.0, min(OPACIDAD_MAXIMA, float(opacidad))), 4),
            "color": color,
            "direccion": direccion,
            "calidez": round(max(0.0, min(1.0, float(calidez))), 4),
        }
        ARCHIVO_CONFIG.write_text(json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8")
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
        self.opacidad_actual = opacidad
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
        self._actualizando_calidez_ui = False
        self._config_inicial = cargar_configuracion()
        self.calidez_actual = self._config_inicial["calidez"]

        if ARCHIVO_ICONO.exists():
            try:
                self.iconbitmap(default=str(ARCHIVO_ICONO))
            except tk.TclError:
                pass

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

        # Mantener siempre el panel por encima de la capa de oscurecimiento
        self.bind("<FocusIn>", lambda _e: self._mantener_capa_debajo())
        self.bind("<Map>", lambda _e: self._mantener_capa_debajo())
        self.bind("<Escape>", lambda _e: self.iconify())
        self.protocol("WM_DELETE_WINDOW", self._cerrar_aplicacion)

        self.deiconify()
        self._mantener_capa_debajo()

    def report_callback_exception(self, exc, val, tb):
        """Captura errores dentro de eventos de Tkinter y los guarda en error.log."""
        registrar_excepcion("callback de interfaz", exc, val, tb, mostrar_alerta=False)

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

        ttk.Scale(
            contenedor,
            from_=0,
            to=OPACIDAD_MAXIMA * 100,
            value=opacidad_pct,
            orient='horizontal',
            length=310,
            command=self._al_mover_deslizador,
            bootstyle="info",
        ).pack(fill='x', pady=(4, 14))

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
            bootstyle="secondary-outline",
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
            bootstyle="dark-outline",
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

    def _programar_guardado_config(self):
        """Guarda la configuración tras una breve pausa para evitar escrituras excesivas al arrastrar."""
        if self._id_guardado_config is not None:
            try:
                self.after_cancel(self._id_guardado_config)
            except tk.TclError:
                pass
        self._id_guardado_config = self.after(400, self._ejecutar_guardado_config)

    def _ejecutar_guardado_config(self):
        self._id_guardado_config = None
        guardar_configuracion(
            self.capa.opacidad_actual,
            self.capa.color_actual,
            self.capa.direccion_actual,
            self.calidez_actual,
        )

    def _al_mover_deslizador(self, valor_como_texto):
        """Convierte el valor del deslizador (0–90) a opacidad (0.0–0.9) y actualiza sin lag."""
        porcentaje = float(valor_como_texto)
        self.etiqueta_porcentaje.configure(text=f"{round(porcentaje)}%")
        self.capa.cambiar_opacidad(porcentaje / 100.0)
        self._programar_guardado_config()

    def _al_mover_calidez(self, valor_como_texto):
        """Mezcla suavemente entre Negro (#000000) y Ámbar (#FF8C00) con coalescencia ligera."""
        if self._actualizando_calidez_ui:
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
        self._actualizando_calidez_ui = True
        try:
            self.deslizador_calidez.set(round(self.calidez_actual * 100))
        finally:
            self._actualizando_calidez_ui = False
        self.etiqueta_calidez.configure(text=f"{round(self.calidez_actual * 100)}%")
        self._aplicar_color(color)

    def _al_cambiar_direccion(self, _evento):
        """Aplica la dirección elegida y guarda la preferencia."""
        self.capa.cambiar_direccion(self.selector_direccion.get())
        self._mantener_capa_debajo()
        self._ejecutar_guardado_config()

    def _alternar_pausa(self):
        """Pausa o reanuda el oscurecimiento conservando la configuración."""
        nueva_pausa = not self.capa.pausada
        self.capa.establecer_pausa(nueva_pausa)
        if nueva_pausa:
            self.boton_pausa.configure(text="Reanudar Filtro", bootstyle="success")
        else:
            self.boton_pausa.configure(text="Pausar Filtro", bootstyle="secondary")
            self._mantener_capa_debajo()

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

    def _cerrar_aplicacion(self):
        """Guarda la configuración final y cierra limpiamente."""
        for attr in ("_id_guardado_config", "_id_aplicar_calidez"):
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
        self.destroy()


# ---------------- PUNTO DE ENTRADA PRINCIPAL ----------------
def main():
    sys.excepthook = lambda t, v, tb: registrar_excepcion("hilo principal", t, v, tb, mostrar_alerta=True)
    activar_dpi_awareness()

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
