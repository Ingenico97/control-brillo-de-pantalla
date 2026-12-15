# Control Brillo de Pantalla

Utilidad liviana para Windows que oscurece la pantalla por encima de cualquier aplicación (sin interceptar clics), con mezcla gradual entre **Negro y Ámbar**, **degradados direccionales**, soporte **multimonitor**, **exclusión automática de capturas de pantalla/reuniones** y **servidor MCP local integrado** para controlarlo desde cualquier IA.

## Funciones principales

- **Oscuridad (0%–90%):** ajusta la intensidad al instante sin lag (`UpdateLayeredWindow` + `alfa_constante`).
- **Calidez (Negro ↔ Ámbar):** deslizador continuo con curva suave para lograr tonos *Noche Cálida* que reducen la luz azul sin lavar los fondos oscuros.
- **Modos rápidos:** `Noche` (negro puro), `Noche Cálida` (combinación equilibrada) y `Ámbar` (lectura), más selector de cualquier color personalizado.
- **Degradados direccionales:** Uniforme, Arriba → abajo, Abajo → arriba, Izquierda → derecha y Derecha → izquierda.
- **Capturas y reuniones limpias:** invisible en capturas de pantalla (`Win+Shift+S`) y pantallas compartidas (Windows 10 2004+ / Windows 11).
- **Servidor MCP local integrado:** cualquier cliente IA (Antigravity, Claude Desktop, Cursor, etc.) puede consultar y ajustar el brillo o cambiar de modo sin instalar Python.

---

## Descargar y usar en Windows (sin instalar Python)

No necesitas Python ni herramientas de programación:

1. Ve a la pestaña **[Releases](https://github.com/Ingenico97/control-brillo-de-pantalla/releases/latest)** de este repositorio.
2. Descarga el archivo `ControlBrilloDePantalla-vX.Y.Z-win64.zip`.
3. Descomprime la carpeta ZIP donde prefieras y haz doble clic en **`ControlBrilloDePantalla.exe`**.

> **Nota sobre Windows SmartScreen:** al ser un programa open-source gratuito sin certificado comercial pago, Windows puede mostrar el aviso *"Windows protegió su PC"* la primera vez. Haz clic en **Más información → Ejecutar de todas formas**. Todos los binarios de Releases se compilan automáticamente en **GitHub Actions** directo desde el código fuente de este repositorio (con su verificación en `SHA256SUMS.txt`).

---

## Conectar con cualquier IA (Servidor MCP local)

El paquete incluye **`ControlBrilloMCP.exe`**, un servidor **MCP estándar (`stdio`, JSON-RPC 2.0)** estrictamente local (no abre puertos a internet ni dispara alertas del firewall).

Agrega esto a la configuración MCP de tu asistente (Antigravity, Claude Desktop, Cursor, etc.):

```json
{
  "mcpServers": {
    "control-brillo-de-pantalla": {
      "command": "C:\\ruta\\donde\\descomprimiste\\ControlBrilloMCP.exe"
    }
  }
}
```

*(Si ejecutas desde código fuente con Python, usa `"command": "python"` y `"args": ["C:\\ruta\\brillo.py", "--mcp"]`.)*

### Herramientas MCP disponibles
- `obtener_estado`: consulta si el filtro está activo, su oscuridad, calidez, color, dirección y pausa.
- `ajustar_brillo`: ajusta `opacidad_porcentaje` (0–90), `calidez_porcentaje` (0–100), `color` (`#RRGGBB`) y/o `direccion` (inicia la app automáticamente si está cerrada).
- `aplicar_modo`: activa `noche`, `noche_calida` o `ambar` (con opacidad opcional).
- `pausar_filtro`: pausa o reanuda el filtro sin perder la configuración.
- `cerrar_filtro`: cierra la aplicación limpiamente.

---

## Dónde se guarda la configuración y cómo desinstalar

- Tu configuración y estado local se guardan en `%LOCALAPPDATA%\Brillo\` (`config.json`, `estado.json`, `error.log`).
- No instala servicios ni modifica el registro de Windows: para desinstalarlo, borra la carpeta descomprimida (y opcionalmente `%LOCALAPPDATA%\Brillo`).

## Ejecutar o compilar desde el código fuente (opcional)

Requiere Windows 10/11 y Python 3.10+:

```powershell
pip install -r requirements.txt
pythonw brillo.py
```

Para compilar localmente (genera `ControlBrilloDePantalla.exe` y `ControlBrilloMCP.exe`):

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm build.spec
```

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
