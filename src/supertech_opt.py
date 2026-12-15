#!/usr/bin/env python3
"""Super Technology upgrade optimizer (Wing Fighter) for Chillosaurus / Angus.

Ladder rules (Biochemical FDI step changed from +2 to +1 per 20 levels on 2026-10-20) read from https://wingfighter.uy.sg/assets/js/data_supertech.js?v=8a48a1b2 (2026-10-19):
  * Cost of going level L -> L+1 is BUCKETS[L // 20] points (1 Supercomputing Chip = 1 point). 260,000 per tech.
  * Reaching level L (1..180) grants +0.2 to one base stat. Order is a back-and-forth sweep over 10 stats:
    levels 1-10 go D,HR,C,CR,Elec+,Elec-,Burn+,Burn-,Refl+,Refl-; levels 11-20 go back Refl-,...,D; repeats every 20.
  * Reaching a multiple of 20 raises the tech's signature stat by `step` points (1 or 2).
solve(n, w) is an exact multiple-choice knapsack (DP) over the 11 techs for budget n.
Techs are listed in the in-game screen order (2026-12-14): SkyEagle first. Plume (HD +2) and Mirage Realm (SE +2, same as Timesand) were added later.
"""
import random
import sys
import numpy as np

BUCKETS = [5, 10, 25, 60, 200, 500, 1200, 3000, 8000]
BASE = ["D", "HR", "C", "CR", "Elec+", "Elec-", "Burn+", "Burn-", "Refl+", "Refl-"]
SIGS = ["FDI", "FDD", "SE", "SD", "HE", "HD"]
# (name, signature stat, points per 20 levels, current level) -- current levels as of 2026-12-14
TECHS = [("SkyEagle", "FDI", 1, 120), ("Source Essence", "FDD", 1, 120), ("Biochemical", "FDI", 1, 140),
         ("Plume", "HD", 2, 120), ("Mirage Realm", "SE", 2, 1), ("Crystal Prism", "FDD", 1, 120),
         ("Timesand", "SE", 2, 120), ("Bionic", "SD", 2, 120), ("Eternal Pivot", "FDD", 1, 120),
         ("Star Orbit", "HE", 2, 120), ("Hive", "HD", 2, 120)]
# Weights = points of Chillosaurus's average signed MoV per +1 stat point, measured in WFSIM (19 Oct 2026):
# +10 on each stat vs six opponent archetypes (crit, dodge, heal, anti-heal, Higsy, mirror) tilted from the 130M+ population;
# FDI/SD/HD measured as attacker, FDD/SE/HE as defender, averaged 50/50. Base stats showed ~0 effect vs a mirror (tie-break only).
DEFAULT_W = {"FDI": 0.180, "FDD": 0.219, "SE": 0.076, "SD": 0.048, "HE": 0.106, "HD": 0.075, **{b: 0.003 for b in BASE}}
# Real-fight weights (20 Oct 2026): 70% KO-fight measurements (Shango vs BabyTuna both roles, PureLazy attacker; +10 per stat,
# 30 fights each, seed 141026) + 30% timeout measurements (DEFAULT_W). In KO fights every stat is worth ~3x its timeout value;
# order FDI ~ FDD > SE > HD > SD > HE. Base stats are threshold stats (see Supertech_KO_Regime_Findings): ~0 unless near a foe's counter-stat.
REAL_W = {"FDI": 0.497, "FDD": 0.493, "SE": 0.224, "SD": 0.164, "HE": 0.152, "HD": 0.204, **{b: 0.003 for b in BASE}}
RUBRIC_W = {"FDI": 0.453, "FDD": 0.886, "SE": 0.284, "SD": 0.170, "HE": 0.349, "HD": 0.367, **{b: 0.003 for b in BASE}}


def cost_from(L):
    return BUCKETS[L // 20]


def gain_idx(L):
    k = (L - 1) % 20
    return k if k < 10 else 19 - k


PREFIX = [0]
for _L in range(180):
    PREFIX.append(PREFIX[-1] + cost_from(_L))


def cum_row(L):
    row = [0.0] * 10
    for l in range(1, L + 1):
        row[gain_idx(l)] += 0.2
    return [round(x, 1) for x in row]


def tech_values(sig, step, cur, w):
    v = [0.0] * 181
    for L in range(cur + 1, 181):
        v[L] = v[L - 1] + 0.2 * w[BASE[gain_idx(L)]] + (w[sig] * step if L % 20 == 0 else 0.0)
    return v


def solve(n, w=None, techs=TECHS, tier_only=False):
    w = w or DEFAULT_W
    B = n // 5
    dp = np.zeros(B + 1)
    choices = []
    for name, sig, step, cur in techs:
        v = tech_values(sig, step, cur, w)
        nd = dp.copy()
        ch = np.full(B + 1, cur, dtype=np.int16)
        for L in range(cur + 1, 181):
            if tier_only and L % 20:
                continue
            c = (PREFIX[L] - PREFIX[cur]) // 5
            if c > B:
                break
            cand = dp[:B + 1 - c] + v[L]
            sl = nd[c:]
            m = cand > sl
            sl[m] = cand[m]
            ch[c:][m] = L
        dp = nd
        choices.append(ch)
    b = B
    levels = []
    for i in reversed(range(len(techs))):
        L = int(choices[i][b])
        levels.append(L)
        b -= (PREFIX[L] - PREFIX[techs[i][3]]) // 5
    levels.reverse()
    return levels, float(dp[B])


def plan_cost(levels, techs=TECHS):
    return sum(PREFIX[L] - PREFIX[t[3]] for L, t in zip(levels, techs))


def plan_value(levels, w=None, techs=TECHS):
    w = w or DEFAULT_W
    return sum(tech_values(t[1], t[2], t[3], w)[L] for L, t in zip(levels, techs))


def stat_gains(levels, techs=TECHS):
    g = {s: 0.0 for s in SIGS + BASE}
    for L, (name, sig, step, cur) in zip(levels, techs):
        g[sig] += step * (L // 20 - cur // 20)
        for l in range(cur + 1, L + 1):
            g[BASE[gain_idx(l)]] += 0.2
    return {k: round(v, 1) for k, v in g.items() if v}


def brute(n, w, techs=TECHS):
    opts = []
    for name, sig, step, cur in techs:
        v = tech_values(sig, step, cur, w)
        o = []
        for L in range(cur, 181):
            c = PREFIX[L] - PREFIX[cur]
            if c > n:
                break
            o.append((c, v[L]))
        opts.append(o)
    best = [0.0]

    def rec(i, rem, val):
        if i == len(opts):
            if val > best[0]:
                best[0] = val
            return
        for c, v in opts[i]:
            if c <= rem:
                rec(i + 1, rem - c, val + v)
    rec(0, n, 0.0)
    return best[0]


def selftest():
    # 1. ladder vs rows read from the data file
    assert PREFIX[180] == 260000
    assert sum(PREFIX[180] - PREFIX[t[3]] for t in TECHS) == 2675995
    known = {11: [0.2] * 9 + [0.4], 12: [0.2] * 8 + [0.4, 0.4], 19: [0.2] + [0.4] * 9, 20: [0.4] * 10,
             21: [0.6] + [0.4] * 9, 100: [2.0] * 10, 101: [2.2] + [2.0] * 9, 139: [2.6] + [2.8] * 9,
             160: [3.2] * 10, 175: [3.4] * 5 + [3.6] * 5, 180: [3.6] * 10}
    for L, row in known.items():
        assert cum_row(L) == row, (L, cum_row(L), row)
    names = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 9: 8, 10: 9, 11: 9, 12: 8, 13: 7, 14: 6, 15: 5, 16: 4,
             17: 3, 18: 2, 19: 1, 20: 0, 21: 0, 22: 1, 100: 0, 101: 0, 150: 9, 158: 2, 175: 5, 180: 0}
    for L, i in names.items():
        assert gain_idx(L) == i, (L, gain_idx(L), i)
    print("ladder OK (costs, order, totals match data file rows)")
    # 2. DP vs brute force
    rnd = random.Random(7)
    cases = [(1000, DEFAULT_W), (3000, DEFAULT_W)]
    for _ in range(3):
        cases.append((rnd.choice([1500, 2500, 3000]), {k: rnd.random() for k in DEFAULT_W}))
    for n, w in cases:
        lv, val = solve(n, w)
        assert plan_cost(lv) <= n, "over budget"
        assert abs(plan_value(lv, w) - val) < 1e-9, "backtrack mismatch"
        bf = brute(n, w)
        assert abs(bf - val) < 1e-9, (n, bf, val)
    print(f"DP == brute force on {len(cases)} cases (n up to 3000, incl. 3 random weight sets)")
    # 3. monotone in n, within budget
    last = -1
    for n in range(0, 60001, 2500):
        lv, val = solve(n)
        assert plan_cost(lv) <= n and val >= last - 1e-12
        last = val
    print("monotone in n, never over budget")


if __name__ == "__main__":
    selftest()
    if len(sys.argv) > 1:
        for n in map(int, sys.argv[1:]):
            lv, val = solve(n)
            print(n, dict(zip([t[0] for t in TECHS], lv)), "cost", plan_cost(lv), "value", round(val, 3),
                  stat_gains(lv))
