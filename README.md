# mpv-open-on-youtube

[![tests](https://github.com/docata28/mpv-open-on-youtube/actions/workflows/test.yml/badge.svg)](https://github.com/docata28/mpv-open-on-youtube/actions/workflows/test.yml)

An [mpv](https://mpv.io) script that opens the YouTube page of the video you are
watching in your web browser, so you can read the comments or like the video
when you started it in mpv. It comes with an optional "YT" button for
[uosc](https://github.com/tomasklaen/uosc), drawn in the style of uosc's own icons:

![uosc controls with the YT button next to the HQ button](docs/icon.png)

The button is shown **only when the video is from YouTube**. It stays hidden
for local files and streams from other sites.

## How a YouTube video is recognised

1. **Streams:** the address being played – `youtube.com/watch?v=`, `youtu.be/`,
   `/shorts/`, `/live/`, `/embed/`, `m.youtube.com`, `ytdl://ID`.
2. **Local files downloaded with yt-dlp `--embed-metadata`:** the page address
   stored in the file (`purl`, `comment`). If the stored address belongs to
   another site, the file is treated as not from YouTube.
3. **Local files named by yt-dlp** (`Title [VIDEO_ID].ext`), when the file has no
   page address in its metadata. yt-dlp uses this name template for every site,
   so the ID must also look like a valid YouTube ID (11 characters, last one from
   a limited set) – this filters out most IDs from other sites.

The page always opens as `https://www.youtube.com/watch?v=VIDEO_ID` – the
current video, also when playing a playlist.

## Installation

1. Copy `open-on-youtube.lua` to the `scripts` folder of your mpv config:
   - Linux / macOS: `~/.config/mpv/scripts/`
   - Windows: `%APPDATA%\mpv\scripts\` (or `portable_config\scripts\`)
2. Choose how to trigger it – a uosc button, a key, or both.

### uosc button

1. Copy `fonts/uosc_yt_icon.otf` to the `fonts` folder of your mpv config
   (next to uosc's `uosc_icons.otf`). uosc updates do not touch this file.
2. In `script-opts/uosc.conf`, add this item to your `controls=` line, for
   example right after `<stream>stream-quality`:

   ```
   <user-data/open_on_youtube/available>command:{\fnuoscYT}Y:script-binding open_on_youtube/open?Open on YouTube
   ```

   With the default uosc layout the whole line becomes:

   ```
   controls=menu,gap,<video,audio>subtitles,<has_many_audio>audio,<has_many_video>video,<has_many_edition>editions,<stream>stream-quality,<user-data/open_on_youtube/available>command:{\fnuoscYT}Y:script-binding open_on_youtube/open?Open on YouTube,gap,space,<video,audio>speed,space,shuffle,loop-playlist,loop-file,gap,prev,items,next,gap,fullscreen
   ```

The button follows uosc's colors, size and hover effects like the other icons.

**Without the extra font** use one of uosc's built-in icons instead, e.g.
`command:open_in_new:script-binding open_on_youtube/open?Open on YouTube`.

> **Note:** `{\fnuoscYT}Y` works because uosc draws the icon name as text,
> so the name can switch the font. This is not an official uosc feature; it was
> tested with uosc 5.13.0. If a future uosc version shows the text instead of
> the icon, switch to `open_in_new`.

### Keyboard shortcut (with or without uosc)

In `input.conf`:

```
Ctrl+y script-binding open_on_youtube/open
```

For a non-YouTube video mpv shows *Not a YouTube video*.

## Options

`script-opts/open_on_youtube.conf`:

```
# Program used to open the page. Empty = system default:
# Linux/BSD: xdg-open, Windows: rundll32 url.dll,FileProtocolHandler, macOS: open
opener=
# A specific browser:
#opener=firefox
# With arguments – a JSON array (the URL is added at the end):
#opener=["flatpak", "run", "org.mozilla.firefox"]
```

The browser is started detached, so closing mpv does not close it.

## Platforms

| System  | Status |
|---------|--------|
| Linux   | tested by hand (mpv 0.42.0, KDE Plasma, Firefox) and automated tests (Ubuntu package) |
| Windows | tested by hand on Windows 11 in a virtual machine (shinchiro build, Edge) and automated tests |
| macOS   | tested by hand on macOS 15 in a virtual machine (official mpv 0.42.0 build, Safari) and automated tests |

The [automated tests](tests/run_tests.py) run mpv on Linux, macOS and Windows
(GitHub Actions) with small test videos and a fake browser that records the
address it receives. They check that the button appears only for YouTube videos
and that the right page is opened. To run them locally: `python tests/run_tests.py`.

## Rebuilding the icon

`tools/build_icon.py` creates `fonts/uosc_yt_icon.otf` from uosc's
`uosc_icons.otf` (needs [fontTools](https://github.com/fonttools/fonttools)):

```
python3 tools/build_icon.py path/to/uosc_icons.otf fonts/uosc_yt_icon.otf
```

## See also

- [docata28/thumbfast](https://github.com/docata28/thumbfast) – a fork of
  thumbfast with instant YouTube thumbnails on the uosc timeline (YouTube's
  own storyboards, like on youtube.com).

## License

- Script, tests and tools: MIT, see [LICENSE](LICENSE).
- Icon font: derived from Google's Material Icons, Apache License 2.0, see
  [fonts/NOTICE.md](fonts/NOTICE.md).
