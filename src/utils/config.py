"""Config loading and run paths. Everything is driven by config/project.yaml."""
from pathlib import Path
import shutil
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path=None):
    path = Path(path) if path else ROOT / "config" / "project.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_dir(cfg, module=None):
    """runs/<site>/<run_name>[/<module>], created on demand."""
    d = ROOT / "runs" / cfg["site"]["name"] / cfg["site"]["run_name"]
    if module:
        d = d / module
    d.mkdir(parents=True, exist_ok=True)
    return d


def snapshot_config(cfg_path, cfg):
    """Copy the config into the run folder so the run is reproducible."""
    src = Path(cfg_path) if cfg_path else ROOT / "config" / "project.yaml"
    shutil.copy(src, run_dir(cfg) / "config.yaml")


def data_path(rel):
    p = Path(rel)
    return p if p.is_absolute() else ROOT / p
