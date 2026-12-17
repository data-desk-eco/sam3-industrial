import os, re, sys, time
import numpy as np, torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from mosaic import rows, sites, jpg, mask, cut
sys.path.insert(0, 'engine')
import model

E = os.environ.get
out, batch, seed = sys.argv[1], int(E('BATCH', 6)), int(E('SEED', 0))
S = rows('samples')
assert all(sites[r['id']]['split'] == 'train' for r in S)
steps = int(E('STEPS', len(S) // batch))
ckpt, first = int(E('CKPT', steps)), 13 if model.V else 20
raw, neg = mask.__wrapped__, float(E('NEG', 0))


class Samples(Dataset):
    __len__ = lambda self: steps * batch

    def __getitem__(self, j):
        r, g = S[j], np.random.default_rng((seed, j))
        i, k, y, x = r['id'], *(int(r[c]) for c in 'kyx')
        a, m = cut(jpg(i, k), y, x) / np.float32(255), raw(i, k)
        n = cut(m, y, x)
        o = cut(raw(i, k, '.others'), y, x) * (1 - n) if neg else n * 0
        if int(r['flip']):
            a, n, o = a[:, ::-1], n[:, ::-1], o[:, ::-1]
        a, n, o = (np.rot90(t, int(r['rot'])) for t in (a, n, o))
        b, c, s = g.uniform(.9, 1.1, 3)
        a = a * b
        a = a.mean() + (a - a.mean()) * c
        h = a.mean(2, keepdims=True)
        a = np.clip(h + (a - h) * s, 0, 1)
        r = torch.tensor(n.sum() / max(m.sum(), 1)).float()
        return model.rgb(a), model.target(n), r, 1 + neg * model.target(o)


M = model.load().cuda().train()
print('dtypes', {p.dtype for p in M.parameters()}, flush=True)
head = [*M.mask_decoder.parameters(), *M.prompt_encoder.parameters()]
body = []
for n, p in M.vision_encoder.named_parameters():
    b = re.match(r'backbone\.(?:blocks|layers)\.(\d+)\.', n)
    p.requires_grad = n[:4] == 'neck' or bool(b) and int(b[1]) >= first
    body += [p] * p.requires_grad
opt = torch.optim.AdamW([{'params': head}, {'params': body}],
                        weight_decay=.01)
lr = [float(E('HEAD', 1e-4)), float(E('BODY', 1e-5))]
sched = torch.optim.lr_scheduler.OneCycleLR(opt, lr, steps,
                                            pct_start=.06)


def save(f):
    torch.save({k: v.cpu() for k, v in M.state_dict().items()}, f + '.part')
    os.replace(f + '.part', f)


L = DataLoader(Samples(), batch, num_workers=int(E('WORKERS', 20)),
               prefetch_factor=4, persistent_workers=True)
t = time.time()
for i, (x, y, r, v) in enumerate(L):
    z, q = model.pick(model.run(M, x.cuda()))
    y = y.cuda()[:, None]
    s, u = torch.sigmoid(z), (z > 0).float() * (y > .5)
    v = v.cuda()[:, None]
    bce = (F.binary_cross_entropy_with_logits(z, y.expand_as(z), reduction=
           'none') * v).sum((2, 3)) / v.sum((2, 3))
    dice = 1 - (2 * (s * y).sum((2, 3)) + 1) / ((s + y).sum((2, 3)) + 1)
    iou = u.sum((2, 3)) / (((z > 0) | (y > .5)).sum((2, 3)) + 1e-6)
    loss = (5 * bce + dice).min(1).values.mean() + F.mse_loss(
        q, iou * r.cuda()[:, None])
    opt.zero_grad()
    loss.backward()
    if i < 2:
        g = {}
        for n, p in M.named_parameters():
            if p.grad is not None:
                n = re.sub(r'^(.*?\.\d+)\..*|^(\w+\.\w+)\..*', r'\1\2', n)
                g[n] = g.get(n, 0) + p.grad.float().norm().item() ** 2
        print('grads', {n: round(v ** .5, 5) for n, v in g.items()})
    torch.nn.utils.clip_grad_norm_(head + body, 1)
    opt.step()
    sched.step()
    print(i, round(loss.item(), 5), round(time.time() - t, 1),
          torch.cuda.max_memory_allocated() >> 20, flush=True)
    if (i + 1) % ckpt == 0 or i + 1 == steps:
        save(f'{out}-{i + 1}.pt')
