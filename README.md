# OBS Media Source Playlist

An OBS Studio Python script that plays a playlist of media files through an
existing **Media Source**, automatically advancing to the next file when the
current one ends. Edit the playlist directly in the script panel, or
bulk-load every file in a folder.

![Script panel and OBS window, with an arrow pointing from the Media Source dropdown to the Media source in the Sources list](260825_11h32m45s_screenshot.png)

## Features

- Plays a list of media files in sequence through one Media Source
- Auto-advances when a file finishes (hooks the source's `media_ended` signal)
- Add / remove / reorder files directly in the playlist editor
- Bulk-load every supported file from a folder with one click
- Optional shuffle (playback order only — the editable list stays untouched)
- Optional loop (restart from the first file after the last one ends)
- "Play Next Now" / "Play Previous Now" buttons for manual control

Supported file types: `mp4 mov mkv avi webm flv m4v mp3 wav ogg flac m4a aac`

## Requirements

- OBS Studio with Python scripting support enabled (Tools > Scripts must be
  available; if it's missing, install Python and point OBS to it under
  Tools > Scripts > Python Settings)
- A scene with a **Media Source** already added

## Installation

1. **Create a Media Source.** In your OBS scene, add a source of type
   *Media Source* (any name, e.g. `Media`). In its properties, **uncheck
   "Loop"** — this script handles advancing between files, so the source
   itself should not loop the current file forever.
2. **Add the script.** Go to `Tools > Scripts`, click the `+` button, and
   select `obs_media_playlist.py` from this repo.
3. **Configure the script panel** (see screenshot above):
   - **Media Source** — open the dropdown and select the Media Source you
     created in step 1.
   - **Playlist** — build your list of media files:
     - `+` adds file(s) via a file picker
     - `-` removes the selected entry
     - the up/down arrows reorder entries
   - **Media Folder** — optionally set a folder path (use `Browse`).
   - **Load Files From Folder** — adds every supported media file found in
     *Media Folder* to the playlist in one click (skips files already in
     the list).
   - **Clear Playlist** — empties the playlist.
   - **Shuffle** — randomizes playback order without touching the list
     order shown above.
   - **Loop Playlist** — when checked, playback restarts from the first
     file after the last one finishes; when unchecked, playback stops at
     the end of the list.
   - **Play Next Now** / **Play Previous Now** — jump manually at any time.

Playback starts automatically as soon as the playlist is non-empty and a
valid Media Source is selected.

## How it works

The script keeps its own playlist state and, on each `media_ended` signal
from the selected Media Source, loads the next file's path into that source
and restarts playback (`obs_source_media_restart`). This lets a single
Media Source cycle through many files without needing a separate source per
file or a media playlist plugin.

## License

"THE BEER-WARE LICENSE" (Revision 42):
Magicking wrote this file. As long as you retain this notice you
can do whatever you want with this stuff. If we meet some day, and you think
this stuff is worth it, you can buy me a beer in return.
