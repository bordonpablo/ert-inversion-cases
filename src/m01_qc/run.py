"""M1: QC / filtering of the data and error model."""
import argparse
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygimli as pg
from pygimli.physics import ert

from src.utils.config import load_config, run_dir


def run(cfg_path=None):
    cfg = load_config(cfg_path)
    data = pg.load(str(run_dir(cfg, "m00_load") / "data_raw.ohm"))
    out = run_dir(cfg, "m01_qc")
    qc, em = cfg["qc"], cfg["error_model"]
    n0 = data.size()

    rhoa = np.array(data["rhoa"])
    keep = rhoa > (qc.get("rhoa_min") or 0.0)
    if qc.get("rhoa_max"):
        keep &= rhoa < qc["rhoa_max"]
    data.remove(~keep)

    data["err"] = ert.estimateError(data, relativeError=em["relative_pct"] / 100.0,
                                    absoluteUError=em["absolute_u_V"])
    if qc.get("max_error_pct"):
        data.remove(np.array(data["err"]) * 100 > qc["max_error_pct"])
    data.save(str(out / "data_qc.ohm"))

    fig, axs = plt.subplots(1, 2, figsize=(10, 3))
    axs[0].hist(np.log10(np.array(data["rhoa"])), bins=40)
    axs[0].set_xlabel("log10 rhoa (ohm.m)")
    axs[1].hist(np.array(data["err"]) * 100, bins=40)
    axs[1].set_xlabel("estimated error (%)")
    fig.savefig(out / "qc_histograms.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    info = {"n_before": int(n0), "n_after": int(data.size()), "removed": int(n0 - data.size())}
    (out / "summary.json").write_text(json.dumps(info, indent=2))
    print("M1 done:", info)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    run(ap.parse_args().config)
