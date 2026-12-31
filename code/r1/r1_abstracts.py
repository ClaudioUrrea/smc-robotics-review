#!/usr/bin/env python3
"""Round-1 revision: keyword indicators of digital implementation in titles and abstracts.

Usage: python r1_abstracts.py Table_S4.csv abstracts_cache.json [out.json]
The abstracts cache (record id -> {"a": abstract}) is built from the raw database exports by code/rs3/rs3_abstracts.py;
it cannot be redistributed. The indicators are lower bounds on what a full text may contain."""
import sys, re, json, numpy as np, pandas as pd
d = pd.read_csv(sys.argv[1]); ab = json.load(open(sys.argv[2], encoding="utf-8"))
m = d[d["set"] != "historical canon (pre-2016)"].copy(); n = len(m)
txt = [(t if isinstance(t, str) else "") + " " + ab.get(i, {}).get("a", "") for i, t in zip(m.id, m.title)]
EXP = m.validation.fillna("").str.contains("experiment|HIL").values
FT = m.variant_labels.fillna("").str.split("; ").apply(lambda x: "Finite/fixed/predefined time" in x).values
yr = m.year.clip(upper=2026).values
def wilson(k, N, z=1.959964):
    p = k/N; c = (p+z*z/(2*N))/(1+z*z/N); h = z*np.sqrt(p*(1-p)/N+z*z/(4*N*N))/(1+z*z/N); return [round(100*p, 1), round(100*(c-h), 1), round(100*(c+h), 1)]
PAT = {
 "discretization (original indicator)": r"discrete[\s-]*time|sampled[\s-]*data|digital implementation|implicit discreti|discretization",
 "sampling period or rate stated": r"sampling (?:period|time|rate|interval|frequenc)|sample (?:time|rate|period)|control (?:frequency|rate|period|cycle)|(?:update|loop) (?:rate|frequency)|\b\d+(?:\.\d+)?\s?k?Hz\b",
 "embedded or real-time hardware named": r"micro[\s-]*controller|\bDSP\b|\bFPGA\b|embedded|dSPACE|real[\s-]*time (?:implementation|hardware|controller|platform|target|system|experiment)|on-?board comput|STM32|Arduino|Raspberry|Pixhawk|\bPX4\b|xPC|Simulink Real-Time|\bROS\b",
 "implicit, semi-implicit, or consistent discretization": r"implicit (?:euler|discreti|method|scheme)|semi[\s-]*implicit|consistent discreti|backward[\s-]*euler",
 "noise or measurement error": r"noise|measurement error",
}
H = {k: np.array([bool(re.search(p, t, re.I)) for t in txt]) for k, p in PAT.items()}
R = {"n": n, "n_experimental": int(EXP.sum()), "n_time_guarantee": int(FT.sum())}
for k, h in H.items():
    R[k] = dict(all=wilson(h.sum(), n), count=int(h.sum()), experimental=wilson(h[EXP].sum(), EXP.sum()), count_experimental=int(h[EXP].sum()),
                simulation_only=wilson(h[~EXP].sum(), (~EXP).sum()), time_guarantee=wilson(h[FT].sum(), FT.sum()), count_time_guarantee=int(h[FT].sum()),
                time_guarantee_experimental=wilson(h[FT & EXP].sum(), (FT & EXP).sum()))
a = H["discretization (original indicator)"]; b = H["sampling period or rate stated"]; c = H["embedded or real-time hardware named"]
R["any of the first two"] = dict(all=wilson((a | b).sum(), n), experimental=wilson((a | b)[EXP].sum(), EXP.sum()), count_experimental=int((a | b)[EXP].sum()))
R["any of the first three"] = dict(all=wilson((a | b | c).sum(), n), experimental=wilson((a | b | c)[EXP].sum(), EXP.sum()), count_experimental=int((a | b | c)[EXP].sum()),
                                   time_guarantee_experimental=wilson((a | b | c)[FT & EXP].sum(), (FT & EXP).sum()))
R["discretization_by_period"] = {f"{lo}-{hi}": wilson(a[(yr >= lo) & (yr <= hi)].sum(), ((yr >= lo) & (yr <= hi)).sum()) for lo, hi in [(2016, 2018), (2019, 2021), (2022, 2024), (2025, 2026)]}
# event-triggered works: do they treat the discretization of the law itself?
txtk = [t + " " + ab.get(i, {}).get("k", "") for t, i in zip(txt, m.id)]          # title + abstract + author keywords
ev = np.array([bool(re.search(r"event[\s-]*trigger", t, re.I)) for t in txtk])
R["event_triggered"] = dict(count=int(ev.sum()), share=wilson(ev.sum(), n), experimental=wilson(EXP[ev].sum(), ev.sum()),
    by_period={f"{lo}-{hi}": wilson(ev[(yr >= lo) & (yr <= hi)].sum(), ((yr >= lo) & (yr <= hi)).sum()) for lo, hi in [(2016, 2018), (2019, 2021), (2022, 2024), (2025, 2026)]},
    zeno_mentioned=wilson(np.array([bool(re.search(r"zeno|inter[\s-]*event|minimum inter", t, re.I)) for t in txt])[ev].sum(), ev.sum()),
    with_time_guarantee=wilson(FT[ev].sum(), ev.sum()), also_discretization=wilson(a[ev].sum(), ev.sum()),
    dynamic_or_self=wilson(np.array([bool(re.search(r"dynamic event|self[\s-]*trigger|adaptive event", t, re.I)) for t in txt])[ev].sum(), ev.sum()),
    platforms=m.platform[ev].value_counts().to_dict(), multi_agent=wilson(m.variant_labels.fillna("").str.contains("Multi-agent")[ev].sum(), ev.sum()))
# chattering: the word itself versus the coded treatment (Table S4)
ch = np.array([bool(re.search(r"chatter", t, re.I)) for t in txtk]); ct = m.chattering_treatment.fillna("")
per = [(2016, 2018), (2019, 2021), (2022, 2024), (2025, 2026)]
R["chattering"] = dict(word_in_title_abstract_keywords=wilson(ch.sum(), n), count=int(ch.sum()),
    word_by_period={f"{lo}-{hi}": wilson(ch[(yr >= lo) & (yr <= hi)].sum(), ((yr >= lo) & (yr <= hi)).sum()) for lo, hi in per},
    neither_word_nor_technique=wilson((ct == "neither the word nor a technique").sum(), n),
    neither_by_period={f"{lo}-{hi}": wilson((ct == "neither the word nor a technique")[(yr >= lo) & (yr <= hi)].sum(), ((yr >= lo) & (yr <= hi)).sum()) for lo, hi in per},
    technique={k: dict(count=int(ct.str.contains(p).sum()), share=wilson(ct.str.contains(p).sum(), n), experimental=wilson(EXP[ct.str.contains(p).values].sum(), ct.str.contains(p).sum()),
                       by_period={f"{lo}-{hi}": wilson(ct.str.contains(p)[(yr >= lo) & (yr <= hi)].sum(), ((yr >= lo) & (yr <= hi)).sum()) for lo, hi in per})
               for k, p in [("Higher-order sliding mode (STA/HOSM)", "higher-order"), ("Observer compensation", "observer compensation"), ("Adaptive gain", "adaptive gain"), ("Boundary layer or continuous approximation", "boundary layer"), ("Chattering mentioned, no technique named", "no technique named")]},
    chatter_free_claim=wilson(np.array([bool(re.search(r"chattering[\s-]*free|chatter[\s-]*free|without chattering|eliminat\w+ (?:the )?chattering|no chattering", t, re.I)) for t in txtk]).sum(), n),
    parasitic_or_actuator_dynamics=wilson(np.array([bool(re.search(r"unmodel+ed dynamics|actuator dynamics|parasitic", t, re.I)) for t in txtk])[ch].sum(), ch.sum()))
# stricter experimental indicator: wording such as "simulation experiments", "virtual prototype" or software-in-the-loop is not counted
EXPR = r"experiment|real[\s-]*time implementation|hardware|test[\s-]*bed|prototype|laborator|validated on|physical platform|real robot|on a real|testing platform|flight test|sea trial|field test|hardware[\s-]*in[\s-]*the[\s-]*loop|\bHIL\b|processor[\s-]*in[\s-]*the[\s-]*loop"
SOFT = r"(?:simulat\w*|numerical|virtual|computer)(?:[\s-]based)?(?:\s(?!and\b|or\b|as\b|with\b|to\b)\w+){0,2}\sexperiment\w*|virtual prototype\w*|software[\s-]*in[\s-]*the[\s-]*loop"
strict = np.array([bool(re.search(EXPR, re.sub(SOFT, " ", t, flags=re.I), re.I)) for t in txtk]) & EXP
def logit(X, y):
    b = np.zeros(X.shape[1])
    for _ in range(100):
        p = 1/(1+np.exp(-X@b)); Hm = X.T@(X*(p*(1-p))[:, None]); st = np.linalg.solve(Hm, X.T@(y-p)); b += st
        if np.abs(st).max() < 1e-10: break
    return b, np.sqrt(np.diag(np.linalg.inv(Hm)))
plats = sorted(m.platform.unique())[1:]
Xd = np.column_stack([FT.astype(float), np.ones(n)] + [(m.platform == p).values.astype(float) for p in plats] + [yr-2021.0])
bs, ses = logit(Xd, strict.astype(float))
R["strict_experimental_indicator"] = dict(positives=int(strict.sum()), dropped=int(EXP.sum()-strict.sum()), dropped_share_guarantee=round(100*(1-strict[FT].sum()/EXP[FT].sum()), 1),
    dropped_share_rest=round(100*(1-strict[~FT].sum()/EXP[~FT].sum()), 1), rate_all=round(100*strict.mean(), 1), rate_guarantee=round(100*strict[FT].mean(), 1), rate_rest=round(100*strict[~FT].mean(), 1),
    OR=[round(float(np.exp(bs[0])), 2), round(float(np.exp(bs[0]-1.96*ses[0])), 2), round(float(np.exp(bs[0]+1.96*ses[0])), 2)])
# application domains and actuation technologies named in title, abstract or keywords
DOM = {
 "Formation and cooperative control": r"formation|cooperative|multi[\s-]*(?:agent|robot|UAV|AUV|vehicle)|swarm|platoon",
 "Rehabilitation, exoskeletons, and prostheses": r"rehabilitat|exoskeleton|prosthe|orthos",
 "Wheeled and tracked mobile robots": r"wheeled mobile|differential[\s-]drive|mecanum|omni[\s-]*directional|skid[\s-]steer|tracked",
 "Payload transport and aerial manipulation": r"payload|slung|suspended load|aerial manipulat|cable[\s-]suspended",
 "Marine path-following, positioning, and docking": r"path[\s-]following|dynamic positioning|berthing|docking",
 "Parallel and Stewart-type mechanisms": r"delta robot|parallel (?:robot|manipulator|mechanism)|Stewart",
 "Flexible-joint and series-elastic arms": r"flexible[\s-]*(?:joint|link)|series elastic",
 "Surgery and medical intervention": r"surg|needle|catheter|endoscop|intravitreal|tissue",
 "Human–robot interaction and collaboration": r"human[\s-]*robot|cobot|collaborative robot|physical interaction",
 "Pneumatic actuation (including artificial muscles)": r"pneumatic",
 "Inspection and maintenance": r"inspection|maintenance|pipeline|power[\s-]*line",
 "Manufacturing (welding, machining, grinding, assembly)": r"weld|machining|milling|grinding|polishing|assembly|deburr|pick[\s-]and[\s-]place|spray",
 "Agriculture and field robots": r"agricultur|farm|tractor|orchard|greenhouse",
 "Cable-driven robots": r"cable[\s-]*driven",
 "Legged, biped, and humanoid robots": r"biped|humanoid|quadruped|legged|walking robot",
 "Teleoperation and haptics": r"teleoperat|bilateral|haptic|master[\s-]slave",
 "Hydraulic actuation": r"hydraulic",
}
R["domains"] = {}
for k, p in DOM.items():
    h = np.array([bool(re.search(p, t, re.I)) for t in txtk])
    R["domains"][k] = dict(n=int(h.sum()), share=round(100*h.mean(), 1), experimental=wilson(EXP[h].sum(), h.sum()), n_exp=int(EXP[h].sum()),
                           time_guarantee=round(100*FT[h].mean(), 1))
print(json.dumps(R, indent=1, ensure_ascii=False))
if len(sys.argv) > 3: json.dump(R, open(sys.argv[3], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
