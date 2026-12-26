"""Temporary folders are gone afterwards: after an error, and after a run that was stopped by force."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from throwaway import sweep, throwaway


def left(kind):
    return list(Path(tempfile.gettempdir()).glob(f"dash-{kind}-*"))


def test_it_goes_also_after_an_error():
    with pytest.raises(ValueError):
        with throwaway("trial") as folder:
            (folder / "deep").mkdir()
            (folder / "deep" / "file").write_text("x")
            raise ValueError
    assert not folder.exists()


def test_the_next_run_clears_what_a_killed_one_left():
    code = ("import os, sys; sys.path.insert(0, sys.argv[1]); from throwaway import throwaway\n"
            "with throwaway('killed') as folder: (folder / 'x').write_text('x'); print(folder, flush=True); os._exit(9)")
    tools = str(Path(__file__).resolve().parent.parent / "tools")
    folder = Path(subprocess.run([sys.executable, "-c", code, tools], capture_output=True, text=True).stdout.strip())
    assert folder.exists()
    with throwaway("killed") as mine:
        assert not folder.exists() and mine.exists()
        sweep("killed")
        assert mine.exists()  # this one still runs
    assert left("killed") == []


def test_folders_of_others_are_left_alone():
    other = Path(tempfile.mkdtemp(prefix="dash-other-"))
    try:
        sweep("other")
        assert other.exists()
    finally:
        os.rmdir(other)


@pytest.mark.parametrize("scene, code", [("def play(d): pass", 0), ("def play(d): raise SystemExit(3)", 3)])
def test_a_scene_leaves_nothing(tmp_path, scene, code):
    file = tmp_path / "scene.py"
    file.write_text(scene, encoding="utf-8")
    root, own = Path(__file__).resolve().parent.parent, tmp_path / "temp"
    own.mkdir()  # other scenes may run on this computer at the same time, so this one gets a temporary folder to itself
    quiet = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software", "TEMP": str(own), "TMP": str(own), "TMPDIR": str(own)}
    quiet.pop("DASH_HOME", None)
    done = subprocess.run([sys.executable, str(root / "tools/drive.py"), str(file), "--out", str(tmp_path)],
                          capture_output=True, text=True, timeout=60, env=quiet)
    assert done.returncode == code, done.stderr[-800:]
    assert not list(own.glob("dash-*"))
