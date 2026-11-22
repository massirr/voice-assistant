"""executors.mac.run with subprocess and the network mocked: nothing opens, quits or downloads (spec #9)."""

import io
import subprocess

import pytest

from assistant.brain import ToolCall
from assistant.executors import mac


class FakeRun:
    """Stands in for subprocess.run; records every call, replays one result."""

    def __init__(self, code=0, out="", err="", raises=None):
        self.code, self.out, self.err, self.raises, self.calls = code, out, err, raises, []

    def __call__(self, args, **kw):
        self.calls.append((args, kw))
        if self.raises:
            raise self.raises
        return subprocess.CompletedProcess(args, self.code, self.out, self.err)


class Reply(io.BytesIO):
    """Stands in for urlopen's response; `final` is the URL after redirects."""

    def __init__(self, body, final):
        super().__init__(body)
        self.final = final

    def geturl(self):
        return self.final


@pytest.fixture
def sh(monkeypatch):
    fake = FakeRun()
    monkeypatch.setattr(mac.subprocess, "run", fake)
    return fake


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "Downloads").mkdir()
    return tmp_path


@pytest.fixture
def net(monkeypatch):
    urls = []

    def urlopen(url, timeout):
        urls.append((url, timeout))
        return Reply(b"file body", url)

    monkeypatch.setattr(mac.urllib.request, "urlopen", urlopen)
    return urls


def run(tool, /, **args):
    return mac.run(ToolCall(tool, args))


def test_open_app(sh):
    assert run("open_app", name="Safari") == (True, "opened Safari")
    assert sh.calls[0][0] == ["open", "-a", "Safari"]


def test_open_app_not_found(sh):
    sh.code, sh.err = 1, "Unable to find application named 'Nope'"
    ok, text = run("open_app", name="Nope")
    assert not ok and "Unable to find application named 'Nope'" in text


@pytest.mark.parametrize(
    "given, opened",
    [
        ("youtube.com", "https://youtube.com"),
        ("http://example.com/a", "http://example.com/a"),
        ("https://www.thomasmore.be", "https://www.thomasmore.be"),
        ("localhost:8000", "https://localhost:8000"),
    ],
)
def test_open_url_adds_https(sh, given, opened):
    assert run("open_url", url=given)[0]
    assert sh.calls[0][0] == ["open", opened]


@pytest.mark.parametrize(
    "url",
    ["file:///etc/passwd", "javascript:alert(1)", "ftp://x.com/a", "mailto:a@b.c", "https://"],
)
def test_open_url_refuses_other_schemes(sh, url):
    assert not run("open_url", url=url)[0]
    assert sh.calls == []


def test_web_search_encodes_query(sh):
    assert run("web_search", query="weather in Geel & more")[0]
    assert sh.calls[0][0] == ["open", "https://duckduckgo.com/?q=weather+in+Geel+%26+more"]


def test_close_app_passes_name_as_argument(sh):
    evil = 'x" to quit\ndo shell script "rm -rf ~'
    assert run("close_app", name=evil)[0]
    args = sh.calls[0][0]
    assert args[0] == "osascript" and args[-1] == evil
    assert all(evil not in a for a in args[:-1])  # never pasted into the script


def test_close_app_failure(sh):
    sh.code, sh.err = 1, "execution error"
    assert run("close_app", name="Word") == (False, "could not quit 'Word': execution error")


def test_download_saves_to_downloads(home, net):
    ok, text = run("download_file", url="https://example.com/a.pdf")
    assert ok, text
    assert (home / "Downloads" / "a.pdf").read_bytes() == b"file body"
    assert net == [("https://example.com/a.pdf", mac.TIMEOUT)]  # timeout on the download


def test_download_without_filename_and_to_dest(home, net):
    (home / "Desktop").mkdir()
    assert run("download_file", url="https://example.com", dest="Desktop")[0]
    assert (home / "Desktop" / "download").exists()


@pytest.mark.parametrize("dest", ["../", "../../etc", "/etc", "Downloads/../../x"])
def test_download_dest_must_stay_in_home(home, net, dest):
    ok, text = run("download_file", url="https://example.com/a.pdf", dest=dest)
    assert not ok and "outside your home folder" in text
    assert net == []


def test_download_never_overwrites(home, net):
    (home / "Downloads" / "a.pdf").write_bytes(b"mine")
    assert not run("download_file", url="https://example.com/a.pdf")[0]
    assert (home / "Downloads" / "a.pdf").read_bytes() == b"mine"
    assert net == []


def test_download_only_http(home, net):
    assert not run("download_file", url="file:///etc/passwd")[0]
    assert net == []


def test_download_failure_leaves_no_file(home, monkeypatch):
    class Broken(Reply):
        def read(self, *a):
            raise OSError("connection reset")

    monkeypatch.setattr(mac.urllib.request, "urlopen", lambda url, timeout: Broken(b"", url))
    ok, text = run("download_file", url="https://example.com/a.pdf")
    assert not ok and "connection reset" in text
    assert not (home / "Downloads" / "a.pdf").exists()


def test_download_file_appearing_late_survives(home, net, monkeypatch):
    # race: the file appears between the exists() check and the open(); it must not be deleted
    target = home / "Downloads" / "a.pdf"
    real_exists = mac.Path.exists
    monkeypatch.setattr(mac.Path, "exists", lambda p: False if p == target else real_exists(p))
    target.write_bytes(b"mine")
    ok, text = run("download_file", url="https://example.com/a.pdf")
    assert not ok and "exists" in text
    assert target.read_bytes() == b"mine"


def test_download_redirect_to_other_scheme_refused(home, monkeypatch):
    monkeypatch.setattr(
        mac.urllib.request, "urlopen", lambda url, timeout: Reply(b"x", "ftp://evil/a.pdf")
    )
    assert not run("download_file", url="https://example.com/a.pdf")[0]
    assert not (home / "Downloads" / "a.pdf").exists()


def test_run_shell(sh, home, monkeypatch):
    monkeypatch.setenv("SECRET_TOKEN", "x")
    sh.code, sh.out = 0, "hi\n"
    assert run("run_shell", command="echo hi") == (True, "exit code 0\nhi")
    args, kw = sh.calls[0]
    assert args == ["zsh", "-c", "echo hi"]
    assert set(kw["env"]) == {"PATH", "HOME"}  # minimal environment, no secrets passed on
    assert kw["timeout"] == 30


def test_run_shell_caps_output_and_reports_exit_code(sh):
    sh.code, sh.out, sh.err = 3, "a" * 5000, "boom"
    ok, text = run("run_shell", command="x")
    assert not ok and text.startswith("exit code 3\n")
    assert "a" * 2000 in text and "a" * 2001 not in text and "cut at 2000" in text


def test_timeout_is_a_failure(sh):
    sh.raises = subprocess.TimeoutExpired("zsh", 30)
    assert run("run_shell", command="sleep 99") == (False, "run_shell: timed out after 30 s")


def test_unknown_tool_runs_nothing(sh):
    assert run("format_disk") == (False, "unknown tool 'format_disk', nothing ran")
    assert sh.calls == []


@pytest.mark.parametrize(
    "tool, args",
    [
        ("open_app", {"name": "Safari"}),
        ("open_url", {"url": "youtube.com"}),
        ("web_search", {"query": "x"}),
        ("close_app", {"name": "Safari"}),
    ],
)
def test_no_shell_true_outside_run_shell(sh, tool, args):
    run(tool, **args)
    for argv, kw in sh.calls:
        assert isinstance(argv, list) and not kw.get("shell")


def test_download_uses_no_subprocess(sh, home, net):
    run("download_file", url="https://example.com/a.pdf")
    assert sh.calls == []
