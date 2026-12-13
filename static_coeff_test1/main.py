"""
main.py
=======
Kriging-driven selection of CFD cases for a 2D airfoil, in the spirit of
Da Ronch, Ghoreyshi & Badcock (2011), reduced to the simplest useful form.

Inputs  : angle of attack (-10 to 30 deg) and Reynolds number (Mach 0.05 to 0.2 equivalent)
Outputs : Cl, Cd, Cm (one kriging model each)

Algorithm
  1. Initial sample: the 4 corners of the (AoA, Re) box plus 2 interior points.
  2. Fit a kriging model (linear trend + Matern correlation) to each coefficient.
  3. Run the next CFD case where the kriging error estimate is largest.
  4. Repeat 2-3 until the error estimate is small or the case budget is used up.
  5. Evaluate the final model on a fine table and take CL_alpha, Cm_alpha from it.

Usage
  python main.py --mock     test the logic with an analytic stand-in, no Fluent needed
  python main.py            real run, calls run_case() for every selected case

Every finished case is appended to samples.csv, so an interrupted run resumes
where it stopped instead of repeating CFD cases.
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel as C
from sklearn.gaussian_process.kernels import Matern
from sklearn.linear_model import LinearRegression

from run_case import mach_to_re, re_to_velocity, run_case

warnings.filterwarnings("ignore", category=ConvergenceWarning)

# ======================================================================================
# Settings
# ======================================================================================

MOCK = "--mock" in sys.argv

ALPHA_RANGE = (-10.0, 30.0)                 # deg
MACH_RANGE = (0.05, 0.20)                   # Mach 0 would mean Re = 0, so start at 0.05
RE_RANGE = (mach_to_re(MACH_RANGE[0]), mach_to_re(MACH_RANGE[1]))

N_ALPHA = 41                                # table nodes in alpha (1 deg steps)
N_RE = 7                                    # table nodes in Re

MAX_CASES = 25                              # total CFD budget, initial cases included
TOL = 0.02                                  # stop when the largest error estimate is
                                            # below 2 % of the range of each coefficient

# Correlation function smoothness. 0.5 is the exponential function used in the paper.
# 2.5 gives a smooth surface, which is what you want when you differentiate it.
MATERN_NU = 2.5

OUT_DIR = "kriging_output_mock" if MOCK else "kriging_output"
SAMPLES_CSV = os.path.join(OUT_DIR, "samples.csv")
TABLE_CSV = os.path.join(OUT_DIR, "aero_table.csv")
DERIV_CSV = os.path.join(OUT_DIR, "static_derivatives.csv")
PLOT_PNG = os.path.join(OUT_DIR, "summary.png")

OUTPUTS = ["cl", "cd", "cm"]


# ======================================================================================
# Stand-in for the solver (used only with --mock)
# ======================================================================================

def mock_run_case(aoa, re):
    """Smooth made-up coefficients with a stall-like saturation. NOT physics."""
    cl = 1.1 * np.tanh(0.11 * aoa / 1.1) - 0.00002 * (aoa - 5) ** 2 * (aoa > 14) * 10
    cd = 0.02 + 0.0006 * aoa ** 2 / (1 + np.exp(-(aoa - 12) / 3)) + 0.3 / np.sqrt(re)
    cm = -0.002 * aoa + 0.0004 * (aoa - 10) * (aoa > 10)
    return {"aoa": aoa, "re": re, "velocity": re_to_velocity(re),
            "cl": cl, "cd": cd, "cm": cm, "cl_scatter": 0.0, "time_s": 0.0}


# ======================================================================================
# Grid in physical and normalised units
# ======================================================================================

alpha_nodes = np.linspace(*ALPHA_RANGE, N_ALPHA)
re_nodes = np.linspace(*RE_RANGE, N_RE)


def normalise(alpha, re):
    """Map (alpha, Re) to the unit square so one length scale per axis is comparable."""
    u = (alpha - ALPHA_RANGE[0]) / (ALPHA_RANGE[1] - ALPHA_RANGE[0])
    v = (re - RE_RANGE[0]) / (RE_RANGE[1] - RE_RANGE[0])
    return np.column_stack([u, v])


# Every possible case is a node (i, j) of the table, so the final table
# contains the CFD points exactly.
all_nodes = [(i, j) for i in range(N_ALPHA) for j in range(N_RE)]
X_all = normalise(
    np.array([alpha_nodes[i] for i, j in all_nodes]),
    np.array([re_nodes[j] for i, j in all_nodes]),
)


def initial_nodes():
    """4 corners + 2 interior points (the paper uses 2^d vertices + 2 interior points)."""
    last_i, last_j = N_ALPHA - 1, N_RE - 1
    return [
        (0, 0), (last_i, 0), (0, last_j), (last_i, last_j),
        (round(last_i / 3), round(2 * last_j / 3)),
        (round(2 * last_i / 3), round(last_j / 3)),
    ]


# ======================================================================================
# Kriging: linear trend + Gaussian process on the residuals
# ======================================================================================

class Kriging:
    def __init__(self, X, y):
        self.trend = LinearRegression().fit(X, y)
        residual = y - self.trend.predict(X)
        kernel = C(1.0, (1e-3, 1e3)) * Matern(
            length_scale=[0.5, 0.5], length_scale_bounds=(0.05, 20.0), nu=MATERN_NU
        )
        self.gp = GaussianProcessRegressor(
            kernel=kernel, alpha=1e-8, normalize_y=True,
            n_restarts_optimizer=5, random_state=0,
        ).fit(X, residual)

    def predict(self, X):
        """Returns the prediction and the kriging standard error."""
        mean, std = self.gp.predict(X, return_std=True)
        return self.trend.predict(X) + mean, std


def fit_models(db):
    X = normalise(db["aoa"].values, db["re"].values)
    return {k: Kriging(X, db[k].values) for k in OUTPUTS}


# ======================================================================================
# Sample database
# ======================================================================================

def load_db():
    if os.path.exists(SAMPLES_CSV):
        return pd.read_csv(SAMPLES_CSV)
    return pd.DataFrame(columns=["i", "j", "aoa", "re", "velocity",
                                 "cl", "cd", "cm", "cl_scatter", "time_s"])


def run_node(i, j):
    """Run the CFD case for table node (i, j). Returns a result dict or None if it failed."""
    aoa, re = float(alpha_nodes[i]), float(re_nodes[j])
    print(f"  -> running AoA = {aoa:+.1f} deg, Re = {re:.0f} ...", flush=True)
    try:
        out = (mock_run_case if MOCK else run_case)(aoa, re)
        if not all(np.isfinite(out[k]) for k in OUTPUTS):
            raise ValueError("non-finite coefficient")
    except Exception as exc:
        print(f"     FAILED: {exc}")
        return None
    out.update(i=i, j=j)
    print(f"     Cl = {out['cl']:.4f}  Cd = {out['cd']:.5f}  Cm = {out['cm']:+.4f}"
          f"  (Cl scatter {out['cl_scatter']:.4f}, {out['time_s']:.0f} s)")
    return out


def store(db, result):
    db = pd.concat([db, pd.DataFrame([result])[db.columns]], ignore_index=True)
    db.to_csv(SAMPLES_CSV, index=False)
    return db


# ======================================================================================
# Adaptive sampling
# ======================================================================================

def error_score(models, db):
    """
    Kriging standard error at every table node, as a fraction of the range of each
    coefficient. The worst of the three coefficients is kept.
    """
    score = np.zeros(len(all_nodes))
    for k in OUTPUTS:
        _, std = models[k].predict(X_all)
        span = db[k].max() - db[k].min()
        score = np.maximum(score, std / max(span, 1e-12))
    return score


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    db = load_db()
    failed = set()

    print(f"AoA {ALPHA_RANGE} deg | Mach {MACH_RANGE} -> Re {RE_RANGE[0]:.0f} to {RE_RANGE[1]:.0f}"
          f" | speed {re_to_velocity(RE_RANGE[0]):.1f} to {re_to_velocity(RE_RANGE[1]):.1f} m/s")
    print(f"Table: {N_ALPHA} x {N_RE} = {len(all_nodes)} nodes, budget {MAX_CASES} CFD cases")
    if MOCK:
        print("*** MOCK MODE: analytic stand-in, no CFD is being run ***")
    print(f"Samples already in {SAMPLES_CSV}: {len(db)}")

    # ---- 1. initial sample -----------------------------------------------------------
    done = set(zip(db["i"].astype(int), db["j"].astype(int)))
    print("\nInitial sample")
    for node in initial_nodes():
        if node in done:
            continue
        result = run_node(*node)
        if result is None:
            failed.add(node)
        else:
            db = store(db, result)
            done.add(node)

    if len(db) < 4:
        sys.exit("Fewer than 4 successful cases, cannot fit a model. Check run_case().")

    # ---- 2-4. adaptive refinement ------------------------------------------------------
    print("\nRefinement")
    while True:
        models = fit_models(db)
        score = error_score(models, db)
        blocked = done | failed
        for n, node in enumerate(all_nodes):
            if node in blocked:
                score[n] = -1.0

        worst = score.max()
        print(f"[{len(db)} cases] largest error estimate = {100 * worst:.2f} % of range")
        if worst < TOL:
            print("Error estimate below tolerance, stopping.")
            break
        if len(db) >= MAX_CASES:
            print("Case budget used, stopping.")
            break

        node = all_nodes[int(np.argmax(score))]
        result = run_node(*node)
        if result is None:
            failed.add(node)
        else:
            db = store(db, result)
            done.add(node)

    # ---- 5. final table and derivatives ------------------------------------------------
    models = fit_models(db)
    A, R = np.meshgrid(alpha_nodes, re_nodes, indexing="ij")     # shape (N_ALPHA, N_RE)
    table = pd.DataFrame({
        "aoa": A.ravel(), "re": R.ravel(),
        "mach_equiv": R.ravel() * MU_OVER_RHO_A(),
    })
    for k in OUTPUTS:
        mean, std = models[k].predict(normalise(A.ravel(), R.ravel()))
        table[k] = mean
        table[k + "_std"] = std
        grid = mean.reshape(N_ALPHA, N_RE)
        d_deg = np.gradient(grid, alpha_nodes, axis=0)           # per degree
        table[f"d{k}_dalpha_per_rad"] = (d_deg * 180.0 / np.pi).ravel()
    table.to_csv(TABLE_CSV, index=False)

    # Lift-curve and moment-curve slope in the linear range (|alpha| <= 4 deg)
    rows = []
    linear = np.abs(alpha_nodes) <= 4.0
    for j, re in enumerate(re_nodes):
        sub = table[(np.isclose(table["re"], re)) & (np.abs(table["aoa"]) <= 4.0)]
        cla = np.polyfit(np.deg2rad(sub["aoa"]), sub["cl"], 1)[0]
        cma = np.polyfit(np.deg2rad(sub["aoa"]), sub["cm"], 1)[0]
        rows.append({"re": re, "mach_equiv": re * MU_OVER_RHO_A(),
                     "CL_alpha_per_rad": cla, "Cm_alpha_per_rad": cma})
    deriv = pd.DataFrame(rows)
    deriv.to_csv(DERIV_CSV, index=False)

    print("\nStatic derivatives from the surrogate (linear range, |AoA| <= 4 deg)")
    print(deriv.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print(f"Thin airfoil theory for comparison: CL_alpha = 2*pi = {2 * np.pi:.4f} per rad")
    print(f"\nCFD cases run: {len(db)} (table has {len(all_nodes)} nodes). Files in {OUT_DIR}/")

    make_plot(db, table)


def MU_OVER_RHO_A():
    """Mach per unit Re: M = Re * mu / (rho * c * a)."""
    return 1.0 / mach_to_re(1.0)


def make_plot(db, table):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping plot.")
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    mid = N_RE // 2
    for j in (0, mid, N_RE - 1):
        sub = table[np.isclose(table["re"], re_nodes[j])]
        ax1.plot(sub["aoa"], sub["cl"], label=f"Re = {re_nodes[j]:.0f}")
    ax1.scatter(db["aoa"], db["cl"], c="k", s=14, zorder=3, label="CFD cases")
    ax1.set_xlabel("AoA [deg]")
    ax1.set_ylabel("Cl")
    ax1.legend()
    ax1.grid(alpha=0.3)

    ax2.scatter(db["aoa"], db["re"], c=np.arange(len(db)), cmap="viridis")
    ax2.set_xlabel("AoA [deg]")
    ax2.set_ylabel("Re")
    ax2.set_title("CFD cases (colour = order run)")
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(PLOT_PNG, dpi=130)
    print(f"Plot saved to {PLOT_PNG}")


if __name__ == "__main__":
    main()
