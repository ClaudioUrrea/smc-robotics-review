#!/usr/bin/env python3
"""Tutorial illustration, part 2: sampled accuracy, explicit versus implicit (backward-Euler) discretization, and noise gain.

Same plant, reference, gains and metrics as smc_tutorial.py. Six laws:
  SMC-E  first-order law, explicit:            w = -K sign(s_k)
  SMC-I  first-order law, implicit:            w = -K proj_[-1,1](s_k/(K Ts))            (Acary and Brogliato, 2010)
  STA-E  super-twisting, explicit Euler        (as in smc_tutorial.py)
  STA-I  super-twisting, implicit Euler        (Brogliato, Polyakov and Efimov, 2020)
  FXT-E  fixed-time super-twisting, explicit   (as in smc_tutorial.py)
  FXT-I  fixed-time super-twisting, implicit reaching law (same backward-Euler construction; no proof claimed)
  SMC-E0 as SMC-E but without the +/-60 N m torque limit (sweep A only; isolates the effect of saturation)
Sweep A: Ts in {0.25, 0.5, 1, 2, 5, 10} ms, no noise (42 runs).  Sweep B: Ts = 1 ms, noise scale in {0.1, 0.3, 1, 3, 10}
times (1 mrad, 10 mrad/s), 8 seeds (240 runs).  Pure Python; deterministic. Reproduces known results; NOT new research.
Usage: python3 smc_discretization.py"""
import math, random, json, os
from multiprocessing import Pool
from smc_tutorial import MCg, NOM, rk4, ref, P, sgn, sig

def implicit_sta(s, z, h, k1, k2, c2=0.0):
    """One backward-Euler step of  ds = -k1|x|^(1/2)sgn(x) - c2|x|^(3/2)sgn(x) + z,  dz in -k2 Sgn(x), nominal unit input gain.
    Returns (w, z_next): w is the commanded reaching term, x the predicted s at the next sample."""
    a = s + h*z; r = h*h*k2
    if abs(a) <= r:                       # predicted s is exactly zero; the selection xi = a/r lies in [-1, 1]
        zn = z - h*k2*(a/r); return zn, zn
    sg = 1.0 if a > 0 else -1.0; A = abs(a) - r
    y = math.sqrt(A)                      # solve  h c2 y^3 + y^2 + h k1 y - A = 0  for y = |x|^(1/2) > 0 (unique root)
    for _ in range(50):
        f = h*c2*y**3 + y*y + h*k1*y - A; df = 3*h*c2*y*y + 2*y + h*k1; yn = y - f/df
        if yn <= 0: yn = y/2
        if abs(yn-y) < 1e-15: y = yn; break
        y = yn
    zn = z - h*k2*sg
    return -k1*sg*y - c2*sg*y**3 + zn, zn

def run(args):
    ctrl, Ts, scale, seed, T = args
    rnd = random.Random(1000*seed+7); nsub = 4 if Ts <= 0.005 else 8; h = Ts/nsub; N = int(round(T/Ts))
    q0, d0, _ = ref(0.0); x = [q0[0]+0.2, q0[1]-0.2, d0[0], d0[1]]; z = [0.0, 0.0]; t = 0.0
    sq, sv = 1e-3*scale, 1e-2*scale
    S = []; TAU = []; E = []
    for k in range(N):
        qm = [x[0]+rnd.gauss(0, sq), x[1]+rnd.gauss(0, sq)] if scale else x[:2]
        vm = [x[2]+rnd.gauss(0, sv), x[3]+rnd.gauss(0, sv)] if scale else x[2:]
        qr, dr, ar = ref(t); e = [qm[i]-qr[i] for i in range(2)]; ed = [vm[i]-dr[i] for i in range(2)]
        v = [0.0, 0.0]
        for i in range(2):
            if ctrl in ('SMC-E', 'SMC-E0', 'SMC-I', 'STA-E', 'STA-I'):
                s = ed[i]+P['lam']*e[i]; base = ar[i]-P['lam']*ed[i]
                if ctrl in ('SMC-E', 'SMC-E0'): w = -P['bl_K']*sgn(s)
                elif ctrl == 'SMC-I': w = -max(-P['bl_K'], min(P['bl_K'], s/Ts))
                elif ctrl == 'STA-E': z[i] += -P['sta_k2']*sgn(s)*Ts; w = -P['sta_k1']*sig(s, 0.5)+z[i]
                else: w, z[i] = implicit_sta(s, z[i], Ts, P['sta_k1'], P['sta_k2'])
            else:
                a_, b_, k1, k2, eps = P['fx_a'], P['fx_b'], P['fx_k1'], P['fx_k2'], P['eps']
                s = ed[i]+k1*sig(e[i], a_)+k2*sig(e[i], b_)
                base = ar[i]-(k1*a_*max(abs(e[i]), eps)**(a_-1)+k2*b_*abs(e[i])**(b_-1))*ed[i]
                if ctrl == 'FXT-E': z[i] += -P['fx_k3']*sgn(s)*Ts; w = -P['fx_c1']*sig(s, 0.5)-P['fx_c2']*sig(s, 1.5)+z[i]
                else: w, z[i] = implicit_sta(s, z[i], Ts, P['fx_c1'], P['fx_k3'], P['fx_c2'])
            v[i] = base+w
        M, C, g = MCg(NOM, qm, vm)
        tau = [M[i][0]*v[0]+M[i][1]*v[1]+C[i][0]*vm[0]+C[i][1]*vm[1]+g[i] for i in range(2)]
        if ctrl != 'SMC-E0': tau = [max(-60, min(60, u)) for u in tau]
        for _ in range(nsub): x = rk4(t, x, tau, h); t += h
        if any(abs(c) > 1e3 for c in x): return dict(ctrl=ctrl, Ts=Ts, scale=scale, seed=seed, diverged=True)
        qt, dt_, _ = ref(t); et = [x[0]-qt[0], x[1]-qt[1]]; edt = [x[2]-dt_[0], x[3]-dt_[1]]
        if ctrl.startswith('FXT'): st = [edt[i]+P['fx_k1']*sig(et[i], P['fx_a'])+P['fx_k2']*sig(et[i], P['fx_b']) for i in range(2)]
        else: st = [edt[i]+P['lam']*et[i] for i in range(2)]
        S.append(st); TAU.append(tau); E.append(et)
    i0 = int(round(2.0/Ts)); n = len(E)
    smax = max(max(abs(a), abs(b)) for a, b in S[i0:])
    srms = math.sqrt(sum(a*a+b*b for a, b in S[i0:])/(n-i0)/2)
    rmse = math.sqrt(sum(a*a+b*b for a, b in E[i0:])/(n-i0)/2)
    urms = math.sqrt(sum(a*a+b*b for a, b in TAU[i0:])/(n-i0)/2)
    tv = sum(abs(TAU[k][j]-TAU[k-1][j]) for k in range(i0+1, n) for j in range(2))/(2*(T-2.0))
    w = max(1, int(round(0.02/Ts))); hf = 0.0
    for k in range(i0+w, n):
        for j in range(2):
            ma = sum(TAU[m][j] for m in range(k-w, k))/w; hf += (TAU[k][j]-ma)**2
    hf = math.sqrt(hf/((n-i0-w)*2))
    return dict(ctrl=ctrl, Ts=Ts, scale=scale, seed=seed, diverged=False, smax=smax, srms=srms, rmse=rmse, urms=urms, tv=tv, hf=hf)

LAWS = ['SMC-E', 'SMC-I', 'STA-E', 'STA-I', 'FXT-E', 'FXT-I']
TS = (0.00025, 0.0005, 0.001, 0.002, 0.005, 0.010); SCALES = (0.1, 0.3, 1.0, 3.0, 10.0)
if __name__ == "__main__":
    jobs = [(c, Ts, 0.0, 0, 5.0) for c in LAWS+['SMC-E0'] for Ts in TS] + [(c, 0.001, sc, s, 5.0) for c in LAWS for sc in SCALES for s in range(1, 9)]
    with Pool(max(1, os.cpu_count() or 1)) as pool: res = pool.map(run, jobs)
    out = os.path.dirname(os.path.abspath(__file__))
    json.dump(dict(P=P, laws=LAWS, Ts=TS, scales=SCALES, results=res), open(os.path.join(out, "discretization_raw.json"), "w"), indent=1)
    print("done", len(res), "diverged", sum(r['diverged'] for r in res))
