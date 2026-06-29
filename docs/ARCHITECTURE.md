# Architecture

Covil Music Downloader is structured around **Clean Architecture**. Dependencies
point inward: the UI depends on services, services depend on the core domain, and
nothing in the core depends on frameworks, the network or the database.

```
┌──────────────────────────────────────────────────────────────┐
│  gui/            CustomTkinter window, views & components      │
│      │ depends on                                              │
│      ▼                                                         │
│  controller.py   AppController — the single facade for the UI  │
│      │                                                         │
│      ▼                                                         │
│  services/       youtube · spotify · metadata · ffmpeg ·       │
│                  queue · library · organizer · url             │
│      │                                                         │
│      ▼                                                         │
│  core/           models · enums · exceptions   (pure domain)   │
│                                                                │
│  database/       SQLite connection + repositories              │
│  config/         settings (JSON) · paths · constants           │
│  utils/          logging · formatting                          │
└──────────────────────────────────────────────────────────────┘
```

## Layer responsibilities

| Layer | Responsibility | May import |
|-------|----------------|------------|
| `core` | Domain models, enums, exception hierarchy | stdlib only |
| `config` | Paths, constants, persisted settings | `core` |
| `utils` | Logging and pure formatting helpers | `config` |
| `database` | SQLite access via repositories | `core`, `config`, `utils` |
| `services` | All business logic (download, extract, tag, queue) | `core`, `config`, `utils`, `database` |
| `controller` | Composition root + UI-facing facade | everything below |
| `gui` | Presentation only | `controller`, `core`, `utils` |

## Key rules

- **The UI never** touches the network, the filesystem or SQL directly — it calls
  `AppController`.
- **Services are small** and single-responsibility, favouring composition.
- **Everything is typed** and documented.
- **Errors** derive from `CovilError`, so the UI catches one base type and shows a
  friendly message instead of crashing.

## Concurrency model

- Downloads run on a `ThreadPoolExecutor` owned by `DownloadQueueManager`.
- The queue broadcasts `QueueEvent`s from worker threads.
- The UI subscribes and **marshals every event onto the Tk main thread** via
  `TaskRunner` (`widget.after`). Tk widgets are only ever touched from the main
  loop.

## Spotify → YouTube resolution

Spotify provides metadata but not audio. The `SpotifyResolver` builds `TrackInfo`
objects whose `source_url` is a `ytsearch1:` query. The existing YouTube engine
then downloads the best match, while the file is tagged with Spotify's richer
metadata and cover art.

## Data locations

| Data | Location |
|------|----------|
| Settings (`config.json`), database (`covil.db`), logs | `%LOCALAPPDATA%/CovilMusicDownloader` |
| Default downloads | `~/Music/Covil Music Downloader` |
| Image cache | `<data>/cache` |
