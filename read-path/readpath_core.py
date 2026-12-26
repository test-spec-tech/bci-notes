"""Closed-form pieces of the read path: data, episodes, noise whitening, encoder, episodic traces, metrics.

Model of one trial t showing image j (voxels already noise-whitened and projected to K signal axes):
    z_t = B f_j + u_j + e_t,   u_j ~ N(0, S_u)  (item response the encoder misses),   e_t ~ N(0, s2 I)
Given n_j earlier presentations of j with mean zbar_j, the stored key of item j is the posterior mean
    k_j = B f_j + G_n (zbar_j - B f_j),  G_n = S_u (S_u + s2/n I)^-1,   predictive cov  P_n = S_u - G_n S_u + s2 I
so log p(z_t | item j) is a scaled dot-product attention logit  <z_t, P^-1 k_j> - 0.5 <k_j, P^-1 k_j>.
NEW is the same likelihood with the item integrated out. Nothing here looks at test labels.
"""
import os, numpy as np, torch
torch.set_num_threads(int(os.environ.get("NB_THREADS", "2")))
BANK = 64; NEW_I, ABS_I = BANK, BANK + 1; ABS_PEN = 0.3

# ---------------------------------------------------------------- data
def load_trials(C, full=False):
    d = np.load(os.path.join(C, "trials_full.npz" if full else "trials.npz")); u = np.load(os.path.join(C, "uimg.npy"))
    t = {k: d[k] for k in d.files}; t["row"] = t["Bs"][:, 5].astype(int); t["iid"] = np.searchsorted(u, t["img"]); assert (u[t["iid"]] == t["img"]).all(); return t

def load_betas(C, rows):
    import h5py
    b = h5py.File(os.path.join(C, "betas.h5"), "r")["betas"][()]; return torch.from_numpy(b[rows])

def zscore(X, tr):
    mu = X[tr].mean(0); sd = X[tr].std(0) + 1e-6; X -= mu; X /= sd; return X

# ---------------------------------------------------------------- episodes (identical sampling to v3 nsd_readpath.make_episodes)
def balanced(ix, old, seed):
    r = np.random.default_rng(seed); n = ix[~old[ix]]; o = ix[old[ix]]; return np.sort(np.r_[n, r.choice(o, len(n), replace=False)])

def make_episodes(iid, old, trial_idx, seed, lure_self=False):
    """Bank = (true item if old) + random images seen earlier. Returns bank of ITEM ids and target slot (NEW_I if new).
    lure_self=True is the memory-only control: a NEW trial's bank also contains its own image, so perceptual matching cannot reveal NEW."""
    rng = np.random.default_rng(seed); first = {}
    for i, x in enumerate(iid): first.setdefault(x, i)
    # v3 iterates 73k image ids; iid is the rank of the image id, so ordering by first presentation is the same
    pi = np.array(sorted(first, key=first.get)); pf = np.array([first[x] for x in pi]); bank = np.zeros((len(trial_idx), BANK), int); y = np.zeros(len(trial_idx), int)
    for k, t in enumerate(trial_idx):
        av = pi[pf < t]; av = av[av != iid[t]]; inside = old[t] or lure_self
        pick = list(rng.choice(av, BANK - 1 if inside else BANK, replace=False))
        if inside: pos = int(rng.integers(0, BANK)); pick.insert(pos, iid[t]); y[k] = pos if old[t] else NEW_I
        else: y[k] = NEW_I
        bank[k] = pick
    return bank, y

# ---------------------------------------------------------------- whitening + signal axes
def noise_whitener(X, iid, tr, rho):
    """Cholesky factor of the shrunk within-image (repeat-to-repeat) covariance, from training trials only."""
    ids, inv, cnt = np.unique(iid[tr], return_inverse=True, return_counts=True); Xt = X[tr]
    M = torch.zeros(len(ids), X.shape[1]).index_add_(0, torch.from_numpy(inv), Xt) / torch.from_numpy(cnt)[:, None].float()
    keep = np.where(cnt[inv] > 1)[0]; R = Xt[keep] - M[torch.from_numpy(inv[keep])]; dof = len(keep) - (cnt > 1).sum()
    S = R.T @ R / dof; d = S.diagonal().clone(); S *= (1 - rho); S.diagonal().add_(rho * d + 1e-4); return torch.linalg.cholesky(S)

def whiten(X, L, bs=5000):
    return torch.cat([torch.linalg.solve_triangular(L, X[i:i + bs].T, upper=False).T for i in range(0, len(X), bs)])

def signal_axes(Xw, iid, tr, K):
    """Top-K principal axes of the whitened item means (training images)."""
    ids, inv, cnt = np.unique(iid[tr], return_inverse=True, return_counts=True)
    M = torch.zeros(len(ids), Xw.shape[1]).index_add_(0, torch.from_numpy(inv), Xw[tr]) / torch.from_numpy(cnt)[:, None].float().sqrt()
    G = M @ M.T; w, V = torch.linalg.eigh(G); w, V = w.flip(0)[:K], V.flip(1)[:, :K]; return (M.T @ V) / w.sqrt()

# ---------------------------------------------------------------- encoder (features -> z), ridge with image-grouped cross-fitting
def ridge_fit(F, Z, lam):
    G = F.T @ F; G.diagonal().add_(lam); return torch.linalg.solve(G, F.T @ Z)

def item_folds(n_items, k, seed=0): return np.random.default_rng(seed).permutation(n_items) % k

def item_stats(Z, iid, trials, n_items):
    s = torch.zeros(n_items, Z.shape[1]).index_add_(0, torch.from_numpy(iid[trials]), Z[trials]); n = torch.bincount(torch.from_numpy(iid[trials]), minlength=n_items).float(); return s, n

# ---------------------------------------------------------------- metrics
def logsoftmax(a, ax=1): a = a - a.max(ax, keepdims=True); return a - np.log(np.exp(a).sum(ax, keepdims=True))
def topk(s, y, k): return (np.argsort(-s, 1)[:, :k] == y[:, None]).any(1)
def policy(P, pen=ABS_PEN):
    a = P.argmax(1); return np.where(P.max(1) < (1 - pen) / 2, ABS_I, a)
def rewards(act, y): return np.where(act == ABS_I, -ABS_PEN, np.where(act == y, 1., -1.))
def boot(x, B=4000, seed=0):
    r = np.random.default_rng(seed); n = len(x); m = np.array([x[r.integers(0, n, n)].mean() for _ in range(B)]); return float(np.mean(x)), float(np.quantile(m, .025)), float(np.quantile(m, .975))
