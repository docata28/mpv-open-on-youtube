"""Runs open-on-youtube.lua in mpv (no window, no sound) on the test files.

For every case it checks:
  - whether a YouTube video was detected (the uosc button would be shown),
  - the detected page address,
  - whether pressing the button started the "browser" with that address
    (a fake opener records it instead of opening a real browser).
It also checks the default opener chosen for this operating system.
Usage: python tests/run_tests.py [path-to-mpv]
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "tests" / "media"
SCRIPT = ROOT / "open-on-youtube.lua"
HELPER = ROOT / "tests" / "test_helper.lua"
FAKE = ROOT / "tests" / "fake_opener.py"
MPV = sys.argv[1] if len(sys.argv) > 1 else "mpv"

YT = "https://www.youtube.com/watch?v="
CASES = [
    # (description, file, expected page or None)
    ("yt-dlp file name with a YouTube ID", "Some video [dQw4w9WgXcQ].mkv", YT + "dQw4w9WgXcQ"),
    ("YouTube address in metadata (purl)", "downloaded.mkv", YT + "jNQXAC9IVRw"),
    ("stream: youtu.be address", "https://youtu.be/dQw4w9WgXcQ?si=abc", YT + "dQw4w9WgXcQ"),
    ("stream: YouTube Shorts address", "https://www.youtube.com/shorts/jNQXAC9IVRw", YT + "jNQXAC9IVRw"),
    ("stream: watch address in a playlist", "https://www.youtube.com/watch?list=PL1&v=dQw4w9WgXcQ&t=30s", YT + "dQw4w9WgXcQ"),
    ("stream: other site", "https://vimeo.com/76979871", None),
    ("plain local file", "plain video.mkv", None),
    ("other site: address in metadata, ID-like name", "Other site with metadata [abcdefghijk].mkv", None),
    ("other site: no metadata, ID not valid for YouTube", "Other site without metadata [x1y2z3w4v5d].mkv", None),
]

EXPECTED_DEFAULT = {"win32": "rundll32 url.dll,FileProtocolHandler", "darwin": "open"}.get(sys.platform, "xdg-open")


def run_case(tmp, name, rel, expected):
    result_file = Path(tmp) / f"result-{name}.json"
    opened_file = Path(tmp) / f"opened-{name}.json"
    log_file = Path(tmp) / f"mpv-{name}.log"
    env = dict(os.environ, OOY_TEST_RESULT=str(result_file), OOY_TEST_OPENED=str(opened_file),
               OOY_TEST_STREAM=str(MEDIA / "plain video.mkv"))
    opener = json.dumps([sys.executable, str(FAKE)])
    # web addresses are played from a local file by test_helper.lua (no network)
    media = rel if rel.startswith("http") else str(MEDIA / rel)
    cmd = [MPV, "--no-config", "--ytdl=no", "--vo=null", "--ao=null", "--pause", "--idle=no",
           f"--script={SCRIPT}", f"--script={HELPER}",
           f"--script-opts-append=open_on_youtube-opener={opener}",
           f"--log-file={log_file}", media]
    subprocess.run(cmd, env=env, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    errors = []
    if not result_file.exists():
        return [f"mpv did not report a result (log: {log_file})"], log_file
    got = json.loads(result_file.read_text(encoding="utf-8"))
    if got.get("available") is not (expected is not None):
        errors.append(f"button shown = {got.get('available')}, expected {expected is not None}")
    if (got.get("url") or None) != expected:
        errors.append(f"page = {got.get('url')!r}, expected {expected!r}")

    # the opener runs detached – wait for it
    deadline = time.time() + (8 if expected else 2)
    while time.time() < deadline and not opened_file.exists():
        time.sleep(0.2)
    if expected:
        if not opened_file.exists():
            errors.append("browser was not started")
        else:
            args = json.loads(opened_file.read_text(encoding="utf-8"))
            if args != [expected]:
                errors.append(f"browser got {args}, expected [{expected!r}]")
    elif opened_file.exists():
        errors.append("browser was started for a non-YouTube video")
    return errors, log_file


def main():
    print(f"system: {sys.platform}, mpv: {MPV}")
    failed = 0
    default_checked = False
    with tempfile.TemporaryDirectory() as tmp:
        for i, (desc, rel, expected) in enumerate(CASES):
            errors, log_file = run_case(tmp, str(i), rel, expected)
            if not default_checked and log_file.exists():
                log = log_file.read_text(encoding="utf-8", errors="replace")
                default_checked = True
                if f"default opener: {EXPECTED_DEFAULT}" not in log:
                    errors.append(f"default opener is not {EXPECTED_DEFAULT}")
                else:
                    print(f"ok    default opener on this system: {EXPECTED_DEFAULT}")
            if errors:
                failed += 1
                print(f"FAIL  {desc} ({rel})")
                if os.environ.get("GITHUB_ACTIONS"):
                    # shown as an annotation on the run page and in the API
                    print(f"::error title={sys.platform}: {desc}::" + "; ".join(errors))
                for e in errors:
                    print(f"        - {e}")
                if log_file.exists():
                    tail = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
                    relevant = [l for l in tail if "open_on_youtube" in l or "error" in l.lower()]
                    for l in relevant[-15:]:
                        print("        | " + l)
            else:
                shown = "button + opened " + expected if expected else "no button, nothing opened"
                print(f"ok    {desc}: {shown}")
    print(f"\n{len(CASES) - failed}/{len(CASES)} cases passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
