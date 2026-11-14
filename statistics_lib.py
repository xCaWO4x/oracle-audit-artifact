"""Task-level uncertainty. Never bootstrap individual verifier checks."""
import math

import numpy as np


def interval(samples):
    if not len(samples):
        return None
    return [float(x) for x in np.quantile(samples, [.025, .975])]


def bootstrap_mean(values, draws=2000, seed=20261104):
    if not values:
        return None
    rng = np.random.default_rng(seed)
    a = np.asarray(values, dtype=float)
    return interval([float(rng.choice(a, len(a), replace=True).mean()) for _ in range(draws)])


def paired_difference(a, b, draws=2000, seed=20261104, clusters=None):
    """A minus B; paired task IDs must be aligned by the caller.

    Cluster bootstrap samples root-cause clusters and retains task weighting.
    """
    if not a or len(a) != len(b):
        raise ValueError('Paired differences require nonempty aligned outcomes')
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    rng = np.random.default_rng(seed)
    if clusters is None:
        samples = [float(rng.choice(diff, len(diff), replace=True).mean()) for _ in range(draws)]
    else:
        if len(clusters) != len(diff):
            raise ValueError('One cluster is required for every task')
        names = sorted(set(clusters))
        groups = [diff[np.asarray(clusters) == name] for name in names]
        samples = [float(np.concatenate([groups[i] for i in rng.integers(len(groups), size=len(groups))]).mean())
                   for _ in range(draws)]
    return {'difference': float(diff.mean()), 'ci95': interval(samples)}


def nested_difference(public, verified_mask, draws=2000, seed=20261104):
    """Verified minus public, resampling the SAME public task IDs for both rates."""
    values = np.asarray(public, dtype=float)
    mask = np.asarray(verified_mask, dtype=bool)
    if not len(values) or len(mask) != len(values) or not mask.any():
        return None
    rng = np.random.default_rng(seed)
    samples = []
    for _ in range(draws):
        ix = rng.integers(len(values), size=len(values))
        v, m = values[ix], mask[ix]
        if m.any():
            samples.append(float(v[m].mean() - v.mean()))
    return {'difference': float(values[mask].mean() - values.mean()), 'ci95': interval(samples),
            'valid_bootstrap_draws': len(samples)}


def mcnemar_exact(a_only, b_only):
    """Two-sided exact binomial test on discordant single-attempt task outcomes."""
    n = a_only + b_only
    if not n:
        return 1.0
    k = min(a_only, b_only)
    # log-space avoids overflow/underflow for large n.
    terms = [math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1) - n * math.log(2)
             for j in range(k + 1)]
    largest = max(terms)
    return min(1.0, 2 * math.exp(largest) * sum(math.exp(v - largest) for v in terms))


def holm(pvalues):
    ordered = sorted(enumerate(pvalues), key=lambda item: item[1])
    out, previous = [0.0] * len(pvalues), 0.0
    for position, (i, value) in enumerate(ordered):
        previous = max(previous, min(1.0, value * (len(pvalues) - position)))
        out[i] = previous
    return out
