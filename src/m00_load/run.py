"""M0: load the raw ERT file into a pyGIMLi DataContainerERT and plot the observed pseudosection."""
import argparse
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygimli as pg
from pygimli.physics import ert

from src.utils.config import load_config, run_dir, data_path, snapshot_config


def load_data(cfg):
    path = data_path(cfg["site"]["data_file"])
    fmt = cfg["site"]["data_format"].lower()
    if fmt == "res2dinv":
        # pyGIMLi ships a Res2DInv importer; its location has changed between versions
        from pygimli.physics.ert import importData as imp
        reader = getattr(imp, "importRes2dInv", None) or getattr(ert, "importRes2dInv")
        data = reader(str(path))
    else:
        data = ert.load(str(path))
    if not data.haveData("k"):
        data["k"] = ert.geometricFactors(data)
    if not data.haveData("rhoa"):
        data["rhoa"] = data["r"] * data["k"]
    return data


def run(cfg_path=None):
    cfg = load_config(cfg_path)
    out = run_dir(cfg, "m00_load")
    snapshot_config(cfg_path, cfg)
    data = load_data(cfg)
    data.save(str(out / "data_raw.ohm"))

    fig, ax = plt.subplots(figsize=(10, 3.5))
    ert.show(data, ax=ax, cMap=cfg["plot"]["cmap"])
    ax.set_title(f"Observed apparent resistivity ({data.size()} data)")
    fig.savefig(out / "pseudosection_raw.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    info = {"n_data": int(data.size()), "n_electrodes": int(data.sensorCount()),
            "rhoa_min": float(min(data["rhoa"])), "rhoa_max": float(max(data["rhoa"]))}
    (out / "summary.json").write_text(json.dumps(info, indent=2))
    print("M0 done:", info)
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    run(ap.parse_args().config)
