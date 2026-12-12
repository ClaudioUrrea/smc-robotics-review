#!/usr/bin/env python3
"""Checks that the numbers added in the round-1 revision appear in the manuscript exactly as computed.

Usage: python r1_verify.py Manuscript.tex r1_corpus.json r1_abstracts.json discretization_raw.json Table_10_discretization.csv"""
import sys, json, csv, statistics as st
tex = open(sys.argv[1], encoding="utf-8").read(); C = json.load(open(sys.argv[2])); A = json.load(open(sys.argv[3]))
D = json.load(open(sys.argv[4]))["results"]; T5 = {r["code"]: r for r in csv.DictReader(open(sys.argv[5]))}
fails = []; n = 0
def need(s, what=""):
    global n; n += 1
    if s not in tex: fails.append(f"{what}: {s!r}")
# --- class-specific table and heterogeneity
names = {"Manipulator": "Manipulator", "Aerial": "Aerial", "Underwater/marine": "Marine or underwater", "Ground mobile/legged": "Ground or legged",
         "Exoskeleton/rehabilitation/medical": "Exoskeleton or medical", "Generic robot (Euler-Lagrange/underactuated)": "Generic Euler--Lagrange", "Space": "Space", "Soft/continuum/gripper": "Soft or continuum"}
for r in C["platform_table"]:
    need(f"{names[r['platform']]} & {r['n_guarantee']} & {r['rate_guarantee']:.1f} & {r['n_rest']} & {r['rate_rest']:.1f} & " + f"{r['diff_pp']:.1f}".replace("-", "$-$") + f" & {r['OR_year_adj']:.2f} ({r['lo']:.2f}--{r['hi']:.2f})", "platform row")
il = C["interaction_LR"]; need(f"\\chi^2={il['chi2']:.1f}$ with 7 degrees of freedom, $p={il['p']:.3f}$", "interaction"); need(f"$I^2={C['woolf_Q']['I2']:.0f}\\%$", "I2")
need(f"Mantel--Haenszel odds ratio stratified by platform is {C['mantel_haenszel_OR']:.2f}", "MH")
re_ = C["random_effects"]; need(f"{re_['OR']:.2f} ({re_['lo']:.2f}--{re_['hi']:.2f}) with a 95\\% prediction interval of {re_['pred_lo']:.2f}--{re_['pred_hi']:.2f}", "random effects")
loo = [v[0] for v in C["leave_one_platform_out"].values()]; need(f"between {min(loo):.2f} and {max(loo):.2f}", "leave one out")
co = C["common_OR_platform_year"]; need(f"{co[0]:.2f} ({co[1]:.2f}--{co[2]:.2f})", "common OR")
# --- calibration (two full-text samples)
k = C["calibration"]; G = k["by_group"]; g1, g0 = G["guarantee"], G["rest"]; t = C["tipping"]; pc = lambda x: f"{100*x:.0f}"
need(f"{g1['TP']}/{g1['n_pos']} = {g1['PPV']:.2f} (95\\% CI {g1['PPV_CI'][0]:.2f}--{g1['PPV_CI'][1]:.2f})", "PPV guarantee"); need(f"{g0['TP']}/{g0['n_pos']} = {g0['PPV']:.2f} ({g0['PPV_CI'][0]:.2f}--{g0['PPV_CI'][1]:.2f})", "PPV rest")
need(f"Fisher's exact test, $p={k['fisher_p_PPV']:.2f}$", "Fisher"); need(f"is {g1['FN']}/{g1['n_neg']} (95\\% CI {pc(g1['FOR_CI'][0])}--{pc(g1['FOR_CI'][1])}\\%) and {g0['FN']}/{g0['n_neg']} ({pc(g0['FOR_CI'][0])}--{pc(g0['FOR_CI'][1])}\\%)", "FOR")
need(f"${g1['PPV']:.2f}\\times{t['rate_guarantee']:.2f}+{g1['FOR']:.2f}\\times{1-t['rate_guarantee']:.2f}={k['corrected_rate_guarantee']:.2f}$", "corrected rate guarantee"); assert g0["FN"] == 0; need(f"${g0['PPV']:.2f}\\times{t['rate_rest']:.2f}={k['corrected_rate_rest']:.2f}$", "corrected rate rest")
need(f"corpus is {k['corrected_prevalence_point']:.2f}, against an observed {k['p_obs']:.2f}", "corrected prevalence"); need(f"factor of {k['ratio_obs_over_corrected']:.2f}, or {100*(k['p_obs']-k['corrected_prevalence_point']):.0f} percentage points", "ratio")
mc = k["corrected_prevalence_mc"]; rm = k["ratio_mc"]; need(f"median corrected prevalence of {pc(mc[0])}\\% (95\\% interval {pc(mc[1])}--{pc(mc[2])}\\%) and a factor of {rm[0]:.2f} ({rm[1]:.2f}--{rm[2]:.2f})", "Monte Carlo")
need(f"({pc(k['corrected_prevalence_point'])}\\% after the calibration of Section~\\ref{{sec:coding}}; 95\\% interval {pc(mc[1])}--{pc(mc[2])}\\%)", "corrected prevalence in results")
s1, s2 = k["sample1"], k["sample2"]; need(f"13 of the 15 coded positives" if (s1["confirmed"], s1["coded_positive"]) == (13, 15) else "#", "sample 1"); need(f"none of the {s1['coded_negative_classifiable']} coded negatives", "sample 1 negatives")
need(f"{s2['confirmed']} of the {s2['coded_positive']} coded positives reported experiments or HIL tests, and one of the {s2['coded_negative']} coded negatives did", "sample 2"); assert s2["false_negatives"] == 1
need(f"Of the {s1['coded_positive']+s1['coded_negative_classifiable']+s2['coded_positive']+s2['coded_negative']} classified articles, {k['n_in_final_corpus']} belong to the final corpus", "articles")
om = k["corrected_OR_mc"]; need(f"corrected rates of {pc(k['corrected_rate_guarantee'])}\\% and {pc(k['corrected_rate_rest'])}\\% and a corrected odds ratio of {k['corrected_OR_point']:.2f}", "corrected OR")
need(f"wide ({om[1]:.2f}--{om[2]:.2f})", "corrected OR interval"); need(f"{pc(k['prob_corrected_OR_below_1'])}\\% of the Monte Carlo draws lie below 1", "P(OR<1)")
need(f"between {pc(t['FN_excess_needed_equal_PPV'])}\\% (equal predictive values) and {pc(t['FN_excess_needed_group_PPV'])}\\% (observed predictive values)", "tipping"); need(f"one in {t['n_neg_guarantee']} such works ({pc(t['FOR_guarantee'])}\\%; 95\\% CI {pc(t['FOR_CI_guarantee'][0])}--{pc(t['FOR_CI_guarantee'][1])}\\%) and none in {g0['n_neg']} of the others", "audit negatives")
assert g1["FN"] == 1 and t["FOR_guarantee"] < t["FN_excess_needed_equal_PPV"] < t["FN_excess_needed_group_PPV"] <= t["FOR_upper_guarantee"] + 0.001
fi = C["fulltext_implementation"]; assert (fi["n_confirmed"], fi["control_period_or_rate_stated"], fi["discretization_of_law_stated"]) == (11, 3, 0); need("Of the eleven articles with experiments or HIL tests"); need("one of the eleven abstracts")
need(f"the 95\\% CI of the first share is {fi['stated_CI'][0]}--{fi['stated_CI'][1]}\\%", "full-text implementation")
x = A["strict_experimental_indicator"]; need(f"removes {x['dropped']} coded positives ({x['dropped_share_guarantee']}\\% of those with a time guarantee and {x['dropped_share_rest']}\\% of the rest)", "strict dropped")
need(f"rates at {x['rate_guarantee']:.0f}\\% and {x['rate_rest']:.0f}\\% and the odds ratio adjusted for platform and year at {x['OR'][0]:.2f} ({x['OR'][1]:.2f}--{x['OR'][2]:.2f})", "strict OR")
g = [x["OR"] for x in C["misclassification_grid"]]; need(f"lies between {min(g):.2f} and {max(g):.2f}, against a crude value of {C['crude_OR']:.2f}", "misclassification")
# --- reliability
a = C["agreement_after_recoding"]; e = a["explicit_claim_vs_author"]; lc = a["label_vs_explicit_corpus"]
need(f"in {e['both']+e['neither']} of the {a['n_common']} records ($\\kappa={e['kappa']:.2f}$; bootstrap 95\\% CI {e['kappa_CI'][0]:.2f}--{e['kappa_CI'][1]:.2f})", "explicit kappa")
need(f"in {lc['both']+lc['neither']} of the 5931 works", "label vs explicit"); need(f"($\\kappa={a['Finite/fixed/predefined time']['kappa']:.2f}$, against {a['Finite/fixed/predefined time']['kappa_before']:.2f} before)", "kappa after")
need(f"the blind coding gives {e['sensitivity']:.2f} and {e['specificity']:.2f} for the explicit-claim indicator", "Se/Sp")
# --- fresh blind sample coded after the recoding
fs = C["agreement_fresh_sample"]; ft, fi_ = fs["time_guarantee_label"], fs["integral_label"]; assert ft["author_only"] == 0 and ft["labeled"] == ft["unlabeled"] == 30
need(f"in {ft['agree']} of the {ft['n']} records ($\\kappa={ft['kappa']:.2f}$; bootstrap 95\\% CI {ft['kappa_CI'][0]:.2f}--{ft['kappa_CI'][1]:.2f})", "fresh kappa")
need(f"confirmed {ft['both']} of the {ft['labeled']} labeled records and all {ft['neither']} unlabeled ones", "fresh confirmed")
need(f"also {fi_['agree']} of {fi_['n']} ($\\kappa={fi_['kappa']:.2f}$; {fi_['kappa_CI'][0]:.2f}--{fi_['kappa_CI'][1]:.2f})", "fresh ISM")
need(f"gives {ft['sensitivity_weighted']:.2f} and {ft['specificity_weighted']:.2f} for the label", "fresh Se/Sp"); need(f"the time-guarantee label reaches $\\kappa={ft['kappa']:.2f}$", "fresh kappa in discussion")
need(f"= 0.83--{ft['kappa']:.2f})", "kappa range in abstract")
# --- abstracts indicators
d0 = A["discretization (original indicator)"]; d1 = A["sampling period or rate stated"]; d2 = A["embedded or real-time hardware named"]; d3 = A["any of the first three"]
need(f"Among the {A['n_experimental']} works coded with experimental or HIL validation, {d0['experimental'][0]:.1f}\\% mention discretization, {d1['experimental'][0]:.1f}\\% state", "impl 1")
need(f"{d2['experimental'][0]:.1f}\\% name an embedded or real-time platform; {d3['experimental'][0]:.1f}\\% ({d3['experimental'][1]:.1f}--{d3['experimental'][2]:.1f}\\%)", "impl 2")
need(f"the share is {d3['time_guarantee_experimental'][0]:.1f}\\%", "impl 3"); need(f"; {d0['count']} works) mention discretization", "108")
assert A["implicit, semi-implicit or consistent discretization"]["count"] == 3; need("Only three abstracts in the corpus name an implicit", "three abstracts")
ch = A["chattering"]; need(f"{ch['word_in_title_abstract_keywords'][0]:.0f}\\% of the works ({ch['count']})", "chatter word"); need(f"{ch['chatter_free_claim'][0]:.1f}\\% claim that it is eliminated", "chatter-free")
need(f"{ch['parasitic_or_actuator_dynamics'][0]:.1f}\\% refer to the actuator or unmodeled dynamics", "parasitic")
for key, lab in [("higher-order", "Higher-order sliding mode (STA/HOSM)"), ("observer compensation", "Observer compensation"), ("adaptive gain", "Adaptive gain"), ("boundary layer", "Boundary layer or continuous approximation"), ("mentioned, no technique", "Chattering mentioned, no technique named")]:
    q = ch["technique"][key]; need(f"{lab} & {q['count']} & {q['share'][0]:.1f} & " + " & ".join(f"{q['by_period'][p][0]:.1f}" for p in ("2016-2018", "2019-2021", "2022-2024", "2025-2026")) + f" & {q['experimental'][0]:.1f}", "chat row")
ev = A["event_triggered"]; need(f"with {ev['count']} works ({ev['share'][0]:.1f}\\%)", "event count"); need(f"({ev['experimental'][0]:.0f}\\%; 95\\% CI {ev['experimental'][1]:.0f}--{ev['experimental'][2]:.0f}\\%)", "event exp")
need(f"Second, {ev['with_time_guarantee'][0]:.0f}\\% of the event-triggered works claim", "event guarantee"); need(f"Third, {ev['zeno_mentioned'][0]:.0f}\\% of these abstracts mention Zeno", "event zeno"); need(f"but only {ev['also_discretization'][0]:.0f}\\% also treat", "event disc")
need(f"{ev['multi_agent'][0]:.0f}\\% of these works are multi-agent", "event multi"); assert round(ev["by_period"]["2016-2018"][0], 1) == 0.4 and round(ev["by_period"]["2025-2026"][0], 1) == 6.3
for kq, q in A["domains"].items():
    need(f"{kq} & {q['n']} & {q['share']:.1f} & {q['experimental'][0]:.0f} ({q['experimental'][1]:.0f}--{q['experimental'][2]:.0f}) & {q['time_guarantee']:.0f}", "domain row")
# --- tutorial sweeps
assert len(D) == 282 and not any(r["diverged"] for r in D); need("282 simulations"); need("390 simulations")
f = lambda c, k: float(T5[c][k])
assert round(f("SMC-E", "order_smax"), 2) == 1.02 and round(f("STA-E", "order_smax"), 2) == 2.00; need("The fitted orders are 1.02 for the explicit first-order law and 2.00 for the explicit super-twisting law")
assert round(f("SMC-E", "smax_over_Ts")) == 185 and round(f("STA-E", "smax_over_Ts2")) == 58 and round(f("SMC-E0", "smax_over_Ts")) == 28 and round(f("SMC-I", "smax_over_Ts"), 1) == 8.6
assert round(f("SMC-E", "smax_over_Ts")/f("SMC-E0", "smax_over_Ts"), 1) == 6.6 and round(f("SMC-E", "smax_over_Ts")/f("SMC-I", "smax_over_Ts")) in (21, 22) and 140 < f("STA-I", "smax_1ms")/f("STA-E", "smax_1ms") < 155
assert round(f("STA-E", "noise_exp_hf"), 2) == 0.52 and round(f("STA-I", "noise_exp_hf"), 2) == 0.54 and round(f("FXT-E", "noise_exp_hf"), 2) == 0.34 and round(f("FXT-I", "noise_exp_hf"), 2) == 0.35
assert round(f("SMC-I", "noise_exp_hf_low"), 1) == 1.0 and round(f("SMC-I", "hf_noise"), 1) == 25.7 and 42.9 < f("SMC-E", "urms_min") and f("SMC-E", "urms_max") < 44 and all(16.1 < f(c, "urms_min") and f(c, "urms_max") < 16.5 for c in ("SMC-I", "STA-E", "STA-I", "FXT-E", "FXT-I"))
need("0.52 and 0.54 for the two super-twisting forms"); need("0.34--0.35 for the fixed-time forms"); need("multiplies the constant by 6.6"); need("25.7 N$\\cdot$m")
print(f"{n} text checks, {len(fails)} failed"); [print("  MISSING", x) for x in fails]; sys.exit(1 if fails else 0)
