"""Linear IV with absorbed fixed effects and cluster-robust errors (one instrument, one regressor).

Method: partial out the fixed effects (alternating weighted demeaning) and the controls (Frisch-Waugh-Lovell),
then the just-identified 2SLS slope beta = (z'y)/(z'x). OLS is the same with z = x.
Errors: cluster-robust (CR1, factor G/(G-1) * (N-1)/(N-K)); two-way clustering by the Cameron, Gelbach and
Miller sum V1 + V2 - V12, each term with its own G/(G-1). The first-stage F with one instrument is the squared
clustered t statistic of the instrument in the first stage, which equals the Kleibergen-Paap F in this case.
K counts the controls, the regressor and the fixed-effect levels not nested in a cluster variable.
"""
import numpy as np
import pandas as pd


def drop_singletons(df, fe):
    """Drop rows whose level of any fixed effect appears once, repeated until none (reghdfe's default)."""
    while True:
        keep = np.ones(len(df), bool)
        for c in fe:
            keep &= df.groupby(c)[c].transform("size").to_numpy() > 1
        if keep.all():
            return df
        df = df[keep]


def demean(arr, groups, w, tol=1e-10, maxit=10000):
    """Weighted within transformation for one or more fixed effects (alternating projections)."""
    a = arr.astype(float).copy()
    if not groups:
        return a
    for _ in range(maxit):
        old = a.copy()
        for g in groups:
            sw = np.bincount(g, weights=w)
            for j in range(a.shape[1]):
                m = np.bincount(g, weights=w * a[:, j]) / sw
                a[:, j] -= m[g]
        if len(groups) == 1 or np.max(np.abs(a - old)) < tol:
            break
    return a


def _cluster_meat(scores, cl):
    codes = pd.factorize(cl)[0]
    s = np.bincount(codes, weights=scores)
    G = codes.max() + 1
    return (s ** 2).sum(), G


def _var(scores, denom, clusters, n, k):
    """Variance of a scalar slope with denominator denom and per-row scores."""
    if len(clusters) == 1:
        meat, G = _cluster_meat(scores, clusters[0])
        return meat * G / (G - 1) * (n - 1) / (n - k) / denom ** 2
    c1, c2 = clusters
    m1, G1 = _cluster_meat(scores, c1)
    m2, G2 = _cluster_meat(scores, c2)
    inter = pd.Series(c1).astype(str).to_numpy() + "|" + pd.Series(c2).astype(str).to_numpy()
    m12, G12 = _cluster_meat(scores, inter)
    adj = (n - 1) / (n - k)
    v = (m1 * G1 / (G1 - 1) + m2 * G2 / (G2 - 1) - m12 * G12 / (G12 - 1)) * adj / denom ** 2
    return v


def fit(df, y, x, z=None, controls=(), fe=(), cluster=("firm_id",), weight=None):
    """Return dict: coef, se, t, n, first-stage F (IV only). z=None gives OLS."""
    cols = [y, x] + ([z] if z else []) + list(controls)
    d = df.dropna(subset=cols + list(fe) + list(cluster) + ([weight] if weight else [])).copy()
    if len(fe) > 1:
        d = drop_singletons(d, list(fe))
    n = len(d)
    w = d[weight].to_numpy(float) if weight else np.ones(n)
    groups = [pd.factorize(d[c])[0] for c in fe]
    M = demean(d[cols].to_numpy(float), groups, w)
    sw = np.sqrt(w)
    M = M * sw[:, None]
    yv, xv = M[:, 0], M[:, 1]
    zv = M[:, 2] if z else xv
    C = M[:, (3 if z else 2):]
    if C.shape[1]:
        Q, _ = np.linalg.qr(C)
        res = lambda v: v - Q @ (Q.T @ v)
        yv, xv, zv = res(yv), res(xv), res(zv)
    beta = (zv @ yv) / (zv @ xv)
    e = yv - beta * xv
    nested = [c for c in fe if c in cluster]
    k = 1 + C.shape[1] + sum(d[c].nunique() for c in fe if c not in nested)
    cl = [d[c].to_numpy() for c in cluster]
    se = np.sqrt(_var(zv * e, zv @ xv, cl, n, k))
    out = {"coef": beta, "se": se, "t": beta / se, "n": n}
    if z:
        pi = (zv @ xv) / (zv @ zv)
        u = xv - pi * zv
        se_pi = np.sqrt(_var(zv * u, zv @ zv, cl, n, k))
        out["first_stage_F"] = (pi / se_pi) ** 2
    return out
