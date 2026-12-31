#!/usr/bin/env python3
"""Adds Tables S5-S9 (round-1 revision) to the supplementary workbook and writes them as CSV files.

Usage: python build_tables_S5_S9.py Tables_S1-S4.xlsx Table_S4.csv r1_corpus.json r1_abstracts.json blind_coding_author_60.csv discretization_raw.json fulltext_calibration.csv OUTDIR blind_coding_author_r1_60.csv"""
import sys, json, csv, os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font
xl, s4, cj, aj, bcf, dj, fc, out, fbf = sys.argv[1:10]
C = json.load(open(cj)); A = json.load(open(aj)); D = json.load(open(dj))["results"]; S = pd.read_csv(s4).set_index("id"); bc = pd.read_csv(bcf)
T = {}
# ---- S5
r = [["Platform class", "n, time guarantee", "Experimental or HIL, time guarantee", "Rate (%)", "n, no guarantee", "Experimental or HIL, no guarantee", "Rate (%)", "Difference (pp)", "OR adjusted for year", "95% CI low", "95% CI high", "Crude OR (conditional MLE)", "Exact 95% CI low", "Exact 95% CI high"]]
for p in C["platform_table"]:
    r.append([p["platform"], p["n_guarantee"], p["exp_guarantee"], p["rate_guarantee"], p["n_rest"], p["exp_rest"], p["rate_rest"], p["diff_pp"], p["OR_year_adj"], p["lo"], p["hi"], p["OR_exact"], p["exact_lo"], p["exact_hi"]])
r += [[], ["Summary", "Value", "95% CI low", "95% CI high", "Note"],
      ["Common OR (platform + year)", *C["common_OR_platform_year"], "logistic regression"],
      ["Mantel–Haenszel OR (stratified by platform)", C["mantel_haenszel_OR"], "", "", ""],
      ["Random-effects OR (DerSimonian–Laird)", C["random_effects"]["OR"], C["random_effects"]["lo"], C["random_effects"]["hi"], f"tau^2 = {C['random_effects']['tau2']}; 95% prediction interval {C['random_effects']['pred_lo']:.2f}–{C['random_effects']['pred_hi']:.2f}"],
      ["Interaction platform × guarantee (likelihood ratio)", C["interaction_LR"]["chi2"], "", "", f"7 d.f.; p = {C['interaction_LR']['p']}"],
      ["Homogeneity (Woolf Q)", C["woolf_Q"]["Q"], "", "", f"7 d.f.; p = {C['woolf_Q']['p']}; I^2 = {C['woolf_Q']['I2']}%"], [],
      ["Leave-one-platform-out (class omitted)", "Common OR", "95% CI low", "95% CI high"]]
r += [[k, *v] for k, v in C["leave_one_platform_out"].items()]
k = C["calibration"]; G = k["by_group"]; tp = C["tipping"]; xs = A["strict_experimental_indicator"]
r += [[], ["Calibration of the experimental indicator (two full-text samples; Table S9)", "Value", "Low", "High", "Note"],
      ["Observed prevalence", k["p_obs"], "", "", "2251 of 5931 works"],
      ["Positive predictive value, time guarantee", G["guarantee"]["PPV"], *G["guarantee"]["PPV_CI"], f"{G['guarantee']['TP']} of {G['guarantee']['n_pos']} coded positives; Wilson interval"],
      ["Positive predictive value, no time guarantee", G["rest"]["PPV"], *G["rest"]["PPV_CI"], f"{G['rest']['TP']} of {G['rest']['n_pos']} coded positives; Fisher exact p = {k['fisher_p_PPV']} for the difference"],
      ["False-omission rate, time guarantee", G["guarantee"]["FOR"], *G["guarantee"]["FOR_CI"], f"{G['guarantee']['FN']} of {G['guarantee']['n_neg']} coded negatives; Wilson interval"],
      ["False-omission rate, no time guarantee", G["rest"]["FOR"], *G["rest"]["FOR_CI"], f"{G['rest']['FN']} of {G['rest']['n_neg']} coded negatives; Wilson interval"],
      ["Corrected rate, time guarantee", k["corrected_rate_guarantee"], "", "", f"observed {tp['rate_guarantee']}"], ["Corrected rate, no time guarantee", k["corrected_rate_rest"], "", "", f"observed {tp['rate_rest']}"],
      ["Corrected prevalence (point, weighted by group size)", k["corrected_prevalence_point"], "", "", "Equation (1) by group"],
      ["Corrected prevalence (Monte Carlo median)", *k["corrected_prevalence_mc"], "Jeffreys priors for the four predictive values and the observed rates; 95% interval"],
      ["Observed / corrected prevalence (point)", k["ratio_obs_over_corrected"], "", "", ""], ["Observed / corrected prevalence (Monte Carlo median)", *k["ratio_mc"], ""],
      ["Corrected odds ratio (point)", k["corrected_OR_point"], "", "", f"crude {C['crude_OR']}"], ["Corrected odds ratio (Monte Carlo median)", *k["corrected_OR_mc"], f"share of draws below 1: {k['prob_corrected_OR_below_1']}"],
      ["Tipping point: false-omission rate in the guarantee group that cancels the gap, equal predictive values", tp["FN_excess_needed_equal_PPV"], "", "", "with no false omissions in the other group"],
      ["Tipping point: same, observed predictive values", tp["FN_excess_needed_group_PPV"], "", "", ""], [],
      ["Stricter experimental indicator (wording such as 'simulation experiments', virtual prototypes, and software-in-the-loop not counted; defined after the audit)", "Value", "Low", "High", "Note"],
      ["Coded positives kept", xs["positives"], "", "", f"{xs['dropped']} removed: {xs['dropped_share_guarantee']}% of the positives with a time guarantee and {xs['dropped_share_rest']}% of the rest"],
      ["Rate, all works (%)", xs["rate_all"]], ["Rate, time guarantee (%)", xs["rate_guarantee"]], ["Rate, no time guarantee (%)", xs["rate_rest"]], ["OR adjusted for platform and year", *xs["OR"], "coded indicator: " + " / ".join(f"{v:.2f}" for v in C["common_OR_platform_year"])], [],
      ["Misclassification of the time-guarantee label (matrix method, platform-pooled table)", "Sensitivity", "Specificity", "Corrected OR"]]
r += [["", g["Se"], g["Sp"], g["OR"]] for g in C["misclassification_grid"]] + [["Crude OR", "", "", C["crude_OR"]]]
T["S5"] = ("Table S5. Guarantee–validation association: class-specific odds ratios, homogeneity, calibration of the experimental indicator, and sensitivity analyses (Sections 2.4, 2.5, and 5.3). Computed from Table S4 by code/r1/r1_corpus.py.", r)
# ---- S6
r = [["id", "author: pertinent", "author: time guarantee", "author: integral SMC", "author: experimental validation", "rules before recoding: pertinent", "rules before recoding: time guarantee", "rules before recoding: integral SMC",
      "rules before recoding: experimental validation", "final corpus: included", "final label: time guarantee", "final label: integral SMC", "explicit-claim indicator", "final: experimental or HIL"]]
for _, b in bc.iterrows():
    i = b["id"]; inc = i in S.index and S.loc[i, "set"] != "historical canon (pre-2016)"
    lab = str(S.loc[i, "variant_labels"]).split("; ") if inc else []
    yn = lambda v: "yes" if v else "no"
    r.append([i, b.author_pertinent, b.author_time_guarantee, b.author_ISM, b.author_experimental, b.rule_v22_pertinent, b.rule_v22_time_guarantee, b.rule_v22_ISM, b.rule_v22_experimental, yn(inc)] +
             ([yn("Finite/fixed/predefined time" in lab), yn("Integral (ISM)" in lab), yn(S.loc[i, "convergence_stated"] in ("finite time", "fixed time", "predefined/prescribed")), yn(any(x in str(S.loc[i, "validation"]) for x in ("experiment", "HIL")))] if inc else ["", "", "", ""]))
e = C["agreement_after_recoding"]["explicit_claim_vs_author"]
fa, fb_ = C["agreement_fresh_sample"]["time_guarantee_label"], C["agreement_fresh_sample"]["integral_label"]
r += [[], ["Part B: fresh sample coded after the recoding", "", "", "", "", ""], ["id", "author: time guarantee", "author: integral SMC", "final label: time guarantee", "final label: integral SMC", "explicit-claim indicator"]]
for _, b in pd.read_csv(fbf).iterrows():
    i = b["id"]; lab = str(S.loc[i, "variant_labels"]).split("; ")
    r.append([i, b.author_time_guarantee, b.author_ISM, yn("Finite/fixed/predefined time" in lab), yn("Integral (ISM)" in lab), yn(S.loc[i, "convergence_stated"] in ("finite time", "fixed time", "predefined/prescribed"))])
T["S6"] = (f"Table S6. Blind human codings by the author (title and abstract only). Part A: first sample of 60 records, with the rule-based labels before the recoding, the final labels, and the explicit-claim indicator. On the 42 records judged pertinent by both: time guarantee, kappa 0.62 before and 1.00 after the recoding (in-sample); explicit-claim indicator, kappa {e['kappa']} (bootstrap 95% CI {e['kappa_CI'][0]:.2f}–{e['kappa_CI'][1]:.2f}). Part B: fresh sample of 60 records coded after the recoding, drawn at random (seed 20261211; 30 with the time-guarantee label and 30 without) from the mapped works with an abstract that were not used in the earlier coding checks: time guarantee, {fa['agree']} of {fa['n']} records, kappa {fa['kappa']:.2f} (bootstrap 95% CI {fa['kappa_CI'][0]:.2f}–{fa['kappa_CI'][1]:.2f}); integral SMC, {fb_['agree']} of {fb_['n']}, kappa {fb_['kappa']:.2f} ({fb_['kappa_CI'][0]:.2f}–{fb_['kappa_CI'][1]:.2f}). Section 2.4.", r)
# ---- S7
r = [["Indicator (title and abstract)", "Works", "All works (%)", "95% CI low", "95% CI high", "Experimental works (%)", "95% CI low", "95% CI high", "Time-guarantee works (%)", "Experimental works with a time guarantee (%)"]]
for kq in ("discretization (original indicator)", "sampling period or rate stated", "embedded or real-time hardware named", "implicit, semi-implicit, or consistent discretization", "noise or measurement error"):
    q = A[kq]; r.append([kq, q["count"], *q["all"], *q["experimental"], q["time_guarantee"][0], q["time_guarantee_experimental"][0]])
q = A["any of the first three"]; r.append(["any of the first three", "", *q["all"], *q["experimental"], "", q["time_guarantee_experimental"][0]])
ch = A["chattering"]; per = ("2016-2018", "2019-2021", "2022-2024", "2025-2026"); dash = lambda p: p.replace("-", "–")   # en dash in the printed ranges
r += [[], ["Chattering (title, abstract, and keywords)", "Works", "Share (%)", *map(dash, per), "Experimental or HIL (%)"], ["Word 'chattering' present", ch["count"], ch["word_in_title_abstract_keywords"][0], *[ch["word_by_period"][p][0] for p in per], ""]]
r += [[kq, v["count"], v["share"][0], *[v["by_period"][p][0] for p in per], v["experimental"][0]] for kq, v in ch["technique"].items()]
r += [["Neither the word nor a technique", 3176, ch["neither_word_nor_technique"][0], *[ch["neither_by_period"][p][0] for p in per], 38.6],
      ["Claims of chattering-free or eliminated chattering (% of all works)", "", ch["chatter_free_claim"][0]], ["Actuator or unmodeled dynamics mentioned (% of works mentioning chattering)", "", ch["parasitic_or_actuator_dynamics"][0]]]
ev = A["event_triggered"]
r += [[], ["Event-triggered execution (title, abstract, and keywords)", "Value", "95% CI low", "95% CI high"], ["works", ev["count"]], ["share of all works (%)", *ev["share"]]]
r += [[f"share in {dash(p)} (%)", *ev["by_period"][p]] for p in per]
r += [["experimental or HIL (%)", *ev["experimental"]], ["also claim a time guarantee (%)", *ev["with_time_guarantee"]], ["multi-agent or formation (%)", *ev["multi_agent"]], ["mention Zeno behavior or inter-event time (%)", *ev["zeno_mentioned"]], ["also mention discretization (%)", *ev["also_discretization"]]]
r += [[f"platform: {p}", n] for p, n in ev["platforms"].items()]
r += [[], ["Application or technology (title, abstract, and keywords)", "Works", "Share (%)", "Experimental or HIL (%)", "95% CI low", "95% CI high", "Time guarantee (%)"]]
r += [[kq, v["n"], v["share"], *v["experimental"], v["time_guarantee"]] for kq, v in sorted(A["domains"].items(), key=lambda x: -x[1]["n"])]
T["S7"] = ("Table S7. Keyword indicators of digital implementation, chattering, event-triggered execution, and applications in the mapping corpus (n = 5931; 2251 with experimental or HIL validation). Lower bounds on what the full texts contain (Sections 5.4, 6.1, and 6.2). Computed by code/r1/r1_abstracts.py; the abstracts cannot be redistributed.", r)
# ---- S8
names = {"SMC-E": "First-order, explicit", "SMC-E0": "First-order, explicit, no torque limit", "SMC-I": "First-order, implicit", "STA-E": "Super-twisting, explicit", "STA-I": "Super-twisting, implicit", "FXT-E": "Fixed-time STA, explicit", "FXT-I": "Fixed-time STA, implicit"}
r = [["law and discretization", "code", "Ts (ms)", "noise amplitude (× nominal)", "seed", "max |s| (rad/s)", "RMS s (rad/s)", "tracking RMSE (rad)", "torque RMS (N·m)", "total torque variation (N·m/s)", "high-frequency RMS of the torque (N·m)"]]
r += [[names[x["ctrl"]], x["ctrl"], x["Ts"]*1e3, x["scale"], x["seed"], x["smax"], x["srms"], x["rmse"], x["urms"], x["tv"], x["hf"]] for x in D]
T["S8"] = ("Table S8. Second part of the tutorial (Section 8.5): results of the 282 runs (42 noise-free runs with six sampling periods and 240 noisy runs at Ts = 1 ms). Metrics over t in [2, 5] s. Generated by tutorial/smc_discretization.py; illustrative, reproduces published results.", r)
# ---- S9
fcal = pd.read_csv(fc).fillna("")
r = [["sample", "no.", "stratum (sample 2)", "id", "DOI", "title", "group in the final corpus", "coded from title, abstract, and keywords", "full text", "basis of the full-text classification", "control period or rate stated (confirmed experiments, sample 2)", "note", "discretization of the control law stated"]]
for _, q in fcal.iterrows():
    r.append([int(q["sample"]), int(q["n"]), q["stratum"], q["id"], q["doi"], S.loc[q["id"], "title"] if q["id"] in S.index else "", q["group"], q["coded"], q["full_text"], q["evidence"], q["control_period_or_rate_stated"], q["sampling_note"], q["discretization_of_law_stated"]])
T["S9"] = ("Table S9. Full-text calibration of the experimental-validation indicator (Section 2.4): 80 open-access articles in two samples. Sample 1 (30 articles; 15 coded positive and 15 coded negative) was read by the author. Sample 2 (50 articles) was drawn at random (seed 20261212) within four strata: A, time guarantee and coded negative (25); B, no time guarantee and coded negative (10); C, time guarantee and coded positive (10); D, no time guarantee and coded positive (5); its full texts were screened with a keyword-in-context script, classified with generative-AI assistance, and reviewed by the author. EXP = experiment on hardware; HIL = hardware in the loop; SIM = simulation only. Strata A and B: coded negative; C and D: coded positive.", r)
wb = load_workbook(xl)
c4 = wb["Table S4"]["A1"]; old4 = "The experimental indicator overestimates the true prevalence by about 15% (Section 2.4)."
new4 = "The observed prevalence of the experimental indicator exceeds the corrected one by a factor of about 1.3 (38% observed, 29% corrected; Section 2.4 and Table S9)."
for o4 in (old4, "The experimental indicator overestimates the corrected prevalence by about one third (38% observed, 29% corrected; Section 2.4 and Table S9)."):
    if o4 in str(c4.value): c4.value = c4.value.replace(o4, new4)
for name, (note, rows) in T.items():
    if "Table " + name in wb.sheetnames: del wb["Table " + name]
    ws = wb.create_sheet("Table " + name); ws.append([note]); ws["A1"].font = Font(italic=True)
    for i, row in enumerate(rows):
        ws.append([None if (isinstance(v, str) and v == "") else (v.item() if hasattr(v, "item") else v) for v in row])
        if i == 0 or (row and isinstance(row[0], str) and len(row) > 1 and all(isinstance(v, str) for v in row) and (i > 0 and not rows[i-1])):
            for c in ws[ws.max_row]: c.font = Font(bold=True)
    ws.freeze_panes = "A3"; ws.column_dimensions["A"].width = 52
    with open(os.path.join(out, f"Table_{name}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow([note]); w.writerows(rows)
wb.save(os.path.join(out, "Tables_S1-S9.xlsx")); print(wb.sheetnames, {k: len(v[1]) for k, v in T.items()})
