# Control de Pantalla

Utilidad liviana para Windows que oscurece la pantalla por encima de cualquier aplicación (sin interceptar clics), con mezcla gradual entre **Negro y Ámbar**, **degradados direccionales**, soporte **multimonitor** y **exclusión automática de capturas de pantalla y reuniones** (Teams, Zoom, OBS).

## Funciones principales

- **Oscuridad (0%–90%):** ajusta la intensidad al instante sin lag (`UpdateLayeredWindow` + `alfa_constante`).
- **Calidez (Negro ↔ Ámbar):** deslizador continuo con curva suave para lograr tonos *Noche Cálida* que reducen la luz azul sin lavar los fondos oscuros.
- **Modos rápidos:** `Noche` (negro puro), `Noche Cálida` (combinación equilibrada) y `Ámbar` (lectura), más selector de cualquier color personalizado.
- **Degradados direccionales:** Uniforme, Arriba → abajo, Abajo → arriba, Izquierda → derecha y Derecha → izquierda.
- **Capturas y reuniones limpias:** invisible en capturas de pantalla (`Win+Shift+S`) y pantallas compartidas (Windows 10 2004+ / Windows 11).
- **Uso cotidiano sin fricción:** instancia única, botón **Pausar Filtro**, tecla `Esc` para minimizar y guardado automático del último perfil.

---

## Descargar y usar en Windows (sin instalar Python)

No necesitas Python ni herramientas de programación:

1. Ve a la pestaña **[Releases](https://github.com/Ingenico97/control-de-pantalla/releases/latest)** de este repositorio.
2. Descarga el archivo `ControlDePantalla-vX.Y.Z-win64.zip`.
3. Descomprime la carpeta ZIP donde prefieras y haz doble clic en **`ControlDePantalla.exe`**.

> **Nota sobre Windows SmartScreen:** al ser un programa open-source gratuito sin certificado comercial pago, Windows puede mostrar el aviso *"Windows protegió su PC"* la primera vez. Haz clic en **Más información → Ejecutar de todas formas**. Todos los binarios de Releases se compilan automáticamente en **GitHub Actions** directo desde el código fuente de este repositorio (con su verificación en `SHA256SUMS.txt`).

### Dónde se guarda la configuración y cómo desinstalar
- Tu última configuración se guarda en `%LOCALAPPDATA%\Brillo\config.json` (y el registro de errores en `error.log`).
- No instala servicios ni modifica el registro de Windows: para desinstalarlo, simplemente borra la carpeta descomprimida (y opcionalmente `%LOCALAPPDATA%\Brillo`).

---

## Ejecutar desde el código fuente (opcional)

Requiere Windows 10/11 y Python 3.10+:

```powershell
pip install -r requirements.txt
pythonw brillo.py
```

Para compilar tu propia copia localmente:

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm build.spec
```

El ejecutable queda en `dist\ControlDePantalla\ControlDePantalla.exe`.

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
