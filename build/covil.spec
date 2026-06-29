# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Covil Music Downloader.

Builds a self-contained ``dist/CovilMusicDownloader/`` folder bundling Python,
Tcl/Tk, CustomTkinter, the audio backend and FFmpeg, so it runs on any 64-bit
Windows machine with nothing else installed. Distribute the whole folder (zip
it) — onedir keeps startup fast, unlike a 200 MB onefile that must unpack on
every launch.

Build with:  pyinstaller build/covil.spec
Output:      dist/CovilMusicDownloader/CovilMusicDownloader.exe
"""

from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

ROOT = Path(SPECPATH).resolve().parent  # build/ -> project root
SRC = str(ROOT / "src")

# --- Data files -------------------------------------------------------------
# CustomTkinter assets + our application assets.
datas = collect_data_files("customtkinter")
assets_dir = ROOT / "assets"
if assets_dir.exists():
    datas.append((str(assets_dir), "assets"))

# Bundle FFmpeg/FFprobe (placed in ./bin) so downloads work with no install.
# At runtime the locator looks in "<bundle>/bin"; in a frozen onefile build the
# bundle root is the temporary extraction dir (sys._MEIPASS).
for _exe in ("ffmpeg.exe", "ffprobe.exe"):
    _p = ROOT / "bin" / _exe
    if _p.exists():
        datas.append((str(_p), "bin"))

# --- Binaries / hidden imports ----------------------------------------------
binaries = collect_dynamic_libs("miniaudio")  # no-op unless miniaudio present
binaries += collect_dynamic_libs("_cffi_backend")

hiddenimports = collect_submodules("customtkinter")
# just_playback -> cffi -> _cffi_backend (a compiled module that PyInstaller's
# static analysis misses, which otherwise disables in-app playback).
hiddenimports += [
    "just_playback",
    "mutagen",
    "spotipy",
    "miniaudio",
    "cffi",
    "_cffi_backend",
]

icon_path = ROOT / "assets" / "icons" / "covil.ico"
icon = str(icon_path) if icon_path.exists() else None


a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[SRC],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter.test", "test", "pytest", "mypy", "ruff"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CovilMusicDownloader",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=icon,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="CovilMusicDownloader",
)
