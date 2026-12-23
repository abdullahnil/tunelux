"""Shared by the tests: nothing here may touch the user's own settings, VPNs or system.

Import this before anything from tunelux: its modules read the XDG folders when they are
imported. Settings go to a temporary folder and the commands Tunelux runs (warp-cli, nmcli,
pkexec, systemctl, …) are the stand-ins in testler/sahte.
"""

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SAHTE = KOK / "testler" / "sahte"
GECICI = Path(tempfile.mkdtemp(prefix="tunelux-test-"))
atexit.register(shutil.rmtree, GECICI, ignore_errors=True)

for degisken, ad in (("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"), ("XDG_STATE_HOME", "state")):
    os.environ[degisken] = str(GECICI / ad)
    (GECICI / ad).mkdir()
os.environ["PATH"] = f"{SAHTE}:{os.environ['PATH']}"
os.environ["LANGUAGE"] = os.environ["LANG"] = "en"
sys.dont_write_bytecode = True
sys.path.insert(0, str(KOK))


def bosalt() -> None:
    """Ayarları ve sahte istemcilerin durumunu siler: her test sıfırdan başlar."""
    for ad in ("config", "data", "state"):
        shutil.rmtree(GECICI / ad, ignore_errors=True)
        (GECICI / ad).mkdir()
