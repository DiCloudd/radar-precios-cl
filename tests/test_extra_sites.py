"""🏔️ El force-push de gh-pages debe conservar el sitio de Radar Outdoor (rama outdoor-site -> carpeta outdoor/)."""
import subprocess
from pathlib import Path

import publisher


def _run(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


def test_extra_site_branch_is_copied_into_its_folder(tmp_path: Path):
    remote = tmp_path / "remote.git"
    _run("git", "init", "-q", "--bare", str(remote), cwd=tmp_path)
    src = tmp_path / "src"
    src.mkdir()
    (src / "index.html").write_text("outdoor")
    _run("git", "init", "-q", "-b", "outdoor-site", cwd=src)
    _run("git", "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A", cwd=src)
    _run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x", cwd=src)
    _run("git", "push", "-q", str(remote), "outdoor-site", cwd=src)

    work = tmp_path / "work"
    work.mkdir()
    (work / "data.json").write_text("{}")
    publisher._include_extra_sites(work, str(remote), None, tmp_path)
    assert (work / "outdoor" / "index.html").read_text() == "outdoor"
    assert not (work / "outdoor" / ".git").exists()
    assert (work / "data.json").exists()


def test_missing_extra_branch_is_ignored(tmp_path: Path):
    remote = tmp_path / "empty.git"
    _run("git", "init", "-q", "--bare", str(remote), cwd=tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    publisher._include_extra_sites(work, str(remote), None, tmp_path)
    assert not (work / "outdoor").exists()
