#!/usr/bin/env python3
"""Round-1 revision analyses on the coded corpus (Table S4).

Usage: python r1_corpus.py Table_S4.csv blind_coding_author_60.csv fulltext_calibration.csv blind_coding_author_r1_60.csv [out.json]

1. Stratum-specific odds ratios (time guarantee vs. experimental or HIL validation) for the eight platform classes,
   adjusted for year; Mantel-Haenszel pooled OR; Breslow-Day/Woolf homogeneity; likelihood-ratio test of the
   platform x time-guarantee interaction (Simpson check).
2. Calibration of the experimental indicator against two full-text samples: group-specific predictive values,
   corrected prevalence and corrected odds ratio with propagated uncertainty, and tipping-point analysis.
3. Agreement of the final (post-recoding) time-guarantee and integral labels with the two blind human codings
   (the first sample of 60 records and the fresh sample of 60 records coded after the recoding),
   and misclassification-corrected odds ratios.
Dependencies: numpy, pandas, scipy."""
import sys, json, random, numpy as np, pandas as pd
from scipy import stats

d = pd.read_csv(sys.argv[1]); R = {}; FT_CAL = sys.argv[3]
m = d[d["set"] != "historical canon (pre-2016)"].copy()
m["yr"] = m.year.clip(upper=2026)
L = m.variant_labels.fillna("").str.split("; ")
has = lambda lab: L.apply(lambda x: lab in x).values
FT = has("Finite/fixed/predefined time")
EXP = m.validation.fillna("").str.contains("experiment|HIL").values
yr = m.yr.values.astype(float); n = len(m)

def logit(X, y):
    b = np.zeros(X.shape[1])
    for _ in range(100):
        p = 1/(1+np.exp(-X@b)); H = X.T@(X*(p*(1-p))[:, None]); s = np.linalg.solve(H, X.T@(y-p)); b += s
        if np.abs(s).max() < 1e-10: break
    p = 1/(1+np.exp(-X@b)); ll = float((y*np.log(p)+(1-y)*np.log(1-p)).sum())
    return b, np.sqrt(np.diag(np.linalg.inv(H))), ll
def wilson(k, N, z=1.959964):
    p = k/N; c = (p+z*z/(2*N))/(1+z*z/N); h = z*np.sqrt(p*(1-p)/N+z*z/(4*N*N))/(1+z*z/N); return p, c-h, c+h

# ---------- 1. platform-specific odds ratios
order = ["Manipulator", "Aerial", "Marine or underwater", "Ground or legged", "Exoskeleton or medical",
         "Generic Euler–Lagrange", "Space", "Soft or continuum"]
rows = []; mh_num = mh_den = 0.0; lw = []; ww = []
for p in order:
    k = (m.platform == p).values
    a = int((FT & EXP & k).sum()); b = int((FT & ~EXP & k).sum()); c = int((~FT & EXP & k).sum()); e = int((~FT & ~EXP & k).sum())
    N = a+b+c+e; mh_num += a*e/N; mh_den += b*c/N
    X = np.column_stack([FT[k].astype(float), np.ones(k.sum()), yr[k]-2021.0])
    bb, se, _ = logit(X, EXP[k].astype(float))
    # exact (conditional) CI for the crude table as a small-sample check
    ex = stats.contingency.odds_ratio(np.array([[a, b], [c, e]]), kind="conditional"); ci = ex.confidence_interval(0.95)
    lw.append(np.log((a+.5)*(e+.5)/((b+.5)*(c+.5)))); ww.append(1/(1/(a+.5)+1/(b+.5)+1/(c+.5)+1/(e+.5)))
    rows.append(dict(platform=p, n_guarantee=a+b, exp_guarantee=a, rate_guarantee=round(100*a/(a+b), 1), n_rest=c+e, exp_rest=c,
                     rate_rest=round(100*c/(c+e), 1), diff_pp=round(100*(a/(a+b)-c/(c+e)), 1),
                     OR_year_adj=round(float(np.exp(bb[0])), 2), lo=round(float(np.exp(bb[0]-1.96*se[0])), 2), hi=round(float(np.exp(bb[0]+1.96*se[0])), 2),
                     OR_exact=round(float(ex.statistic), 2), exact_lo=round(float(ci.low), 2), exact_hi=round(float(ci.high), 2)))
R["platform_table"] = rows
lw = np.array(lw); ww = np.array(ww); pooled = (ww*lw).sum()/ww.sum(); Q = float((ww*(lw-pooled)**2).sum())
R["mantel_haenszel_OR"] = round(mh_num/mh_den, 3)
R["woolf_Q"] = dict(Q=round(Q, 2), df=7, p=round(float(stats.chi2.sf(Q, 7)), 4), I2=round(max(0, (Q-7)/Q)*100, 1))
# interaction model: platform dummies + year + FT (+ FT x platform)
plats = order[1:]
P = np.column_stack([(m.platform == p).values.astype(float) for p in plats])
X0 = np.column_stack([FT.astype(float), np.ones(n), P, yr-2021.0]); b0, se0, ll0 = logit(X0, EXP.astype(float))
X1 = np.column_stack([X0, P*FT[:, None]]); b1, se1, ll1 = logit(X1, EXP.astype(float))
lr = 2*(ll1-ll0); R["common_OR_platform_year"] = [round(float(np.exp(b0[0])), 2), round(float(np.exp(b0[0]-1.96*se0[0])), 2), round(float(np.exp(b0[0]+1.96*se0[0])), 2)]
R["interaction_LR"] = dict(chi2=round(float(lr), 2), df=7, p=round(float(stats.chi2.sf(lr, 7)), 4))
# leave-one-platform-out common OR
loo = {}
for p in order:
    k = (m.platform != p).values; rest = [q for q in order if q != p][1:]
    Xk = np.column_stack([FT[k].astype(float), np.ones(k.sum())] + [(m.platform[k] == q).values.astype(float) for q in rest] + [yr[k]-2021.0])
    bb, se, _ = logit(Xk, EXP[k].astype(float)); loo[p] = [round(float(np.exp(bb[0])), 2), round(float(np.exp(bb[0]-1.96*se[0])), 2), round(float(np.exp(bb[0]+1.96*se[0])), 2)]
R["leave_one_platform_out"] = loo
# random-effects summary of the stratum log-ORs (DerSimonian-Laird) with prediction interval
tau2 = max(0.0, (Q-7)/(ww.sum()-(ww**2).sum()/ww.sum())); wr = 1/(1/ww+tau2); mu = (wr*lw).sum()/wr.sum(); se_mu = np.sqrt(1/wr.sum())
tcrit = stats.t.ppf(0.975, 6); pi = tcrit*np.sqrt(tau2+se_mu**2)
R["random_effects"] = dict(OR=round(float(np.exp(mu)), 2), lo=round(float(np.exp(mu-1.96*se_mu)), 2), hi=round(float(np.exp(mu+1.96*se_mu)), 2),
                           tau2=round(float(tau2), 3), pred_lo=round(float(np.exp(mu-pi)), 2), pred_hi=round(float(np.exp(mu+pi)), 2))

# ---------- 2. calibration of the experimental indicator against full texts (two samples; fulltext_calibration.csv)
cal = pd.read_csv(FT_CAL); cal["true"] = cal.full_text.isin(["EXP", "HIL"]); cal = cal[~cal.full_text.str.startswith("not classifiable")]
def cell(sample, group, coded):
    q = cal[(cal.coded == coded) & (cal.group == group if group else True) & (cal["sample"] == sample if sample else True)]
    return int(q.true.sum()), int(len(q))
rng = np.random.default_rng(20261211); B = 200000
def jeff(k, N): return rng.beta(k+.5, N-k+.5, B)
s1p = cell(1, None, "positive"); s1n = cell(1, None, "negative"); s2p = cell(2, None, "positive"); s2n = cell(2, None, "negative")
G = {}
for g, key in (("time guarantee", "guarantee"), ("no time guarantee", "rest")):
    tp, np_ = cell(None, g, "positive"); fn, nn = cell(None, g, "negative")
    G[key] = dict(TP=tp, n_pos=np_, PPV=round(tp/np_, 3), PPV_CI=[round(x, 2) for x in wilson(tp, np_)[1:]], FN=fn, n_neg=nn, FOR=round(fn/nn, 3),
                  FOR_CI=[round(max(0.0, wilson(fn, nn)[1]), 3), round(wilson(fn, nn)[2], 3)], FOR_upper=round(wilson(fn, nn)[2], 3))
fisher = stats.fisher_exact([[G["guarantee"]["TP"], G["guarantee"]["n_pos"]-G["guarantee"]["TP"]], [G["rest"]["TP"], G["rest"]["n_pos"]-G["rest"]["TP"]]])[1]
n1, n0 = int(FT.sum()), int((~FT).sum()); r1, r0 = EXP[FT].mean(), EXP[~FT].mean(); p_obs = EXP.mean()
ppv1, ppv0 = G["guarantee"]["TP"]/G["guarantee"]["n_pos"], G["rest"]["TP"]/G["rest"]["n_pos"]
for1, for0 = G["guarantee"]["FN"]/G["guarantee"]["n_neg"], G["rest"]["FN"]/G["rest"]["n_neg"]
c1, c0 = ppv1*r1+for1*(1-r1), ppv0*r0+for0*(1-r0); pc = (n1*c1+n0*c0)/n   # Equation (1) by group
P1, P0 = jeff(G["guarantee"]["TP"], G["guarantee"]["n_pos"]), jeff(G["rest"]["TP"], G["rest"]["n_pos"]); F1, F0 = jeff(G["guarantee"]["FN"], G["guarantee"]["n_neg"]), jeff(G["rest"]["FN"], G["rest"]["n_neg"])
R1 = rng.beta(EXP[FT].sum()+.5, n1-EXP[FT].sum()+.5, B); R0 = rng.beta(EXP[~FT].sum()+.5, n0-EXP[~FT].sum()+.5, B)
C1 = P1*R1+F1*(1-R1); C0 = P0*R0+F0*(1-R0); PC = (n1*C1+n0*C0)/n; ORc = (C1/(1-C1))/(C0/(1-C0)); ORp = (P1*R1/(1-P1*R1))/(P0*R0/(1-P0*R0))
pct = lambda x: [round(float(v), 3) for v in np.percentile(x, [50, 2.5, 97.5])]
ppv_w = (n1*ppv1*r1+n0*ppv0*r0)/(n*p_obs)
R["calibration"] = dict(p_obs=round(float(p_obs), 4), sample1=dict(confirmed=s1p[0], coded_positive=s1p[1], PPV=round(s1p[0]/s1p[1], 3), PPV_CI=[round(x, 2) for x in wilson(*s1p)[1:]], false_negatives=s1n[0], coded_negative_classifiable=s1n[1]),
    sample2=dict(confirmed=s2p[0], coded_positive=s2p[1], false_negatives=s2n[0], coded_negative=s2n[1]), n_in_final_corpus=int((cal.group != "not in the final corpus").sum()),
    by_group=G, fisher_p_PPV=round(float(fisher), 2), PPV_weighted=round(float(ppv_w), 3), corrected_prevalence_point=round(float(pc), 3), ratio_obs_over_corrected=round(float(p_obs/pc), 2),
    corrected_prevalence_mc=pct(PC), ratio_mc=pct(R1*0+(n1*R1+n0*R0)/n/PC), corrected_rate_guarantee=round(float(c1), 3), corrected_rate_rest=round(float(c0), 3),
    corrected_OR_point=round(float((c1/(1-c1))/(c0/(1-c0))), 2), corrected_OR_mc=pct(ORc), prob_corrected_OR_below_1=round(float((ORc < 1).mean()), 3), corrected_OR_mc_no_FOR=pct(ORp))
R["tipping"] = dict(rate_guarantee=round(float(r1), 4), rate_rest=round(float(r0), 4),
    FN_excess_needed_equal_PPV=round(float(ppv_w*(r0-r1)/(1-r1)), 3), FN_excess_needed_group_PPV=round(float((ppv0*r0-ppv1*r1)/(1-r1)), 3),
    FOR_guarantee=G["guarantee"]["FOR"], FOR_CI_guarantee=G["guarantee"]["FOR_CI"], FOR_upper_guarantee=G["guarantee"]["FOR_upper"], n_neg_guarantee=G["guarantee"]["n_neg"])
ex2 = cal[(cal["sample"] == 2) & cal.true]
R["fulltext_implementation"] = dict(n_confirmed=int(len(ex2)), control_period_or_rate_stated=int((ex2.control_period_or_rate_stated == "yes").sum()),
    stated_CI=[round(100*x) for x in wilson(int((ex2.control_period_or_rate_stated == "yes").sum()), len(ex2))[1:]], discretization_of_law_stated=int((ex2.discretization_of_law_stated == "yes").sum()))

# ---------- 3. agreement after the recoding and misclassification-corrected OR
if True:
    bc = pd.read_csv(sys.argv[2]).set_index("id")
    def kappa(a, b):
        a = np.asarray(a, bool); b = np.asarray(b, bool); po = (a == b).mean(); pe = a.mean()*b.mean()+(1-a.mean())*(1-b.mean())
        return round(float(po), 3), round(float((po-pe)/(1-pe)), 3) if pe < 1 else 1.0
    S = m.set_index("id"); ids = [i for i in bc.index if bc.loc[i, "author_pertinent"] == "yes" and i in S.index]
    lab = lambda i, name: name in str(S.loc[i, "variant_labels"]).split("; ")
    out = {"n_common": len(ids)}
    for col, name in [("author_time_guarantee", "Finite/fixed/predefined time"), ("author_ISM", "Integral (ISM)")]:
        a = [bc.loc[i, col] == "yes" for i in ids]; f = [lab(i, name) for i in ids]; a_, f_ = np.array(a), np.array(f)
        po, k = kappa(a, f)
        # bootstrap CI of kappa
        bs = []; r2 = np.random.default_rng(7)
        for _ in range(5000):
            j = r2.integers(0, len(ids), len(ids)); bs.append(kappa(a_[j], f_[j])[1])
        out[name] = dict(agreement=po, kappa=k, kappa_CI=[round(float(x), 2) for x in np.percentile(bs, [2.5, 97.5])],
                         both=int((a_ & f_).sum()), author_only=int((a_ & ~f_).sum()), rule_only=int((~a_ & f_).sum()), neither=int((~a_ & ~f_).sum()),
                         kappa_before=None)
        if col.replace("author_", "rule_v22_") in bc.columns:
            o = [bc.loc[i, col.replace("author_", "rule_v22_")] == "yes" for i in ids]; out[name]["kappa_before"] = kappa(a, o)[1]
    # explicit-claim indicator (rule unchanged since before the blind coding)
    a_ = np.array([bc.loc[i, "author_time_guarantee"] == "yes" for i in ids]); e_ = np.array([S.loc[i, "convergence_stated"] in ("finite time", "fixed time", "predefined/prescribed") for i in ids])
    po, k = kappa(a_, e_); r2 = np.random.default_rng(7); bs = []
    for _ in range(5000):
        j = r2.integers(0, len(ids), len(ids)); bs.append(kappa(a_[j], e_[j])[1])
    out["explicit_claim_vs_author"] = dict(agreement=po, kappa=k, kappa_CI=[round(float(x), 2) for x in np.percentile(bs, [2.5, 97.5])], agreement_CI=[round(100*x, 1) for x in wilson(int((a_ == e_).sum()), len(ids))[1:]],
        both=int((a_ & e_).sum()), author_only=int((a_ & ~e_).sum()), rule_only=int((~a_ & e_).sum()), neither=int((~a_ & ~e_).sum()),
        sensitivity=round(float((a_ & e_).sum()/a_.sum()), 3), specificity=round(float((~a_ & ~e_).sum()/(~a_).sum()), 3))
    expl = m.convergence_stated.isin(["finite time", "fixed time", "predefined/prescribed"]).values
    out["label_vs_explicit_corpus"] = dict(both=int((FT & expl).sum()), label_only=int((FT & ~expl).sum()), explicit_only=int((~FT & expl).sum()), neither=int((~FT & ~expl).sum()))
    a = [bc.loc[i, "author_experimental"] == "yes" for i in ids]; f = [bool(EXP[list(m.id).index(i)]) for i in ids]
    out["experimental_final"] = dict(zip(["agreement", "kappa"], kappa(a, f)))
    R["agreement_after_recoding"] = out
    # fresh blind sample coded after the recoding (30 records with the label and 30 without, drawn at random)
    fb = pd.read_csv(sys.argv[4]).set_index("id"); fid = list(fb.index); assert all(i in S.index for i in fid)
    def kap(p):
        N = len(p); po = sum(a == b for a, b in p)/N; pa = sum(a for a, _ in p)/N; pb = sum(b for _, b in p)/N; pe = pa*pb+(1-pa)*(1-pb)
        return (po-pe)/(1-pe) if pe < 1 else 1.0
    def fresh(col, rule):
        p = [(fb.loc[i, col] == "yes", bool(rule(i))) for i in fid]; rnd = random.Random(7); bs = sorted(kap([p[rnd.randrange(len(p))] for _ in p]) for _ in range(5000))
        both = sum(a and b for a, b in p); a_only = sum(a and not b for a, b in p); r_only = sum(b and not a for a, b in p); neither = sum(not a and not b for a, b in p)
        return dict(n=len(p), agree=both+neither, kappa=round(kap(p), 3), kappa_CI=[round(bs[125], 2), round(bs[4874], 2)], both=both, author_only=a_only, rule_only=r_only, neither=neither)
    f1 = fresh("author_time_guarantee", lambda i: lab(i, "Finite/fixed/predefined time"))
    ppv_l, npv_l = f1["both"]/(f1["both"]+f1["rule_only"]), f1["neither"]/(f1["neither"]+f1["author_only"]); pl = float(FT.mean())
    f1.update(labeled=f1["both"]+f1["rule_only"], unlabeled=f1["neither"]+f1["author_only"], label_share_corpus=round(pl, 4),
              sensitivity_weighted=round(ppv_l*pl/(ppv_l*pl+(1-npv_l)*(1-pl)), 2), specificity_weighted=round(npv_l*(1-pl)/(npv_l*(1-pl)+(1-ppv_l)*pl), 2))
    R["agreement_fresh_sample"] = {"time_guarantee_label": f1,
        "explicit_claim": fresh("author_time_guarantee", lambda i: S.loc[i, "convergence_stated"] in ("finite time", "fixed time", "predefined/prescribed")),
        "integral_label": fresh("author_ISM", lambda i: lab(i, "Integral (ISM)"))}
# misclassification-corrected OR (non-differential, matrix method on the platform-pooled 2x2 table)
a = (FT & EXP).sum(); b = (FT & ~EXP).sum(); c = (~FT & EXP).sum(); e = (~FT & ~EXP).sum()
grid = []
for se_ in (1.0, 0.95, 0.9, 0.85, 0.8):
    for sp_ in (1.0, 0.98, 0.95):
        # true exposed among EXP: (a - (1-sp)(a+c)) / (se+sp-1)
        A1 = (a-(1-sp_)*(a+c))/(se_+sp_-1); C1 = (a+c)-A1; B1 = (b-(1-sp_)*(b+e))/(se_+sp_-1); E1 = (b+e)-B1
        grid.append(dict(Se=se_, Sp=sp_, OR=round(float(A1*E1/(B1*C1)), 3)))
R["crude_OR"] = round(float(a*e/(b*c)), 3); R["misclassification_grid"] = grid
out = sys.argv[5] if len(sys.argv) > 5 else None
print(json.dumps(R, indent=1, ensure_ascii=False))
if out:
    with open(out, "w", encoding="utf-8") as fh: json.dump(R, fh, indent=1, ensure_ascii=False)
