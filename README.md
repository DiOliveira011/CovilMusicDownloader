<div align="center">

# 🎵 Covil Music Downloader

**A modern, fast and beautiful desktop application to download music and playlists from YouTube and Spotify.**

Built with Python 3.12+ • CustomTkinter • yt-dlp • FFmpeg

![status](https://img.shields.io/badge/status-active-2e8b57)
![python](https://img.shields.io/badge/python-3.12%2B-3776AB)
![platform](https://img.shields.io/badge/platform-Windows-0078D6)
![license](https://img.shields.io/badge/license-MIT-green)

</div>

---

## ✨ Features

- 🎬 **YouTube** — download single videos, playlists, channels and albums.
- 🟢 **Spotify** — resolve tracks, albums, playlists and liked songs, then fetch the
  best matching audio from YouTube automatically.
- 🎚️ **Formats** — export audio to **MP3**, **FLAC** or **WAV**, or download the
  **MP4** video (up to 1080p) — all selectable per download.
- 🏷️ **Metadata** — automatic title, artist, album, year, track number and cover art.
- 🔎 **Search** — search YouTube directly inside the app and download without a browser.
- 📚 **Library** — scan your downloads folder and browse artists, albums and playlists.
- ▶️ **Player** — a built-in audio player with seek, play/pause and volume.
- ⭐ **Favorites** — star tracks from the Library or History for quick access.
- 🕓 **History** — every download is recorded in a local SQLite database.
- 📥 **Queue** — multiple concurrent downloads with pause / resume / cancel.
- 📊 **Progress** — live speed, ETA, percentage and current-file reporting.
- 🔄 **Updates** — optional check for new releases on startup.
- 🎨 **Orc theme** — a dark green / black / grey UI inspired by Spotify, Steam and Discord.

## 🏛️ Architecture

The project follows **Clean Architecture**: the UI never touches the network, the
filesystem or SQL directly — everything flows through the **services** layer.

```
┌────────────────────────────────────────────────────────────┐
│  GUI (CustomTkinter views & components)                     │
├────────────────────────────────────────────────────────────┤
│  Services  (queue, youtube, spotify, library, metadata)     │
├────────────────────────────────────────────────────────────┤
│  Core (domain models, enums, exceptions)  •  Database       │
├────────────────────────────────────────────────────────────┤
│  Config  •  Utils  •  Infrastructure (ffmpeg, logging)      │
└────────────────────────────────────────────────────────────┘
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full breakdown.

## 📁 Project structure

```
src/covil/
├── app.py              # Application bootstrap
├── config/             # Settings (JSON), paths, constants
├── core/               # Domain models, enums, exceptions
├── database/           # SQLite connection, schema & repositories
├── services/           # Business logic (no UI, no direct SQL in views)
│   ├── youtube/        # Extractor, search, download engine
│   ├── spotify/        # Spotify Web API client + resolver
│   ├── metadata/       # Mutagen tagging
│   ├── ffmpeg/         # FFmpeg locator
│   ├── library/        # Downloads folder scanner
│   └── queue/          # ThreadPoolExecutor-based download queue
├── gui/                # Theme, main window, views & components
└── utils/              # Logger, formatting helpers
```

## 🚀 Getting started

### Requirements

- **Python 3.12+**
- **FFmpeg** available on `PATH` (or configured in Settings). On Windows you can
  grab a build from [ffmpeg.org](https://ffmpeg.org/download.html) or
  `winget install Gyan.FFmpeg`.

### Install & run from source

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
python main.py
```

### Spotify (optional)

To enable Spotify resolving, create an app at the
[Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and add your
**Client ID** and **Client Secret** in **Settings → Spotify**.

## 🧪 Development

```bash
pip install -r requirements-dev.txt
pytest                 # run unit tests
ruff check src tests   # lint
mypy src               # type-check
```

## 📦 Build a Windows executable

The build bundles **everything** — Python, Tcl/Tk, the audio backend and FFmpeg —
so the result runs on any 64-bit Windows machine with nothing pre-installed.

1. Put `ffmpeg.exe` and `ffprobe.exe` in a `bin/` folder at the project root
   (they are bundled into the app). Get them from
   [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) or
   [BtbN](https://github.com/BtbN/FFmpeg-Builds/releases).
2. Build:

```bash
pip install -r requirements-dev.txt
python tools/make_icon.py        # generate assets/icons/covil.ico (optional)
pyinstaller build/covil.spec
```

The self-contained app is produced in `dist/CovilMusicDownloader/`. Distribute
the **whole folder** (zip it) and run `CovilMusicDownloader.exe` inside — keep
the folder together (don't copy the `.exe` on its own). Tip: extract/run it from
a normal folder, not a cloud-synced one, for the fastest startup.

## 🗺️ Roadmap

| Version | Scope |
|---------|-------|
| **V1** ✅ | YouTube downloader |
| **V2** ✅ | Preview, Library, History |
| **V3** ✅ | Spotify, in-app Search |
| **V4** ✅ | Built-in Player, update checker, favourites, MP4 video |

## ⚠️ Disclaimer

This tool is intended for downloading content you own or that is licensed for
offline use. Respect the terms of service of YouTube and Spotify and applicable
copyright law in your jurisdiction.

## 📄 License

Released under the [MIT License](LICENSE).
