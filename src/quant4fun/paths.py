from __future__ import annotations

import os
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    override = os.getenv("QUANT4FUN_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return project_root() / "data"


def outputs_dir() -> Path:
    override = os.getenv("QUANT4FUN_OUTPUTS_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return project_root() / "outputs"
