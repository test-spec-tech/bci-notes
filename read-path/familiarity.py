"""Memory-only signal: can old vs new be read from nsdgeneral once the picture itself is explained away?

The image response is removed first (cross-fitted encoder prediction), so what is left is state/recognition signal, not picture content.
Labels: objective old/new, and the subject's own 'old' response. Everything is fitted on sessions 1-28, tuned on 29-33, scored on 34-40.
"""
import os, sys, json, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import readpath_core as rc
from sklearn.metrics import roc_auc_score as auc
C = os.environ["NB_DATA_DIR"]

def main():
    T = rc.load_trials(C); iid, old, ses, lag = T["iid"], T["old"], T["ses"], T["lag"]; tr, va, te = np.where(ses <= 28)[0], np.where((ses >= 29) & (ses <= 33))[0], np.where(ses >= 34)[0]
    X = rc.zscore(rc.load_betas(C, T["row"]), tr); F = torch.from_numpy(np.load(C + "/F5.npy")); said = np.where(T["Bs"][:, 8] < 0, -1, np.where(T["Bs"][:, 8] == 1, old, ~old)).astype(int)
    # cross-fitted removal of the picture response
    fold = rc.item_folds(int(iid.max()) + 1, 5); Ft = F[iid[tr]]; G = Ft.T @ Ft; A = Ft.T @ X[tr]; R = X.clone(); f = fold[iid[tr]]
    for k in range(5): h = np.where(f == k)[0]; Gk = G - Ft[h].T @ Ft[h]; Gk.diagonal().add_(100.); R[tr[h]] -= Ft[h] @ torch.linalg.solve(Gk, A - Ft[h].T @ X[tr[h]])
    G.diagonal().add_(100.); B = torch.linalg.solve(G, A); ev = np.r_[va, te]; R[ev] -= F[iid[ev]] @ B; del A, B, G
    out = {}
    # remove slow session-level drift using only that session's own trials seen so far (causal running mean), so session/time cannot stand in for 'old'
    def causal(Y):
        Z = Y.clone()
        for s in np.unique(ses): ix = np.where(ses == s)[0]; c = torch.cumsum(Y[ix], 0); n = torch.arange(1, len(ix) + 1)[:, None]; Z[ix[1:]] = Y[ix[1:]] - c[:-1] / n[:-1] * (n[:-1] / (n[:-1] + 20.))
        return Z
    for name, Y in dict(raw=X, picture_removed=R, picture_removed_detrended=causal(R)).items():
        K = Y[tr] @ Y[tr].T; w, V = torch.linalg.eigh(K)
        for lab, t, ok in [("objective_old", np.where(old, 1., -1.), np.ones(len(old), bool)), ("subject_said_old", np.where(said == 1, 1., -1.), said >= 0)]:
            yt = torch.from_numpy(t[tr].astype(np.float32)); m = torch.from_numpy(ok[tr].astype(np.float32)); yt = (yt - (yt * m).sum() / m.sum()) * m; best = (-1,)
            for lam in (1e4, 1e5, 3e5, 1e6, 3e6, 1e7):
                b = Y[tr].T @ (V @ ((V.T @ yt) / (w + lam))); pv = (Y[va] @ b).numpy(); a = auc(t[va][ok[va]] > 0, pv[ok[va]])
                if a > best[0]: best = (a, lam, b)
            p = (Y[te] @ best[2]).numpy(); o = ok[te]; within = [auc(t[te][(ses[te] == s) & o] > 0, p[(ses[te] == s) & o]) for s in range(34, 41)]
            d = dict(val_auc=float(best[0]), lam=best[1], test_auc=float(auc(t[te][o] > 0, p[o])), test_auc_within_session=float(np.mean(within)))
            if lab == "objective_old":
                L = lag[te]; n = ~old[te]; q = [1, 50, 750, 7500, 40000]; d["by_lag"] = {f"{q[i]}-{q[i+1]-1}": float(auc(np.r_[np.ones(((L >= q[i]) & (L < q[i + 1])).sum()), np.zeros(n.sum())], np.r_[p[(L >= q[i]) & (L < q[i + 1])], p[n]])) for i in range(4)}
                s_ = said[te]; d["hit_vs_correct_rejection"] = float(auc(np.r_[np.ones(((s_ == 1) & ~n).sum()), np.zeros(((s_ == 0) & n).sum())], np.r_[p[(s_ == 1) & ~n], p[(s_ == 0) & n]])); d["miss_vs_correct_rejection"] = float(auc(np.r_[np.ones(((s_ == 0) & ~n).sum()), np.zeros(((s_ == 0) & n).sum())], np.r_[p[(s_ == 0) & ~n], p[(s_ == 0) & n]]))
                np.save(f"{C}/fam_{name}.npy", (Y @ best[2]).numpy())
            out[f"{name}/{lab}"] = d; print(name, lab, json.dumps(d), flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "familiarity_results.json"), "w"), indent=1)

if __name__ == "__main__": main()
