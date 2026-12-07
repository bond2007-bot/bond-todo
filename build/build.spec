# -*- mode: python ; coding: utf-8 -*-

# Bond Todo 打包配置：单文件、无控制台、含图标。
# 运行：在项目根目录执行 `pyinstaller build/build.spec`

a = Analysis(
    ['../src/main.py'],
    pathex=['../src'],
    binaries=[],
    datas=[('../assets/icon.ico', 'assets')],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='BondTodo',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon='../assets/icon.ico',
)
