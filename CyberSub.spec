
# -*- mode: python ; coding: utf-8 -*-
import whisper
import os
import site
import sys
import glob


def get_whisper_assets_path():
    try:
       
        for p in site.getsitepackages():
            assets_path = os.path.join(p, 'whisper', 'assets')
            if os.path.exists(assets_path):
                return assets_path
      
        assets_path = os.path.join(os.path.dirname(sys.executable), 'Lib', 'site-packages', 'whisper', 'assets')
        if os.path.exists(assets_path):
            return assets_path
    except Exception:
        pass
  
    return None 

whisper_assets = get_whisper_assets_path()
if whisper_assets is None:
    print("WARNING: Could not find Whisper assets path automatically.")
a = Analysis(
    ['cybersub.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('icon.ico', '.'),
        ('bin', 'bin'),
        (whisper_assets, 'whisper/assets') if whisper_assets else None
    ],
    hiddenimports=[
        'whisper',
        'torch',
        'PyQt5',
        'deep_translator'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib', 'pandas', 'PIL', 'tkinter', 'IPython',
        'jupyter', 'notebook', 'setuptools', 'distutils',
        'pytest', 'test', 'packaging'
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CyberSub',
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=True,
    upx=True,
    upx_exclude=[],
    name='CyberSub',
)
