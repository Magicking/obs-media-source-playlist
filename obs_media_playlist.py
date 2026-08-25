"""
OBS Media Playlist Script
--------------------------
Plays a playlist of media files through an existing Media Source, advancing
automatically when each file ends. The playlist is edited directly in the
script's UI panel (add/remove/reorder files), or bulk-loaded from a folder.

INSTALL:
1. In OBS: create a "Media Source" in your scene (any name) and UNCHECK its
   "Loop" checkbox (this script handles advancing, not OBS's own loop).
2. Tools > Scripts > "+" > select this file.
3. In the script panel:
     - Media Source: pick your source from the dropdown
     - Playlist: add files with the "+" button, remove with "-", reorder
       with the up/down arrows
     - Media Folder + "Load Files From Folder": bulk-add every supported
       media file in a folder to the playlist in one click
     - Shuffle: randomize playback order (list order is left untouched)
     - Loop Playlist: restart from the first file after the last one ends
"""

import obspython as obs
import os
import random

# ---------------------------------------------------------------------------
# Config / state
# ---------------------------------------------------------------------------

SUPPORTED_EXTENSIONS = (
    ".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv", ".m4v",
    ".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac",
)
MEDIA_FILE_FILTER = (
    "Media Files (*.mp4 *.mov *.mkv *.avi *.webm *.flv *.m4v "
    "*.mp3 *.wav *.ogg *.flac *.m4a *.aac);;All Files (*.*)"
)

source_name = ""
media_folder = ""
shuffle_enabled = False
loop_playlist = True

playlist_order = []    # the user-edited list, in list order (source of truth)
playlist = []           # actual playback order (== playlist_order, or shuffled copy)
current_index = -1
signal_connected_to = None  # name of source we currently have a signal hook on

g_settings = None       # global handle to the script's settings, for button callbacks


# ---------------------------------------------------------------------------
# Editable-list <-> Python list helpers
# ---------------------------------------------------------------------------

def read_editable_list(settings, key):
    result = []
    arr = obs.obs_data_get_array(settings, key)
    count = obs.obs_data_array_count(arr)
    for i in range(count):
        item = obs.obs_data_array_item(arr, i)
        value = obs.obs_data_get_string(item, "value")
        if value:
            result.append(value)
        obs.obs_data_release(item)
    obs.obs_data_array_release(arr)
    return result


def write_editable_list(settings, key, paths):
    arr = obs.obs_data_array_create()
    for path in paths:
        item = obs.obs_data_create()
        obs.obs_data_set_string(item, "value", path)
        obs.obs_data_array_push_back(arr, item)
        obs.obs_data_release(item)
    obs.obs_data_set_array(settings, key, arr)
    obs.obs_data_array_release(arr)


# ---------------------------------------------------------------------------
# Playlist logic
# ---------------------------------------------------------------------------

def rebuild_playback_order():
    """Rebuild the actual playback order from playlist_order, applying shuffle."""
    global playlist, current_index
    playlist = list(playlist_order)
    if shuffle_enabled:
        random.shuffle(playlist)
    current_index = -1
    obs.script_log(obs.LOG_INFO, f"Playlist ready: {len(playlist)} file(s).")


def play_index(index):
    global current_index

    if not playlist:
        return
    if index < 0 or index >= len(playlist):
        if loop_playlist and playlist:
            index = 0
        else:
            return

    current_index = index
    file_path = playlist[current_index]

    source = obs.obs_get_source_by_name(source_name)
    if source is None:
        obs.script_log(obs.LOG_WARNING, f"Media source '{source_name}' not found")
        return

    settings = obs.obs_data_create()
    obs.obs_data_set_string(settings, "local_file", file_path)
    obs.obs_data_set_bool(settings, "is_local_file", True)
    obs.obs_data_set_bool(settings, "looping", False)  # we manage advancing ourselves
    obs.obs_source_update(source, settings)
    obs.obs_data_release(settings)

    obs.obs_source_media_restart(source)
    obs.script_log(obs.LOG_INFO, f"Now playing ({current_index + 1}/{len(playlist)}): {file_path}")

    obs.obs_source_release(source)


def play_next():
    if not playlist:
        return
    next_index = current_index + 1
    if next_index >= len(playlist):
        next_index = 0 if loop_playlist else None
        if next_index is None:
            obs.script_log(obs.LOG_INFO, "Playlist finished (loop disabled).")
            return
    play_index(next_index)


def play_previous():
    if not playlist:
        return
    prev_index = current_index - 1
    if prev_index < 0:
        prev_index = len(playlist) - 1 if loop_playlist else 0
    play_index(prev_index)


# ---------------------------------------------------------------------------
# Signal handling (advance automatically when a file finishes)
# ---------------------------------------------------------------------------

def on_media_ended(calldata):
    play_next()


def connect_signal():
    global signal_connected_to

    if signal_connected_to and signal_connected_to != source_name:
        old_source = obs.obs_get_source_by_name(signal_connected_to)
        if old_source:
            sh = obs.obs_source_get_signal_handler(old_source)
            obs.signal_handler_disconnect(sh, "media_ended", on_media_ended)
            obs.obs_source_release(old_source)
        signal_connected_to = None

    if not source_name:
        return

    source = obs.obs_get_source_by_name(source_name)
    if source is None:
        return

    sh = obs.obs_source_get_signal_handler(source)
    obs.signal_handler_connect(sh, "media_ended", on_media_ended)
    signal_connected_to = source_name
    obs.obs_source_release(source)


# ---------------------------------------------------------------------------
# Button callbacks
# ---------------------------------------------------------------------------

def load_from_folder_clicked(props, prop):
    global g_settings
    if g_settings is None:
        return False

    folder = obs.obs_data_get_string(g_settings, "media_folder")
    existing = read_editable_list(g_settings, "playlist_editor")

    added = 0
    if folder and os.path.isdir(folder):
        for entry in sorted(os.listdir(folder)):
            full_path = os.path.join(folder, entry)
            if (os.path.isfile(full_path)
                    and entry.lower().endswith(SUPPORTED_EXTENSIONS)
                    and full_path not in existing):
                existing.append(full_path)
                added += 1

    write_editable_list(g_settings, "playlist_editor", existing)
    obs.script_log(obs.LOG_INFO, f"Added {added} file(s) from folder '{folder}'.")
    return True


def clear_list_clicked(props, prop):
    global g_settings
    if g_settings is None:
        return False
    write_editable_list(g_settings, "playlist_editor", [])
    return True


def play_next_clicked(props, prop):
    play_next()
    return False


def play_previous_clicked(props, prop):
    play_previous()
    return False


# ---------------------------------------------------------------------------
# OBS script callbacks
# ---------------------------------------------------------------------------

def script_description():
    return (
        "<b>Media Playlist</b><br/>"
        "Plays a playlist of media files through a Media Source, advancing "
        "automatically when each file ends. Edit the playlist directly, or "
        "bulk-load every file in a folder."
    )


def script_properties():
    props = obs.obs_properties_create()

    source_list = obs.obs_properties_add_list(
        props, "source_name", "Media Source",
        obs.OBS_COMBO_TYPE_EDITABLE, obs.OBS_COMBO_FORMAT_STRING
    )
    sources = obs.obs_enum_sources()
    if sources is not None:
        for s in sources:
            if obs.obs_source_get_unversioned_id(s) == "ffmpeg_source":
                name = obs.obs_source_get_name(s)
                obs.obs_property_list_add_string(source_list, name, name)
        obs.source_list_release(sources)

    obs.obs_properties_add_editable_list(
        props, "playlist_editor", "Playlist",
        obs.OBS_EDITABLE_LIST_TYPE_FILES, MEDIA_FILE_FILTER, None
    )

    obs.obs_properties_add_path(
        props, "media_folder", "Media Folder",
        obs.OBS_PATH_DIRECTORY, "", None
    )
    obs.obs_properties_add_button(
        props, "load_folder_button", "Load Files From Folder", load_from_folder_clicked
    )
    obs.obs_properties_add_button(
        props, "clear_button", "Clear Playlist", clear_list_clicked
    )

    obs.obs_properties_add_bool(props, "shuffle_enabled", "Shuffle")
    obs.obs_properties_add_bool(props, "loop_playlist", "Loop Playlist")

    obs.obs_properties_add_button(
        props, "next_button", "Play Next Now", play_next_clicked
    )
    obs.obs_properties_add_button(
        props, "prev_button", "Play Previous Now", play_previous_clicked
    )

    return props


def script_defaults(settings):
    obs.obs_data_set_default_bool(settings, "shuffle_enabled", False)
    obs.obs_data_set_default_bool(settings, "loop_playlist", True)


def script_update(settings):
    global source_name, media_folder, shuffle_enabled, loop_playlist
    global playlist_order, g_settings

    g_settings = settings

    source_name = obs.obs_data_get_string(settings, "source_name")
    media_folder = obs.obs_data_get_string(settings, "media_folder")
    shuffle_enabled = obs.obs_data_get_bool(settings, "shuffle_enabled")
    loop_playlist = obs.obs_data_get_bool(settings, "loop_playlist")

    new_order = read_editable_list(settings, "playlist_editor")
    order_changed = new_order != playlist_order
    playlist_order = new_order

    connect_signal()

    if order_changed or not playlist:
        rebuild_playback_order()
        if playlist:
            play_index(0)


def script_load(settings):
    obs.script_log(obs.LOG_INFO, "Media Playlist script loaded.")


def script_unload():
    global signal_connected_to
    if signal_connected_to:
        source = obs.obs_get_source_by_name(signal_connected_to)
        if source:
            sh = obs.obs_source_get_signal_handler(source)
            obs.signal_handler_disconnect(sh, "media_ended", on_media_ended)
            obs.obs_source_release(source)
    signal_connected_to = None
