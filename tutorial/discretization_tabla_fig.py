#!/usr/bin/env python3
"""Table and figure of the discretization sweeps (run after smc_discretization.py).
Writes Table_10_discretization.csv, ../tables/Table_10_discretization.tex and ../figures/Figure_10_discretization.pdf/.png."""
import json, math, csv, os, sys, statistics as st
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
from matplotlib.lines import Line2D
here = os.path.dirname(os.path.abspath(__file__))
for _p in ("scripts", os.path.join("code", "rs5")): sys.path.insert(0, os.path.join(here, "..", _p))
from estilo_figuras import aplicar
aplicar(10.5)
D = json.load(open(os.path.join(here, "discretization_raw.json"))); R = D["results"]; TS = D["Ts"]; SC = D["scales"]
names = {"SMC-E": "First-order, explicit", "SMC-I": "First-order, implicit", "STA-E": "Super-twisting, explicit", "STA-I": "Super-twisting, implicit",
         "FXT-E": "Fixed-time STA, explicit", "FXT-I": "Fixed-time STA, implicit"}
def slope(x, y):
    lx = [math.log(a) for a in x]; ly = [math.log(b) for b in y]; mx = st.mean(lx); my = st.mean(ly)
    return sum((a-mx)*(b-my) for a, b in zip(lx, ly))/sum((a-mx)**2 for a in lx)
A = lambda c, Ts, k: [r[k] for r in R if r["ctrl"] == c and r["Ts"] == Ts and r["scale"] == 0][0]
B = lambda c, sc, k: st.mean(r[k] for r in R if r["ctrl"] == c and r["scale"] == sc)
rows = []
for c in list(names)+["SMC-E0"]:
    fitTs = [t for t in TS if t <= 0.005]
    row = dict(law=names.get(c, "First-order, explicit, no torque limit"), code=c,
               order_smax=round(slope(fitTs, [A(c, t, "smax") for t in fitTs]), 2), order_rmse=round(slope(fitTs, [A(c, t, "rmse") for t in fitTs]), 2),
               smax_1ms=A(c, 0.001, "smax"), smax_over_Ts=A(c, 0.001, "smax")/0.001, smax_over_Ts2=A(c, 0.001, "smax")/1e-6,
               rmse_1ms=A(c, 0.001, "rmse"), rmse_5ms=A(c, 0.005, "rmse"), urms_1ms=A(c, 0.001, "urms"), urms_min=min(A(c, t, "urms") for t in TS), urms_max=max(A(c, t, "urms") for t in TS),
               hf_1ms=A(c, 0.001, "hf"), hf_5ms=A(c, 0.005, "hf"), tv_1ms=A(c, 0.001, "tv"))
    if c != "SMC-E0":
        row.update(hf_noise=B(c, 1.0, "hf"), rmse_noise=B(c, 1.0, "rmse"), noise_exp_hf=round(slope(SC, [B(c, s, "hf") for s in SC]), 2),
                   noise_exp_hf_low=round(slope(SC[:2], [B(c, s, "hf") for s in SC[:2]]), 2), noise_exp_rmse=round(slope(SC, [B(c, s, "rmse") for s in SC]), 2))
    rows.append(row)
with open(os.path.join(here, "Table_10_discretization.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def sci(x):
    e = int(math.floor(math.log10(abs(x)))); return f"${x/10**e:.1f}\\times10^{{{e}}}$"
out = ["\\begin{table}[H]",
 "\\caption{Sampled accuracy, discretization, and noise gain in the tutorial (same plant and gains as Table~\\ref{tab:tut}; 42 noise-free runs with $T_s$ from 0.25 to 10 ms and 240 noisy runs at $T_s=1$ ms). Order = fitted exponent $p$ in $\\max|s|\\propto T_s^{\\,p}$ for $T_s\\le5$ ms; $\\max|s|$ in rad/s over $t\\in[2,5]$ s; RMSE in rad; HF = high-frequency RMS of the torque (N$\\cdot$m); noise exponent = fitted exponent of HF against the noise amplitude (0.1 to 10 times the nominal level). The torque RMS is 43--44 N$\\cdot$m for the explicit first-order law and 16.1--16.5 N$\\cdot$m for the other five laws over the whole range of $T_s$.\\label{tab:disc}}",
 "\\scriptsize", "\\setlength{\\tabcolsep}{3pt}",
 "\\begin{tabularx}{\\textwidth}{>{\\raggedright\\arraybackslash}p{3.3cm}>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X>{\\centering\\arraybackslash}X}", "\\toprule",
 "\\textbf{Law and discretization} & \\textbf{Order} & \\textbf{$\\max|s|$, 1 ms} & \\textbf{RMSE, 1 ms} & \\textbf{RMSE, 5 ms} & \\textbf{HF, 1 ms} & \\textbf{HF, 5 ms} & \\textbf{HF, 1 ms, noise} & \\textbf{Noise exponent}\\\\", "\\midrule"]
for r in rows[:6]:
    ne = f"{r['noise_exp_hf']:.2f}" if r["code"] != "SMC-I" else f"{r['noise_exp_hf_low']:.1f}$^{{b}}$"
    od = f"{r['order_smax']:.2f}" + ("$^{a}$" if r["code"].startswith("FXT") else "")
    out.append(f"{r['law']} & {od} & {sci(r['smax_1ms'])} & {sci(r['rmse_1ms'])} & {sci(r['rmse_5ms'])} & {r['hf_1ms']:.2f} & {r['hf_5ms']:.2f} & {r['hf_noise']:.1f} & {ne}\\\\")
out += ["\\bottomrule", "\\end{tabularx}",
 "\\footnotesize $^{a}$ The sliding variable of this law contains $\\lfloor e\\rceil^{1/2}$, whose regularized derivative limits the sliding accuracy; the tracking RMSE scales with exponents of %.1f (explicit) and %.1f (implicit). $^{b}$ Exponent for noise amplitudes of 0.1 to 0.3 times the nominal level; above them, the torque ripple saturates at the level of the switching gain." % (rows[4]["order_rmse"], rows[5]["order_rmse"]),
 "\\end{table}"]
open(os.path.join(os.makedirs(os.path.join(here, "..", "tables"), exist_ok=True) or os.path.join(here, "..", "tables"), "Table_10_discretization.tex"), "w").write("\n".join(out)+"\n")
# ---- figure
col = {"SMC": "#1f4e79", "STA": "#548235", "FXT": "#9e2a2b"}; ms_ = [t*1e3 for t in TS]
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.9))
for c in ("SMC-E", "SMC-I", "STA-E", "STA-I"):
    ax[0].plot(ms_, [A(c, t, "smax") for t in TS], ls="-" if c.endswith("E") else "--", marker="o", ms=3, color=col[c[:3]], lw=1.4 if c != "STA-I" else 2.6, alpha=1 if c != "STA-I" else 0.45, zorder=2 if c != "STA-I" else 1)
ax[0].plot(ms_, [A("SMC-E0", t, "smax") for t in TS], ls=":", marker="s", ms=2.5, color=col["SMC"])
x0 = [0.25, 2.5]; ax[0].plot(x0, [2.6e-4*(x/0.25) for x in x0], color="0.45", lw=0.7); ax[0].plot([1.2, 10], [1.0e-6*(x/1.2)**2 for x in (1.2, 10)], color="0.45", lw=0.7)
ax[0].text(0.55, 2.4e-4, "Slope 1", fontsize=7.5, color="0.3", rotation=25); ax[0].text(3.3, 3.2e-6, "Slope 2", fontsize=7.5, color="0.3", rotation=43)
ax[0].set_ylabel("Sliding accuracy max $|s|$ (rad/s)", fontsize=9.1)
for c in names:
    ax[1].plot(ms_, [A(c, t, "hf") for t in TS], ls="-" if c.endswith("E") else "--", marker="o", ms=3, color=col[c[:3]], lw=1.4 if c != "STA-I" else 2.6, alpha=1 if c != "STA-I" else 0.45, zorder=2 if c != "STA-I" else 1)
ax[1].set_ylabel("HF RMS of the torque, no noise (N·m)", fontsize=9.1)
for c in names:
    ax[2].plot(SC, [B(c, s, "hf") for s in SC], ls="-" if c.endswith("E") else "--", marker="o", ms=3, color=col[c[:3]])
ax[2].plot([0.1, 10], [0.25*(x/0.1)**0.5 for x in (0.1, 10)], color="0.45", lw=0.7); ax[2].text(1.6, 0.62, "Slope 1/2", fontsize=7.5, color="0.3", rotation=22)
ax[2].set_ylabel("HF RMS of the torque, $T_s$ = 1 ms (N·m)", fontsize=9.1); ax[2].set_xlabel("Noise amplitude (× nominal)")
for k in (0, 1):
    ax[k].set_xticks([0.25, 0.5, 1, 2, 5, 10]); ax[k].set_xlabel("Sampling period $T_s$ (ms)")
for a, t in zip(ax, "abc"): a.set_title("("+t+")", fontsize=9.5, loc="left", pad=3)
for a in ax: a.set_xscale("log"); a.set_yscale("log"); a.xaxis.set_minor_formatter(NullFormatter())
for k in (0, 1): ax[k].set_xticks([0.25, 0.5, 1, 2, 5, 10]); ax[k].set_xticklabels(["0.25", "0.5", "1", "2", "5", "10"])
ax[2].set_xticks([0.1, 0.3, 1, 3, 10]); ax[2].set_xticklabels(["0.1", "0.3", "1", "3", "10"])
ax[0].set_yticks([1e-6, 1e-4, 1e-2, 1e0]); ax[1].set_yticks([1e-1, 1e0, 1e1]); ax[2].set_yticks([1e0, 1e1])   # explicit decades: same ticks in every matplotlib version
h = [Line2D([], [], color=c, lw=1.4, marker="o", ms=3) for c in col.values()]+[Line2D([], [], color="k", ls="-"), Line2D([], [], color="k", ls="--"), Line2D([], [], color=col["SMC"], ls=":", marker="s", ms=2.5)]
fig.legend(h, ["First-order", "Super-twisting", "Fixed-time STA", "Explicit", "Implicit", "Explicit, no torque limit"], ncol=6, fontsize=7.8, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.06))
extra = [a.xaxis.label for a in ax]+fig.legends   # listed explicitly: some matplotlib versions leave wide axis labels out of the tight bounding box
fig.tight_layout(); fig.savefig(os.path.join(here, "..", "figures", "Figure_10_discretization.pdf"), bbox_inches="tight", bbox_extra_artists=extra); fig.savefig(os.path.join(here, "..", "figures", "Figure_10_discretization.png"), dpi=600, bbox_inches="tight", bbox_extra_artists=extra)
for r in rows: print({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
