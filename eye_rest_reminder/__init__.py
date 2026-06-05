"""Development import shim for running from the project root.

The real package lives under ``src/eye_rest_reminder``. This tiny shim lets
``python -m eye_rest_reminder.main`` work from the repository root even before
the project is installed in editable mode.
"""

from pathlib import Path

_src_package = Path(__file__).resolve().parent.parent / "src" / "eye_rest_reminder"

if _src_package.exists():
    __path__.append(str(_src_package))

