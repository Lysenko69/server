import os, re, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from scipy.interpolate import griddata, PchipInterpolator

BASE_DIR = sys.argv[1] if len(sys.argv) > 1 else "/home/dlysenko/simulations/TMT_lab_sweep"
AVG_STEPS = 480      # mean over the last 480 steps (2 revolutions at 1.5 deg/step)


def mean_last(folder, name):
    values = np.loadtxt(f"{folder}/reports/{name}.out", skiprows=3)[:, 1]
    if len(values) <= AVG_STEPS:
        print(f"WARNING {folder}: only {len(values)} steps, transient not discarded")
    return values[-AVG_STEPS:].mean()


# ---- read every case folder
rows = []
for name in os.listdir(BASE_DIR):
    folder = f"{BASE_DIR}/{name}"
    if os.path.exists(f"{folder}/reports/mdot.out"):
        rows.append({"RPM": int(float(re.search(r"rpm([\d.]+)", name)[1])),
                     "mfr_outlet [kg/s]": mean_last(folder, "mdot"),
                     "isent_eff [-]": mean_last(folder, "isent_eff"),
                     "rel_pres_tt [-]": mean_last(folder, "pressure_ratio")})

df = pd.DataFrame(rows)
df["x"] = df["mfr_outlet [kg/s]"].abs()
df = df.sort_values(["RPM", "x"]).reset_index(drop=True)
df.insert(0, "Caso", df.index + 1)

# ---- csv
df.drop(columns="x").round(4).to_csv(f"{BASE_DIR}/results_summary.csv", index=False)
print(df.drop(columns="x").round(4).to_string(index=False))

# ---- plot
x, y, z = df["x"].values, df["rel_pres_tt [-]"].values, df["isent_eff [-]"].values
vmin, vmax = np.clip([z.min(), z.max()], 0, 1)      # colour scale from the data (physical range 0-1)
if vmax <= vmin:
    vmin, vmax = 0, 1
norm = plt.Normalize(vmin, vmax)

fig, ax = plt.subplots(figsize=(9, 5))
ax.set_facecolor("#eaeaea")

if len(df) >= 4:   # efficiency map, interpolated between the cases
    xn, yn = (x - x.min()) / np.ptp(x), (y - y.min()) / np.ptp(y)
    gx, gy = np.meshgrid(np.linspace(0, 1, 400), np.linspace(0, 1, 400))
    gz = np.ma.masked_invalid(np.clip(griddata((xn, yn), z, (gx, gy), "cubic"), vmin, vmax))
    ax.contourf(x.min() + gx * np.ptp(x), y.min() + gy * np.ptp(y), gz,
                levels=np.linspace(vmin, vmax, 120), cmap="jet")
fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap="jet"), ax=ax).set_label("Isent. eff. [-]", fontweight="bold")

for rpm, g in df.groupby("RPM"):   # one smooth line per speed
    if len(g) < 2:
        continue
    gx_, gy_ = g["x"].values, g["rel_pres_tt [-]"].values
    if len(g) >= 3 and np.all(np.diff(gx_) > 0):
        f = PchipInterpolator(gx_, gy_)
    else:
        f = lambda t, a=gx_, b=gy_: np.interp(t, a, b)
    xs = np.linspace(gx_.min(), gx_.max(), 200)
    ax.plot(xs, f(xs), "k-", lw=1.4, zorder=3)
    xm = (gx_[0] + gx_[1]) / 2                       # label between the first two points
    ax.text(xm, f(xm), f"{rpm:g} rpm", ha="center", va="center", style="italic", fontsize=10,
            zorder=5, bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))

ax.scatter(x, y, c=z, cmap="jet", norm=norm, edgecolor="k", s=45, zorder=4)   # points coloured by efficiency
for xi, yi, c in zip(x, y, df["Caso"]):
    ax.annotate(str(c), (xi, yi), xytext=(6, 6), textcoords="offset points", style="italic",
                fontsize=11, zorder=6, path_effects=[pe.withStroke(linewidth=2.5, foreground="white")])

ax.set_xlabel("Gasto [kg/s]", fontweight="bold")
ax.set_ylabel(r"$r_\mathrm{c}$ [-]", fontweight="bold")
ax.set_xlim(x.min() - 0.08 * np.ptp(x), x.max() + 0.08 * np.ptp(x))
ax.set_ylim(y.min() - 0.12 * np.ptp(y), y.max() + 0.12 * np.ptp(y))
ax.grid(color="white", lw=0.8, alpha=0.7)
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout()
fig.savefig(f"{BASE_DIR}/compressor_map.png", dpi=300)