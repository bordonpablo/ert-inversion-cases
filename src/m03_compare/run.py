"""M3: compare the pyGIMLi model with a Res2DInv model exported as text (x, z, rho)."""
import argparse
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

from src.utils.config import load_config, run_dir, data_path


def read_xyz(path, z_is_depth):
    arr = np.genfromtxt(path, comments="#", delimiter=None)
    arr = arr[~np.isnan(arr).any(axis=1)][:, :3]
    x, z, rho = arr[:, 0], arr[:, 1], arr[:, 2]
    return x, (-z if z_is_depth else z), rho


def on_grid(x, z, rho, gx, gz):
    pts = np.column_stack([x, z])
    lin = LinearNDInterpolator(pts, np.log10(rho))(gx, gz)
    near = NearestNDInterpolator(pts, np.log10(rho))(gx, gz)
    return np.where(np.isnan(lin), np.nan, lin), near


def run(cfg_path=None):
    cfg = load_config(cfg_path)
    ref = cfg.get("reference")
    if not ref or not ref.get("model_xyz") or not data_path(ref["model_xyz"]).exists():
        print("M3 skipped: no Res2DInv reference model found.")
        return
    out = run_dir(cfg, "m03_compare")
    pg_csv = np.genfromtxt(run_dir(cfg, "m02_invert") / "model_xz_rho.csv", delimiter=",", skip_header=1)
    rx, rz, rrho = read_xyz(data_path(ref["model_xyz"]), ref["z_is_depth"])

    # common grid over the overlap of both models
    x0, x1 = max(pg_csv[:, 0].min(), rx.min()), min(pg_csv[:, 0].max(), rx.max())
    z0, z1 = max(pg_csv[:, 1].min(), rz.min()), min(pg_csv[:, 1].max(), rz.max())
    gx, gz = np.meshgrid(np.linspace(x0, x1, 300), np.linspace(z0, z1, 120))
    a, _ = on_grid(pg_csv[:, 0], pg_csv[:, 1], pg_csv[:, 2], gx, gz)
    b, _ = on_grid(rx, rz, rrho, gx, gz)
    diff = a - b                                     # log10(pyGIMLi / Res2DInv)

    vmin = cfg["plot"]["vmin"] or float(10 ** np.nanpercentile(np.r_[a.ravel(), b.ravel()], 2))
    vmax = cfg["plot"]["vmax"] or float(10 ** np.nanpercentile(np.r_[a.ravel(), b.ravel()], 98))
    fig, axs = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
    for ax, field, title in zip(axs[:2], [a, b], ["pyGIMLi", "Res2DInv"]):
        im = ax.pcolormesh(gx, gz, field, cmap=cfg["plot"]["cmap"], vmin=np.log10(vmin),
                           vmax=np.log10(vmax), shading="auto")
        ax.set_title(title)
        cb = fig.colorbar(im, ax=ax)
        cb.set_label("log10 resistivity (ohm.m)")
    im = axs[2].pcolormesh(gx, gz, diff, cmap="RdBu_r", vmin=-0.5, vmax=0.5, shading="auto")
    axs[2].set_title("log10(pyGIMLi / Res2DInv)")
    fig.colorbar(im, ax=axs[2]).set_label("log10 ratio")
    for ax in axs:
        ax.set_ylabel("elevation (m)")
    axs[2].set_xlabel("x (m)")
    fig.savefig(out / "comparison.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    ok = ~np.isnan(diff)
    info = {"corr_log_rho": float(np.corrcoef(a[ok], b[ok])[0, 1]),
            "median_abs_log10_diff": float(np.median(np.abs(diff[ok]))),
            "pct_within_factor_1_5": float(100 * np.mean(np.abs(diff[ok]) < np.log10(1.5))),
            "res2dinv_rms_pct": ref.get("rms_pct")}
    (out / "summary.json").write_text(json.dumps(info, indent=2))
    print("M3 done:", info)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    run(ap.parse_args().config)
