"""AGPL-3.0 plugins (Essentia, compIAM). Off unless ENABLE_IAM_AGPL=true.

Nothing outside this package may import essentia or compiam; tests/test_licence.py checks it.
These wrappers are optional extras the MIT pipeline never needs.
"""

import os


def enabled() -> bool:
    return os.environ.get("ENABLE_IAM_AGPL", "").lower() == "true"


def require() -> None:
    if not enabled():
        raise RuntimeError("AGPL plugins are disabled; set ENABLE_IAM_AGPL=true to opt in")
