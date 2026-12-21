#!/usr/bin/env python3
"""Recompute the reported counts, rates and paired tests from the frozen tables.

Usage: python reproduce.py            (needs Python 3.9+ and NumPy)
Reads data/*.csv only. Compares against expected/analysis.json and exits non-zero
on any mismatch. No model, network or database access.
"""
import csv, json, sys
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
from statistics_lib import holm, mcnemar_exact, nested_difference, paired_difference

HERE = Path(__file__).resolve().parent
SEED, DRAWS = 20261112, 2000
FULL = ['qwen3-4b-thinking', 'qwen3-30b-a3b-thinking', 'qwen3.5-4b-thinking', 'qwen3.5-35b-a3b-thinking',
        'qwen3.5-122b-a10b-thinking', 'gpt-oss-120b-high', 'gpt-6.1-sol-high', 'gpt-6.1-terra-high',
        'gpt-6-luna-high', 'gemini-4-argon-medium']
API = ['gpt-6.1-sol-high', 'gpt-6.1-terra-high', 'gpt-6-luna-high', 'gemini-4-argon-medium']


def tau(x, y):
    c = d = 0
    for i in range(len(x)):
        for j in range(i + 1, len(x)):
            s = (x[i] - x[j]) * (y[i] - y[j]); c += s > 0; d += s < 0
    return (c - d) / (len(x) * (len(x) - 1) / 2)


def main():
    disp = {r['task_id']: r for r in csv.DictReader((HERE / 'data/dispositions.csv').open())}
    rows = list(csv.DictReader((HERE / 'data/outcomes.csv').open()))
    P = {}
    for r in rows: P.setdefault(r['model'], {})[r['task_id']] = r['passed'] == 'True'
    ids = sorted(disp); assert len(ids) == 649 and all(set(P[m]) == set(ids) for m in FULL)
    approved = {t for t in ids if disp[t]['status'] == 'retained'}; appr = np.array([t in approved for t in ids])
    exp = json.loads((HERE / 'expected/analysis.json').read_text()); bad = []

    def check(name, got, want, tol=1e-9):
        ok = abs(got - want) <= tol if isinstance(got, float) else got == want
        if not ok: bad.append((name, got, want))

    print(f"{'configuration':28s} public  approved  delta_pp [95% CI]        not-approved passes")
    for i, m in enumerate(FULL):
        pub = sum(P[m].values()); app = sum(P[m][t] for t in approved)
        d = nested_difference([int(P[m][t]) for t in ids], list(appr), DRAWS, SEED + i)
        e = exp['scores'][m]
        check(m + ' public', pub, e['public']['passed']); check(m + ' approved', app, e['approved']['passed'])
        check(m + ' delta', d['difference'], e['approved_minus_public']['difference'])
        check(m + ' ci', d['ci95'][0], e['approved_minus_public']['ci95'][0])
        print(f"{m:28s} {pub:4d}/649 {app:4d}/475 {100*d['difference']:6.2f} [{100*d['ci95'][0]:.2f}, {100*d['ci95'][1]:.2f}]   {pub-app}")

    def summarize(s):
        k = [sum(P[m][t] for m in FULL) for t in s]
        return len(s), int(sum(k)), 10 * len(s), sum(v > 0 for v in k)
    print('\ndisposition group: tasks, passes/attempts, tasks passed by >=1')
    groups = {'retained': approved, 'screening_hold': {t for t in ids if disp[t]['status'] == 'screening_hold'},
              'review_or_unresolved': {t for t in ids if disp[t]['status'] in ('review_excluded', 'unresolved')},
              'public': set(ids)}
    for g, s in groups.items(): print(f'  {g:24s}', summarize(s))
    # Sensitivity analysis in Section VI. Keep every SQL verdict fixed.
    extra = {t for t in groups['review_or_unresolved']
             if disp[t]['confidence'] in ('precautionary', 'unspecified')}
    expanded = approved | extra
    check('added tasks', len(extra), 98)
    check('expanded passes', summarize(expanded)[1], 1344)

    def ranking(tasks):
        return sorted(FULL, key=lambda model: sum(P[model][t] for t in tasks), reverse=True)

    check('expanded task ranking', ranking(expanded), ranking(approved))
    for label, cohort in [('retained', approved), ('expanded', expanded)]:
        n, passes, attempts, _ = summarize(cohort)
        print(f'{label} sensitivity: {n} tasks, {passes}/{attempts} passes ({100*passes/attempts:.2f}%)')

    for key, col in [('reason', 'reason'), ('confidence', 'confidence')]:
        for v in sorted({disp[t][col] for t in groups['review_or_unresolved']}):
            print(f'  {key}={v or "unspecified":20s}', summarize({t for t in groups['review_or_unresolved'] if disp[t][col] == v}))
    for f in sorted({c for t in ids for c in disp[t]['screening_flags'].split(';') if c}):
        print(f'  flag={f:48s}', summarize({t for t in ids if f in disp[t]['screening_flags'].split(';')}))
    e = exp['dispositions']
    for g, k in [('retained', 'approved'), ('screening_hold', 'screening_hold'), ('review_or_unresolved', 'review'), ('public', 'public')]:
        n, p, a, s1 = summarize(groups[g]); check(g + ' passes', p, e[k]['passes']); check(g + ' any', s1, e[k]['solved_by_any'])

    def family(names, cohort, key):
        out = []; cohort = sorted(cohort)
        for a, b in combinations(names, 2):
            av = [int(P[a][t]) for t in cohort]; bv = [int(P[b][t]) for t in cohort]
            ao = sum(x and not y for x, y in zip(av, bv)); bo = sum(y and not x for x, y in zip(av, bv))
            out.append({'a': a, 'b': b, 'a_only': ao, 'b_only': bo, 'paired': paired_difference(av, bv, DRAWS, SEED),
                        'p': mcnemar_exact(ao, bo)})
        for r, adj in zip(out, holm([r['p'] for r in out])): r['holm'] = adj
        for r, w in zip(out, exp[key]):
            check(f"{key} {r['a']} {r['b']} cells", (r['a_only'], r['b_only']), (w['a_only'], w['b_only']))
            check(f"{key} {r['a']} {r['b']} holm", float(r['holm']), float(w['holm_p']), 1e-12)
            check(f"{key} {r['a']} {r['b']} ci", r['paired']['ci95'][0], w['paired']['ci95'][0])
        return out
    pa = family(FULL, approved, 'pairs_approved_45')
    print(f"\n45 pairs on retained originals: {sum(r['holm'] >= .05 for r in pa)} not separated after Holm adjustment")
    for r in pa:
        c = r['paired']
        print(f"  {r['a']:28s} {r['b']:28s} {r['a_only']:4d} {r['b_only']:4d} {100*c['difference']:+7.2f} "
              f"[{100*c['ci95'][0]:+.2f}, {100*c['ci95'][1]:+.2f}] holm={r['holm']:.3g}")

    A = np.array([[P[m][t] for m in FULL] for t in ids], float); rng = np.random.default_rng(SEED); same = top = 0; taus = []
    for _ in range(DRAWS):
        idx = rng.integers(0, len(ids), len(ids)); a = A[idx]; p = a.mean(0); q = a[appr[idx]].mean(0)
        taus.append(tau(p, q)); top += int(p.argmax() == q.argmax())
        same += int((np.argsort(-p, kind='stable') == np.argsort(-q, kind='stable')).all())
    check('identical order share', same / DRAWS, exp['ordering']['identical_order_share'])
    print(f"\nordering: observed tau={tau(A.mean(0), A[appr].mean(0)):.2f}; identical in {100*same/DRAWS:.1f}% of draws; "
          f"same top in {100*top/DRAWS:.1f}%; mean tau={np.mean(taus):.3f}")

    f = o = 0
    for r in rows:
        if r['model'] in FULL and r['task_id'] in approved and r['passed'] != 'True' and int(r['verifiers_recorded']) > 0:
            f += 1; o += int(r['verifiers_recorded']) - int(r['verifiers_passed']) == 1
    check('single-assertion failures', o, exp['near_miss']['approved']['fail_exactly_one'])
    print(f'single-assertion failures on retained originals: {o}/{f} = {100*o/f:.1f}%')
    for m in API:
        c = sum(float(r['cost_usd']) for r in rows if r['model'] == m); n = sum(r['model'] == m for r in rows)
        print(f'estimated usage {m:24s} ${c:7.2f} over {n} tasks')
    # Exact decomposition of approved-minus-public by exclusion category, and the type-coerced regrade.
    cor = json.loads((HERE / 'expected/corrections.json').read_text())
    cat = lambda t: ('screening_hold' if disp[t]['status'] == 'screening_hold' else
                     {'confirmed_defect': 'review_confirmed', 'precautionary': 'review_precautionary'}.get(disp[t]['confidence'], 'review_not_stated'))
    cats = {}
    for t in ids:
        if t not in approved: cats.setdefault(cat(t), set()).add(t)
    print('\nscore-change decomposition, mean contribution in pp (original verdicts)')
    for c, s_ in sorted(cats.items()):
        parts = [len(s_) / 649 * (sum(P[m][t] for t in approved) / 475 - sum(P[m][t] for t in s_) / len(s_)) for m in FULL]
        check('decomposition ' + c, 100 * sum(parts) / 10, cor['mean_contribution_pp_original'][c], 1e-9)
        print(f'  {c:22s} {len(s_):3d} tasks  {100*sum(parts)/10:.2f}  [{100*min(parts):.2f}, {100*max(parts):.2f}]')
    reg = list(csv.DictReader((HERE / 'data/numeric_regrade.csv').open()))
    flips = sum(r['original_passed'] == 'False' and r['coerced_passed'] == 'True' for r in reg)
    check('type-coerced fail->pass', flips, cor['numeric_regrade']['transitions']['FAIL->PASS'])
    print(f'type-coerced regrade on numeric-string tasks: {flips}/{len(reg)} attempts change fail->pass')
    if bad:
        print('\nMISMATCHES:', *bad, sep='\n  '); sys.exit(1)
    print('\nAll recomputed values match expected/analysis.json.')


if __name__ == '__main__':
    main()
