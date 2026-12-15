# ERT inversion cases

Inversion of electrical resistivity tomography (ERT) field data with
[pyGIMLi](https://www.pygimli.org), organised as case studies published as a static website.
Everything is driven by one config file per case (`config/*.yaml`).

## Pipeline

| Module | Folder | Description |
|--------|--------|-------------|
| M0 | `src/m00_load/` | Read the raw data file and plot the observed pseudosection |
| M1 | `src/m01_qc/` | Remove bad data, build the error model |
| M2 | `src/m02_invert/` | Inversion: model, data fit, chi2 / RMS |
| M3 | `src/m03_compare/` | Optional: compare with a model from another inversion (x, z, rho text file) |
| M4 | `src/m04_publish/` | Build `docs/`: one page per case plus an index |

## Setup

pyGIMLi needs Python 3.10 to 3.13.

```
py -3.12 -m venv ert-env
ert-env\Scripts\activate
pip install -r requirements.txt
```

## Use

1. Put the data in `data/raw/<site>/` (not committed).
2. Edit `config/project.yaml`: file, error model, inversion parameters.
3. Run `python -m src.pipeline --config config/project.yaml`.
4. Results go to `runs/<site>/<run_name>/`; the web pages are written to `docs/`.
