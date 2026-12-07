"""X-13ARIMA-SEATS runner.

statsmodels' wrapper expects the plain `x13as` program, but the binary installed by the `x13binary`
package is the HTML-output build. We therefore call the program directly with a specification file
and read the saved series (.d10 seasonal factors, .d11 adjusted, .d12 trend, .d13 irregular) and the
diagnostics file (.udg), which works with either build.

The program is located via, in order: environment variable X13_PATH, the `x13binary` package,
`x13as`/`x13as.exe`/`x13as_html` on PATH.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd


class X13NotAvailable(RuntimeError):
    pass


def find_x13() -> str:
    env = os.environ.get("X13_PATH")
    if env and Path(env).exists():
        return env
    try:
        import x13binary
        p = x13binary.find_x13_bin()
        if Path(p).exists():
            return p
    except Exception:  # noqa: BLE001
        pass
    for name in ("x13as", "x13as.exe", "x13as_html", "x13as_html.exe"):
        p = shutil.which(name)
        if p:
            return p
    raise X13NotAvailable("X-13ARIMA-SEATS program not found. Install it with `pip install x13binary` "
                          "or set X13_PATH to the full path of x13as.exe.")


def _spec(series: pd.Series, settings: dict) -> str:
    start = series.index[0]
    vals = "\n".join(f"{v:.6f}" for v in series.to_numpy(float))
    transform = settings.get("transform", "auto")
    spec = f"""series{{
 title="cpi"
 start={start.year}.{start.month}
 period=12
 data=(
{vals}
 )
}}
transform{{function={transform}}}
"""
    if settings.get("automodel", True):
        spec += "automdl{}\n"
    if settings.get("outliers", True):
        spec += "outlier{}\n"
    spec += "x11{save=(d10 d11 d12 d13)}\n"
    return spec


def _read_saved(path: Path) -> pd.Series:
    rows = []
    for line in path.read_text().splitlines()[2:]:
        parts = line.split()
        if len(parts) == 2:
            rows.append((f"{parts[0][:4]}-{parts[0][4:6]}", float(parts[1])))
    return pd.Series(dict(rows))


def parse_udg(text: str) -> dict:
    kv = {}
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            kv[k.strip()] = v.strip()
    def f(key):
        try:
            return float(kv[key].split()[0])
        except (KeyError, ValueError, IndexError):
            return None
    m = {f"M{i}": f(f"f3.m{i:02d}") for i in range(1, 12)}
    return dict(arima_model=kv.get("arimamdl"), aicc=f("aicc"), transform=kv.get("aictrans", kv.get("transform")),
                mode=kv.get("finmode"), M_statistics=m, Q=f("f3.q"), Q_M2=f("f3.qm2"),
                stable_seasonality_F=f("f2.fsb1"), identifiable_seasonality_F=f("f2.fsd8"),
                residual_seasonality_qs_adjusted=f("qssadj"))


def run_x13(series: pd.Series, settings: dict | None = None) -> tuple[pd.DataFrame, dict]:
    settings = settings or {}
    exe = find_x13()
    with tempfile.TemporaryDirectory() as tmp:
        tmpd = Path(tmp)
        (tmpd / "cpi.spc").write_text(_spec(series, settings))
        proc = subprocess.run([exe, str(tmpd / "cpi"), "-s", "-q"], capture_output=True, text=True, timeout=120)
        d11 = tmpd / "cpi.d11"
        if not d11.exists():
            err = (tmpd / "cpi_err.html").read_text()[:600] if (tmpd / "cpi_err.html").exists() else proc.stdout[-600:]
            raise RuntimeError(f"X-13 did not produce an adjusted series: {re.sub('<[^>]+>', ' ', err)}")
        sa, sf, tr, irr = (_read_saved(tmpd / f"cpi.{e}") for e in ("d11", "d10", "d12", "d13"))
        udg = (tmpd / "cpi.udg").read_text() if (tmpd / "cpi.udg").exists() else ""
    idx = [str(p) for p in series.index]
    out = pd.DataFrame({"ref_month": idx, "original": series.to_numpy(float)})
    out["adjusted"] = sa.reindex(idx).to_numpy()
    sf_scale = 100.0 if sf.reindex(idx).mean() > 10 else 1.0   # multiplicative factors are saved as percentages
    out["seasonal_factor"] = sf.reindex(idx).to_numpy() / sf_scale
    out["trend"] = tr.reindex(idx).to_numpy()
    out["irregular"] = irr.reindex(idx).to_numpy() / (100.0 if irr.reindex(idx).mean() > 10 else 1.0)
    diag = parse_udg(udg)
    diag["method"] = "X-13ARIMA-SEATS (X-11 filters, automatic ARIMA model)"
    diag["program"] = Path(exe).name
    return out, diag
