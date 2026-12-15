"""Run the whole chain for one config:  python -m src.pipeline --config config/project.yaml"""
import argparse

from src.m00_load import run as m00
from src.m01_qc import run as m01
from src.m02_invert import run as m02
from src.m03_compare import run as m03
from src.m04_publish import run as m04

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--skip-publish", action="store_true")
    a = ap.parse_args()
    for m in (m00, m01, m02, m03) + (() if a.skip_publish else (m04,)):
        m.run(a.config)
