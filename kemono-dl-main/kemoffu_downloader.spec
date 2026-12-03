# -*- mode: python ; coding: utf-8 -*-
# 注意: T-08 WebEngine アドオン構成について
# APP_DIR/webengine にアドオンを配置する際、webengine/ 内に PyQt6/__init__.py を置かないこと。
# PyQt6 全体を置くとメインの PyQt6 パッケージをシャドウして ABI 不整合を引き起こします。
# アドオンには PyQt6/QtWebEngine*.pyd と必要 DLL (Qt6WebEngine*.dll 等) のみを配置してください。
from PyInstaller.utils.hooks import collect_all

# ライセンス安全のため kemono-dl.py と src/ は同梱せず、初回起動時に上流から取得する。
datas = [('kemoffu_icon.ico', '.'), ('kemoffu_logo.png', '.')]
binaries = []
hiddenimports = ["native_engine", "bs4", "PIL", "PIL.Image", "requests", "socks"]
tmp_ret = collect_all('PyQt6')

# Exclude unnecessary Qt components to keep base package slim (< 90MB target)
EXCLUDE_KEYWORDS = [
    'webengine', 'quick', 'qml', 'designer', 'pdf', '3d', 'multimedia',
    'scxml', 'sensors', 'serial', 'positioning', 'spatialaudio', 'bluetooth',
    'nfc', 'remoteobjects', 'location', 'graphs'
]

def is_unneeded(name):
    low = name.lower()
    return any(k in low for k in EXCLUDE_KEYWORDS)

datas += [d for d in tmp_ret[0] if not is_unneeded(d[0]) and not is_unneeded(d[1])]
binaries += [b for b in tmp_ret[1] if not is_unneeded(b[0]) and not is_unneeded(b[1])]
hiddenimports += [h for h in tmp_ret[2] if not is_unneeded(h)]


a = Analysis(
    ['kemoffu_downloader.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PyQt6.QtWebEngineWidgets",
        "PyQt6.QtWebEngineCore",
        "PyQt6.QtWebEngineQuick",
        "PyQt6.QtQuick",
        "PyQt6.QtQml",
        "PyQt6.QtDesigner",
        "PyQt6.QtPdf",
        "PyQt6.QtMultimedia",
        "PyQt6.QtSpatialAudio",
        "lxml",
        "numpy",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Kemoffu_Downloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='version_info.txt',
    icon=['kemoffu_icon.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Kemoffu_Downloader',
)
