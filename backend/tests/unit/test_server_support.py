"""`open_fds_in` (change `fix-open-fds-race`): it must report the files a process really holds open
and must not fail when a descriptor is closed while the listing is being read.

The process is a real child, so `/proc/<pid>/fd` is the real thing (Linux only, like the
end-to-end tests that use the helper). The race is reproduced deterministically: the link of one
descriptor is made to disappear at the moment it is read.
"""

import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.server_support import Server, open_fds_in

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="needs /proc")

HOLDER = (
    "import sys, time\n"
    "held = [open(path) for path in sys.argv[1:]]\n"
    "print('ready', flush=True)\n"
    "time.sleep(60)\n"
)


def start(tmp_path: Path, *paths: Path) -> Server:
    process = subprocess.Popen(  # noqa: S603 - fixed command, no outside input
        [sys.executable, "-c", HOLDER, *map(str, paths)],
        stdout=subprocess.PIPE,
    )
    assert process.stdout is not None
    assert process.stdout.readline().strip() == b"ready"
    return Server(port=0, temp_dir=tmp_path, log=tmp_path / "log", process=process)


@pytest.fixture
def spool(tmp_path: Path) -> Path:
    directory = tmp_path / "spool"
    directory.mkdir()
    return directory


@pytest.fixture
def stop_servers() -> Iterator[list[Server]]:
    servers: list[Server] = []
    yield servers
    for server in servers:
        server.process.kill()
        server.process.wait()
        if server.process.stdout:
            server.process.stdout.close()


def test_a_file_of_the_directory_that_is_held_open_is_reported(
    tmp_path: Path, spool: Path, stop_servers: list[Server]
) -> None:
    held, elsewhere = spool / "held.tmp", tmp_path / "elsewhere.tmp"
    held.write_text("x")
    elsewhere.write_text("x")
    server = start(tmp_path, held, elsewhere)
    stop_servers.append(server)
    assert open_fds_in(server, spool) == [str(held)]


def test_a_deleted_file_that_is_still_held_open_is_reported(
    tmp_path: Path, spool: Path, stop_servers: list[Server]
) -> None:
    held = spool / "gone.tmp"
    held.write_text("x")
    server = start(tmp_path, held)
    stop_servers.append(server)
    held.unlink()
    assert open_fds_in(server, spool) == [f"{held} (deleted)"]


def test_nothing_is_reported_when_no_file_of_the_directory_is_held(
    tmp_path: Path, spool: Path, stop_servers: list[Server]
) -> None:
    server = start(tmp_path)
    stop_servers.append(server)
    assert open_fds_in(server, spool) == []


def test_a_descriptor_closed_between_the_listing_and_the_read_is_skipped(
    tmp_path: Path, spool: Path, stop_servers: list[Server], monkeypatch: pytest.MonkeyPatch
) -> None:
    closing, still_held = spool / "closing.tmp", spool / "still_held.tmp"
    closing.write_text("x")
    still_held.write_text("x")
    server = start(tmp_path, closing, still_held)
    stop_servers.append(server)
    real_readlink = os.readlink

    def readlink(path: str | os.PathLike[str]) -> str:
        target = real_readlink(path)
        if target == str(closing):  # the descriptor goes away right after being listed
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return target

    monkeypatch.setattr(os, "readlink", readlink)
    assert open_fds_in(server, spool) == [str(still_held)]


def test_a_process_that_is_gone_is_not_hidden(tmp_path: Path, spool: Path) -> None:
    server = start(tmp_path)
    server.process.kill()
    server.process.wait()
    if server.process.stdout:
        server.process.stdout.close()
    with pytest.raises(FileNotFoundError):
        open_fds_in(server, spool)
