"""Read path, end to end (NSD subject 1).

  python run_readpath.py prepare                         whitening, encoder, cross-fitted Bayes logits
  python run_readpath.py train --name tf_s0 --arch transformer --seed 0
  python run_readpath.py evaluate --nets tf_s0,tf_s1     choose fusion weights on val, score test once
Needs NB_DATA_DIR with the files made by fetch_data.py and extract_features.py.
"""
import os, sys, json, time, argparse, gc, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import readpath_core as rc, traceformer as tf
C = os.environ["NB_DATA_DIR"]; OUT = os.path.dirname(os.path.abspath(__file__)); DIMS = [1500, 800, 800, 800, 800]; FEATS = ["gabor", "dinoB_l3", "dinoB_l6", "dinoB_l9", "dinoB_l12"]
LAM, RHO, KB, TAU, KQ = 100., .5, 1500, 4., 2500           # all chosen on validation sessions (KB, RHO not tuned)

def setup():
    T = rc.load_trials(C); ses = T["ses"]; tr, va, te = np.where(ses <= 28)[0], np.where((ses >= 29) & (ses <= 33))[0], np.where(ses >= 34)[0]; n = len(np.load(C + "/uimg.npy")); first = np.full(n, 10 ** 9)
    for i in range(len(ses) - 1, -1, -1): first[T["iid"][i]] = i
    return T, T["iid"], T["old"], tr, va, te, n, first

def pcs(A, trn, k, seed=0):
    """Standardise and reduce one feature block; statistics come from training images only."""
    A = torch.from_numpy(np.asarray(A, np.float32)); m, s = A[trn].mean(0), A[trn].std(0) + 1e-3; A = (A - m) / s
    if A.shape[1] > k:
        g = torch.Generator().manual_seed(seed); Q = torch.linalg.qr(A[trn].T @ (A[trn] @ torch.randn(A.shape[1], k + 50, generator=g)))[0]; Q = torch.linalg.qr(A[trn].T @ (A[trn] @ Q))[0]; vh = torch.linalg.svd(A[trn] @ Q, full_matrices=False)[2]; A = A @ (Q @ vh.T[:, :k])
    return A / A[trn].pow(2).sum(1).mean().sqrt()

def prepare(a):
    T, iid, old, tr, va, te, n, first = setup(); t0 = time.time(); say = lambda *x: print(*x, round(time.time() - t0), "s", flush=True); tri = np.unique(iid[tr])
    F = torch.cat([pcs(np.load(f"{C}/feats/{f}.npy"), tri, k) for f, k in zip(FEATS, DIMS)], 1); np.save(C + "/F5.npy", F.numpy()); say("features", tuple(F.shape))
    X = rc.zscore(rc.load_betas(C, T["row"]), tr); L = rc.noise_whitener(X, iid, tr, RHO); say("noise covariance")
    for i in range(0, len(X), 2500): X[i:i + 2500] = torch.linalg.solve_triangular(L, X[i:i + 2500].T, upper=False).T
    del L; gc.collect(); np.save(C + "/Z_r0.5.npy", (X @ rc.signal_axes(X, iid, tr, 3000)).numpy()); say("whitened, signal axes")
    Ft = F[iid[tr]]; G = Ft.T @ Ft; A = sum(Ft[i:i + 3000].T @ X[tr[i:i + 3000]] for i in range(0, len(tr), 3000)); H = G.clone(); H.diagonal().add_(LAM); B = torch.linalg.solve(H, A)
    P = torch.linalg.cholesky(G / len(tr) + 1e-9 * torch.eye(len(G))).T @ B; w, V = torch.linalg.eigh(P @ P.T); U = P.T @ V.flip(1)[:, :KB]; U = U / U.norm(dim=0); torch.save(dict(Zq5=X @ U, key5=F @ (B @ U)), C + "/bayes_v3split.pt"); say("Bayes head")
    fold = rc.item_folds(n, 5)[iid[tr]]; BL = np.zeros((len(tr), n), np.float16); hit = []
    for k in range(5):
        h = np.where(fold == k)[0]; Fh, Xh = Ft[h], X[tr[h]]; Gk = G - Fh.T @ Fh; Gk.diagonal().add_(LAM); Bk = torch.linalg.solve(Gk, A - Fh.T @ Xh); lg = ((Xh @ Bk.T) @ F.T - .5 * ((F @ (Bk @ Bk.T)) * F).sum(1)) / TAU
        hit.append(float((lg.argmax(1).numpy() == iid[tr[h]]).mean())); BL[h] = (lg - lg.max(1, keepdim=True).values).clamp(min=-60).numpy(); say(f"fold {k}: held-out-image top-1 of {n}: {hit[-1]:.4f}")
    np.save(C + "/base_logits_cf.npy", BL); json.dump(hit, open(C + "/cv_top1.json", "w"))

def tensors(tr):
    Z = torch.from_numpy(np.load(C + "/Z_r0.5.npy", mmap_mode="r")[:, :KQ].copy()); Z /= Z[tr].std(0).mean(); F = torch.from_numpy(np.load(C + "/F5.npy")); return Z, torch.cat([b * k ** .5 for b, k in zip(F.split(DIMS, 1), DIMS)], 1)

def gallery_logits(b, rows):                                  # Bayes head over the whole gallery
    s = (b["Zq5"][rows] @ b["key5"].T - .5 * (b["key5"] ** 2).sum(1)) / TAU; return s - s.max(1, keepdim=True).values
def full(s, rows, iid, first):
    s = s.clone(); s[~(torch.from_numpy(first)[None] <= torch.from_numpy(rows)[:, None])] = -1e9; y = torch.from_numpy(iid[rows])[:, None]; return (s.argmax(1) == y[:, 0]).numpy(), (torch.logsumexp(s, 1) - s.gather(1, y)[:, 0]).numpy()

def build(arch, din): return tf.TraceFormer(KQ, DIMS, arch=arch, din=din)
def train(a):
    T, iid, old, tr, va, te, n, first = setup(); Z, F = tensors(tr); BL = np.load(C + "/base_logits_cf.npy", mmap_mode="r"); pos = np.full(len(iid), -1); pos[tr] = np.arange(len(tr)); b = torch.load(C + "/bayes_v3split.pt"); bv = gallery_logits(b, va); del b
    base = (lambda r, it: torch.from_numpy(np.asarray(BL[pos[r]])[:, it].astype(np.float32))) if a.base else None
    Zn = Z.clone() if a.noise == 0 else Z
    def val(net):
        q, k = tf.encode(net, Z[va], F); s = float(net.t.detach().exp()) * (q @ k.T); h, l = full(s, va, iid, first); h2, l2 = full(s + bv, va, iid, first); return dict(alone=(round(float(h.mean()), 4), round(float(l.mean()), 3)), fused=(round(float(h2.mean()), 4), round(float(l2.mean()), 4)))
    torch.manual_seed(a.seed); net = build(a.arch, a.din); print(a.name, a.arch, "params", round(sum(p.numel() for p in net.parameters()) / 1e6, 1), "M", flush=True)
    net.q.register_forward_pre_hook(lambda m, x: (x[0] + a.noise * torch.randn_like(x[0]),) if m.training and a.noise else None)
    h = tf.train(net, Z, F, iid, tr, base, steps=a.steps, seed=a.seed, val=val, every=a.every, wd=a.wd, log=lambda s: print(s, flush=True))
    torch.save(dict(sd=net.state_dict(), arch=a.arch, din=a.din, args=vars(a), hist=h), f"{C}/net_{a.name}.pt")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("stage"); p.add_argument("--name", default="tf_s0"); p.add_argument("--arch", default="transformer"); p.add_argument("--seed", type=int, default=0); p.add_argument("--steps", type=int, default=500); p.add_argument("--every", type=int, default=100)
    p.add_argument("--din", type=float, default=.3); p.add_argument("--noise", type=float, default=0.); p.add_argument("--wd", type=float, default=.05); p.add_argument("--base", type=int, default=1); a = p.parse_args()
    dict(prepare=prepare, train=train)[a.stage](a)
