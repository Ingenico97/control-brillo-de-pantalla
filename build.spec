# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = collect_all("ttkbootstrap")
datas += [("brillo.ico", ".")]

a = Analysis(
    ["brillo.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["numpy", "scipy", "matplotlib", "pandas", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe_gui = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ControlBrilloDePantalla",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon="brillo.ico",
)

exe_mcp = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ControlBrilloMCP",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    icon="brillo.ico",
)

coll = COLLECT(
    exe_gui,
    exe_mcp,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="ControlBrilloDePantalla",
)
