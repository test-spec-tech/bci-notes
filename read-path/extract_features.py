"""Image features for the read-path gallery (stimuli only; no brain data is touched here).

Reads images_u8.npy (N,224,224,3), writes float16 arrays to feats/:
  clipL_proj (N,768)           final CLIP ViT-L/14 image embedding
  clipL_l{6,12,18,24} (N,4*4*1024)   patch tokens of a layer, average-pooled to a 4x4 grid
  dinoB_l{3,6,9,12}   (N,4*4*768)    same for DINOv2 ViT-B/14, plus dinoB_cls (N,768)
  gabor (N,D)                  log-energy of a Gabor pyramid + local luminance/colour on grids (Kay-2008-style)
"""
import os, sys, time, math
import numpy as np, torch, torch.nn.functional as F

C = os.environ["NB_DATA_DIR"]; OUT = os.path.join(C, "feats"); os.makedirs(OUT, exist_ok=True); torch.set_num_threads(2)
IM = np.load(os.path.join(C, "images_u8.npy"), mmap_mode="r"); N = len(IM); BS = 32
CLIP_MS = (torch.tensor([.48145466, .4578275, .40821073]), torch.tensor([.26862954, .26130258, .27577711]))
DINO_MS = (torch.tensor([.485, .456, .406]), torch.tensor([.229, .224, .225]))

def batches():
    for i in range(0, N, BS): yield i, torch.from_numpy(np.ascontiguousarray(IM[i:i + BS])).permute(0, 3, 1, 2).float() / 255
def norm(x, ms): return (x - ms[0][None, :, None, None]) / ms[1][None, :, None, None]
def grid(h, g=4):                                   # (B,1+P,D) -> (B,g*g*D)
    p = h[:, 1:]; s = int(p.shape[1] ** .5); p = p.transpose(1, 2).reshape(len(p), -1, s, s).float(); return F.adaptive_avg_pool2d(p, g).flatten(1)

def clip():
    from transformers import CLIPVisionModelWithProjection
    m = CLIPVisionModelWithProjection.from_pretrained("openai/clip-vit-large-patch14").eval(); L = [6, 12, 18, 24]
    P = np.zeros((N, 768), np.float32); G = {l: np.zeros((N, 16 * 1024), np.float16) for l in L}; t = time.time()
    with torch.inference_mode(), torch.autocast("cpu", dtype=torch.bfloat16):
        for i, x in batches():
            o = m(norm(x, CLIP_MS), output_hidden_states=True); P[i:i + len(x)] = o.image_embeds.float().numpy()
            for l in L: G[l][i:i + len(x)] = grid(o.hidden_states[l]).numpy()
            if (i // BS) % 40 == 0: print("clip", i, round(time.time() - t), flush=True)
    np.save(OUT + "/clipL_proj.npy", P); [np.save(f"{OUT}/clipL_l{l}.npy", G[l]) for l in L]

def dino():
    from transformers import AutoModel
    m = AutoModel.from_pretrained("facebook/dinov2-base").eval(); L = [3, 6, 9, 12]
    P = np.zeros((N, 768), np.float32); G = {l: np.zeros((N, 16 * 768), np.float16) for l in L}; t = time.time()
    with torch.inference_mode(), torch.autocast("cpu", dtype=torch.bfloat16):
        for i, x in batches():
            o = m(norm(x, DINO_MS), output_hidden_states=True); P[i:i + len(x)] = o.last_hidden_state[:, 0].float().numpy()
            for l in L: G[l][i:i + len(x)] = grid(o.hidden_states[l]).numpy()
            if (i // BS) % 40 == 0: print("dino", i, round(time.time() - t), flush=True)
    np.save(OUT + "/dinoB_cls.npy", P); [np.save(f"{OUT}/dinoB_l{l}.npy", G[l]) for l in L]

def gabor():
    def bank(size, lam, nori=6):
        r = torch.arange(size) - size // 2; y, x = torch.meshgrid(r, r, indexing="ij"); s = lam * .5; ks = []
        for o in range(nori):
            th = math.pi * o / nori; u = x * math.cos(th) + y * math.sin(th); g = torch.exp(-(x ** 2 + y ** 2) / (2 * s ** 2))
            for ph in (0, math.pi / 2):
                k = g * torch.cos(2 * math.pi * u / lam + ph); k = k - g * (k.sum() / g.sum()); ks.append(k / k.norm())
        return torch.stack(ks)[:, None]
    out = []; w = torch.tensor([.299, .587, .114])[None, :, None, None]; t = time.time()
    with torch.inference_mode():
        for i, x in batches():
            g = (x * w).sum(1, keepdim=True); f = []
            for res, lam, gr in [(112, 4, 12), (112, 8, 12), (56, 8, 8), (28, 8, 6), (28, 14, 4)]:   # coarse-to-fine spatial frequency
                im = F.adaptive_avg_pool2d(g, res); k = bank(2 * lam + 1, lam); r = F.conv2d(F.pad(im, (lam,) * 4, mode="reflect"), k)
                e = (r[:, 0::2] ** 2 + r[:, 1::2] ** 2); f.append(torch.log(1e-3 + F.adaptive_avg_pool2d(e, gr)).flatten(1))
            opp = torch.cat([g, x[:, :1] - x[:, 1:2], x[:, 2:] - x[:, :2].mean(1, keepdim=True)], 1); f.append(F.adaptive_avg_pool2d(opp, 12).flatten(1))
            out.append(torch.cat(f, 1).numpy().astype(np.float32))
    G = np.concatenate(out); np.save(OUT + "/gabor.npy", G); print("gabor", G.shape, round(time.time() - t), flush=True)

if __name__ == "__main__":
    for n in (sys.argv[1:] or ["gabor", "dino", "clip"]): globals()[n]()
    print("done", flush=True)
