"""M2: pyGIMLi inversion. Saves model (x, z, rho), figures and fit statistics."""
import argparse
import json
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygimli as pg
from pygimli.physics import ert

from src.utils.config import load_config, run_dir


def color_limits(cfg, rho):
    p = cfg["plot"]
    vmin = p["vmin"] if p["vmin"] else float(np.percentile(rho, 2))
    vmax = p["vmax"] if p["vmax"] else float(np.percentile(rho, 98))
    return vmin, vmax


def run(cfg_path=None):
    cfg = load_config(cfg_path)
    data = pg.load(str(run_dir(cfg, "m01_qc") / "data_qc.ohm"))
    out = run_dir(cfg, "m02_invert")
    inv = cfg["inversion"]

    mgr = ert.ERTManager(data)
    kw = dict(lam=inv["lam"], robustData=inv["robust_data"], blockyModel=inv["blocky_model"],
              zWeight=inv["z_weight"], maxIter=inv["max_iter"], paraDX=inv["para_dx"],
              quality=inv["quality"], verbose=True)
    if inv.get("para_max_cell_size"):
        kw["paraMaxCellSize"] = inv["para_max_cell_size"]
    if inv.get("para_depth"):
        kw["paraDepth"] = inv["para_depth"]
    t0 = time.time()
    model = mgr.invert(**kw)
    elapsed = time.time() - t0

    mesh = mgr.paraDomain
    centers = np.array([[c.center().x(), c.center().y()] for c in mesh.cells()])
    model = np.array(model)
    np.savetxt(out / "model_xz_rho.csv",
               np.column_stack([centers[:, 0], centers[:, 1], model]),
               delimiter=",", header="x,z,rho (z = elevation, negative down)", comments="")
    mesh.save(str(out / "para_domain"))

    vmin, vmax = color_limits(cfg, model)
    fig, ax = plt.subplots(figsize=(10, 3.5))
    pg.show(mesh, model, ax=ax, cMin=vmin, cMax=vmax, cMap=cfg["plot"]["cmap"], logScale=True,
            label="Resistivity (ohm.m)", showMesh=False)
    ax.set_title(f"pyGIMLi inversion: chi2={mgr.inv.chi2():.2f}, RMS={mgr.inv.relrms():.1f}%")
    fig.savefig(out / "model_pygimli.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axs = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for ax, key, title in zip(axs, ["rhoa", "rhoa_calc"], ["Observed", "Calculated"]):
        vals = np.array(data["rhoa"]) if key == "rhoa" else np.array(mgr.inv.response)
        d2 = data.copy()
        d2["rhoa"] = vals
        ert.show(d2, ax=ax, cMin=vmin, cMax=vmax, cMap=cfg["plot"]["cmap"])
        ax.set_title(f"{title} apparent resistivity")
    fig.savefig(out / "data_fit.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    info = {"chi2": float(mgr.inv.chi2()), "rms_pct": float(mgr.inv.relrms()),
            "n_data": int(data.size()), "n_cells": int(mesh.cellCount()),
            "iterations": int(mgr.inv.maxIter()) if hasattr(mgr.inv, "maxIter") else None,
            "lam": inv["lam"], "elapsed_s": round(elapsed, 1),
            "rho_min": float(model.min()), "rho_max": float(model.max())}
    (out / "summary.json").write_text(json.dumps(info, indent=2))
    print("M2 done:", info)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    run(ap.parse_args().config)
