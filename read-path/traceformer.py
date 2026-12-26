"""TraceFormer: the read path as one cross-attention read over a gallery of remembered items.

  query   one fMRI trial -> noise-whitened signal axes -> brain tokens -> self-attention -> read queries
  keys    one gallery item -> one token per stimulus level (Gabor, DINOv2 3/6/9/12, CLIP) -> self-attention -> keys
  read    logit(item) = Bayes head + learned heads
          Bayes head  : <z, k> - |k|^2/2 with k = B f, frozen, set in closed form (exact log-likelihood ratio under Gaussian noise)
          learned     : cosine / temperature between read queries and keys, trained with a contrastive loss

The Bayes head is cross-fitted while the learned heads train (its logits for a trial never come from a fit that saw that trial's image),
so the learned heads are trained on the errors the Bayes head really makes on unseen images.
"""
import math, time, numpy as np, torch, torch.nn as nn, torch.nn.functional as F

class Block(nn.Module):
    def __init__(s, d, h, drop, ff=2):
        super().__init__(); s.h = h; s.n1 = nn.LayerNorm(d); s.qkv = nn.Linear(d, 3 * d); s.o = nn.Linear(d, d); s.n2 = nn.LayerNorm(d); s.f = nn.Sequential(nn.Linear(d, ff * d), nn.GELU(), nn.Dropout(drop), nn.Linear(ff * d, d)); s.p = drop
    def forward(s, x):
        B, T, D = x.shape; q, k, v = (a.view(B, T, s.h, D // s.h).transpose(1, 2) for a in s.qkv(s.n1(x)).chunk(3, -1))
        x = x + F.dropout(s.o(F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(B, T, D)), s.p, s.training); return x + F.dropout(s.f(s.n2(x)), s.p, s.training)

class BrainTokens(nn.Module):
    """Linear, heavily regularised front end (whitened axes -> T tokens), then self-attention. A linear skip carries the ridge-like path."""
    def __init__(s, k_in, d, T, L, out, drop=.2, din=.3):
        super().__init__(); s.T, s.d = T, d; s.din = nn.Dropout(din); s.lin = nn.Linear(k_in, T * d); s.pos = nn.Parameter(torch.randn(1, T, d) * .02); s.b = nn.ModuleList([Block(d, 8, drop) for _ in range(L)])
        s.nm = nn.LayerNorm(d); s.o = nn.Linear(T * d, out); s.skip = nn.Linear(k_in, out); s.g = nn.Parameter(torch.tensor(.1))
    def forward(s, z):
        z = s.din(z); x = s.lin(z).view(len(z), s.T, s.d) + s.pos
        for b in s.b: x = b(x)
        return s.skip(z) + s.g * s.o(s.nm(x).flatten(1))

class BrainMLP(nn.Module):
    """Control with the same front end and loss: MindEye2-style linear map + residual MLP blocks instead of attention."""
    def __init__(s, k_in, h, L, out, drop=.15, din=.3):
        super().__init__(); s.din = nn.Dropout(din); s.lin = nn.Linear(k_in, h); s.b = nn.ModuleList([nn.Sequential(nn.LayerNorm(h), nn.Linear(h, h), nn.GELU(), nn.Dropout(drop), nn.Linear(h, h)) for _ in range(L)]); s.nm = nn.LayerNorm(h); s.o = nn.Linear(h, out)
    def forward(s, z):
        x = s.lin(s.din(z))
        for b in s.b: x = x + b(x)
        return s.o(s.nm(x))

class ItemTokens(nn.Module):
    def __init__(s, dims, d, L, out, drop=.1):
        super().__init__(); s.dims = dims; s.p = nn.ModuleList([nn.Linear(k, d) for k in dims]); s.e = nn.Parameter(torch.randn(1, len(dims), d) * .02); s.b = nn.ModuleList([Block(d, 8, drop) for _ in range(L)])
        s.nm = nn.LayerNorm(d); s.o = nn.Linear(len(dims) * d, out); s.skip = nn.Linear(sum(dims), out); s.g = nn.Parameter(torch.tensor(.1))
    def forward(s, f):
        x = torch.stack([p(a) for p, a in zip(s.p, f.split(s.dims, 1))], 1) + s.e
        for b in s.b: x = b(x)
        return s.skip(f) + s.g * s.o(s.nm(x).flatten(1))

class TraceFormer(nn.Module):
    def __init__(s, k_in, dims, d=192, T=24, L=3, Lk=1, out=768, arch="transformer", din=.3):
        super().__init__(); s.q = BrainTokens(k_in, d, T, L, out, din=din) if arch == "transformer" else BrainMLP(k_in, 2048, L, out, din=din)
        s.k = ItemTokens(dims, d, Lk, out); s.t = nn.Parameter(torch.tensor(math.log(20.))); s.w = nn.Parameter(torch.tensor(0.))
    def query(s, z): return F.normalize(s.q(z).float(), dim=1)
    def key(s, f): return F.normalize(s.k(f).float(), dim=1)

def train(net, Z, Fe, iid, trials, base=None, base_scale=1., steps=1500, bs=512, nneg=1500, lr=1e-3, wd=.05, seed=0, mix=.33, val=None, log=print, ema=.995, every=250):
    """base(rows, items) -> cross-fitted Bayes logits (optional). Loss = InfoNCE(learned) + InfoNCE(learned + base)."""
    torch.manual_seed(seed); rng = np.random.default_rng(seed); dec, nod = [], []
    for n, p in net.named_parameters(): (dec if p.ndim > 1 else nod).append(p)
    opt = torch.optim.AdamW([dict(params=dec, weight_decay=wd), dict(params=nod, weight_decay=0)], lr=lr, betas=(.9, .98)); sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps, pct_start=.1)
    avg = {k: v.detach().clone() for k, v in net.state_dict().items()}; seen = np.unique(iid[trials]); t0 = time.time(); hist = []; perm = rng.permutation(trials); p = 0
    for it in range(steps):
        if p + bs > len(perm): perm = rng.permutation(trials); p = 0
        b = perm[p:p + bs]; p += bs; pos = np.unique(iid[b]); neg = rng.choice(seen, nneg, replace=False); items = np.r_[pos, np.setdiff1d(neg, pos)]; y = torch.from_numpy(np.searchsorted(pos, iid[b])); z = Z[b]; net.train()
        do_mix = it < mix * steps
        if do_mix: pr = torch.randperm(bs); lam = torch.from_numpy(rng.beta(.15, .15, bs).astype(np.float32))[:, None]; z = lam * z + (1 - lam) * z[pr]
        with torch.autocast("cpu", dtype=torch.bfloat16): q, k = net.query(z), net.key(Fe[items])
        lg = q.float() @ k.float().T * net.t.exp().clamp(max=100)
        ce = lambda l: (lam[:, 0] * F.cross_entropy(l, y, reduction="none") + (1 - lam[:, 0]) * F.cross_entropy(l, y[pr], reduction="none")).mean() if do_mix else F.cross_entropy(l, y)
        loss = ce(lg)
        if not do_mix: loss = loss + .5 * F.cross_entropy(lg[:, :len(pos)].T[y], torch.arange(bs)) * 0 + (F.cross_entropy(lg + base_scale * base(b, items), y) if base is not None else 0)
        opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); sch.step()
        m = min(ema, (it + 1) / (it + 10))
        with torch.no_grad():
            for n, v in net.state_dict().items(): avg[n].mul_(m).add_(v, alpha=1 - m) if v.is_floating_point() else avg[n].copy_(v)
        if (it + 1) % every == 0 or it == steps - 1:
            cur = {k: v.clone() for k, v in net.state_dict().items()}; net.load_state_dict(avg); r = val(net) if val else None; hist.append((it + 1, float(loss), r)); log(f"  step {it+1} loss {float(loss):.3f} val {r} {time.time()-t0:.0f}s"); net.load_state_dict(cur)
    net.load_state_dict(avg); net.eval(); return hist

@torch.no_grad()
def encode(net, Z, Fe, bs=2000):
    net.eval()
    with torch.autocast("cpu", dtype=torch.bfloat16): return torch.cat([net.query(Z[i:i + bs]) for i in range(0, len(Z), bs)]), torch.cat([net.key(Fe[i:i + bs]) for i in range(0, len(Fe), bs)])
