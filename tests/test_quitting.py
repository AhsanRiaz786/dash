"""The real Dash on the real system: it quits cleanly after a copied picture, and listens on no port."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


@pytest.mark.parametrize("mode, heard", [("picture", []), ("words", ["The selected words"])])
def test_dash_quits_cleanly_and_the_picture_stays(mode, heard):
    alone = {name: value for name, value in os.environ.items() if not name.startswith(("QT_", "DASH_", "QSG_"))}
    done = subprocess.run([sys.executable, str(Path(__file__).with_name("quitting.py")), "hold", mode],
                          capture_output=True, text=True, timeout=90, env=alone)
    found = json.loads(done.stdout.splitlines()[-1]) if done.stdout else {"errors": done.stderr}
    assert found.get("platform") == "windows", found
    assert found["code"] == 0, found
    assert found["ports"] == []
    if found["locked"]:
        pytest.skip("Quit cleanly. The screen is locked, so Windows lets nobody look at a clipboard")
    assert found["heard"] == heard and found["picture"] == [400, 300]
    assert 8 in found["left"] or 2 in found["left"], found  # a picture, also after Dash has gone
