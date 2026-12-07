"""Public package interface for ``geometor.haeckel``.

Uses PEP 562 lazy attribute loading for ``assemble`` so Sphinx CI builds never
import ``photon_platform.publish.folio_assemble`` eagerly at package import time.
"""

from __future__ import annotations

import importlib

from .app import main, run

__version__ = "0.1.0"

_LAZY_SUBMODULES: frozenset[str] = frozenset(
    {"assemble", "figures", "promorphology", "radiolaria"}
)

__all__ = [
    "__version__",
    "main",
    "run",
]


def __getattr__(name: str) -> object:
    """Lazily load submodules on attribute access without eager CI imports."""
    if name in _LAZY_SUBMODULES:
        return importlib.import_module(f".{name}", __name__)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
