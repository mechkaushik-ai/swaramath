import subprocess
import sys

import swaramath
from swaramath.cli import main


def test_version_matches_package():
    out = subprocess.run(
        [sys.executable, "-m", "swaramath.cli", "--version"], capture_output=True, text=True
    )
    assert out.returncode == 0
    assert out.stdout.strip() == f"swaramath {swaramath.__version__}"


def test_main_without_args_returns_zero():
    assert main([]) == 0
