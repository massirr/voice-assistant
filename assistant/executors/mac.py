"""macOS executor: run one tool call, return (ok, short text). Never asks the user: confirm (#1) runs before."""

import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

TIMEOUT = 30  # seconds, for every command and the download
CAP = 2000  # characters of run_shell output
# "javascript:x", "file:/etc", "mailto:a": a scheme without "//"; "localhost:8000" is a host with a port
_BARE_SCHEME = re.compile(r"[a-z][a-z0-9+-]*:(?!\d)", re.I)


def run(call):
    """Execute `call` (a ToolCall). Returns (ok, text); never raises."""
    tool = TOOLS.get(call.name)
    if tool is None:
        return False, f"unknown tool {call.name!r}, nothing ran"
    try:
        return tool(**call.arguments)
    except subprocess.TimeoutExpired:
        return False, f"{call.name}: timed out after {TIMEOUT} s"
    except (OSError, ValueError, TypeError) as e:
        return False, f"{call.name}: {e}"


def _cmd(args):
    # always a list, never shell=True: model text stays one argument, it can't add commands
    r = subprocess.run(args, capture_output=True, text=True, timeout=TIMEOUT)
    return r.returncode == 0, (r.stderr or r.stdout).strip()


def _http(url):
    """URL with https:// added when it has no scheme; ValueError unless http(s)."""
    url = url.strip()
    if "://" not in url and not _BARE_SCHEME.match(url):
        url = "https://" + url
    parts = urllib.parse.urlparse(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise ValueError(f"only http(s) links, not {url!r}")
    return url


def open_app(name):
    ok, err = _cmd(["open", "-a", name])
    return (True, f"opened {name}") if ok else (False, f"could not open {name!r}: {err}")


def open_url(url):
    url = _http(url)
    ok, err = _cmd(["open", url])
    return (True, f"opened {url}") if ok else (False, f"could not open {url}: {err}")


def web_search(query):
    url = "https://duckduckgo.com/?q=" + urllib.parse.quote_plus(query)
    ok, err = _cmd(["open", url])
    return (True, f"searched for {query!r}") if ok else (False, f"could not search: {err}")


# the app name arrives as argv, never pasted into the script; "is running" so quitting never launches it first
_QUIT = [
    "on run argv",
    "if application (item 1 of argv) is running then tell application (item 1 of argv) to quit",
    "end run",
]


def close_app(name):
    ok, err = _cmd(["osascript", *[a for line in _QUIT for a in ("-e", line)], name])
    return (True, f"quit {name}") if ok else (False, f"could not quit {name!r}: {err}")


def download_file(url, dest="Downloads"):
    url = _http(url)
    home = Path.home().resolve()
    folder = (home / dest).resolve()
    if not folder.is_relative_to(home):
        return False, f"{dest!r} is outside your home folder"
    if not folder.is_dir():
        return False, f"folder {folder} does not exist"
    name = Path(urllib.parse.unquote(urllib.parse.urlparse(url).path)).name
    target = folder / (name if name not in ("", ".", "..") else "download")
    if target.exists():
        return False, f"{target} already exists, not overwritten"
    with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
        if urllib.parse.urlparse(r.geturl()).scheme not in ("http", "https"):
            return False, f"redirected to {r.geturl()!r}, only http(s) links"
        # "x": fails instead of overwriting, even if the file appeared after the check above
        with open(target, "xb") as f:
            try:
                shutil.copyfileobj(r, f)
            except BaseException:
                target.unlink()  # our own half-downloaded file, never someone else's
                raise
    return True, f"saved {target}"


def run_shell(command):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(Path.home())}
    r = subprocess.run(
        ["zsh", "-c", command], capture_output=True, text=True, timeout=TIMEOUT, env=env
    )
    out = (r.stdout + r.stderr).strip()
    if len(out) > CAP:
        out = out[:CAP] + f"\n[output cut at {CAP} characters]"
    return r.returncode == 0, f"exit code {r.returncode}\n{out}"


TOOLS = {
    f.__name__: f for f in (open_app, open_url, web_search, close_app, download_file, run_shell)
}
