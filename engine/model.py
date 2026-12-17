import os
import numpy as np, torch, torch.nn.functional as F
import transformers as T

N = os.environ.get('MODEL', 'facebook/sam3')
V = 'sam3' in N
R, G = (1008, 288) if V else (1024, 256)
C = getattr(T, 'Sam3TrackerModel' if V else 'Sam2Model')
D = torch.tensor([[.5] * 3] * 2 if V else [
    [.485, .456, .406], [.229, .224, .225]])[..., None, None]
embed = C.get_image_embeddings.__wrapped__


def rgb(a):
    x = torch.as_tensor(np.ascontiguousarray(a, np.float32))
    x = x.permute(2, 0, 1)[None]
    x = F.interpolate(x, R, mode='bicubic').clamp(0, 1) if V else x
    return ((x - D[0]) / D[1])[0]


def target(m):
    m = torch.as_tensor(np.ascontiguousarray(m))[None, None].float()
    return F.interpolate(m, G, mode='area')[0, 0]


def load(w=None):
    M = C.from_pretrained(N, torch_dtype=torch.float32).float()
    if w and w.endswith('.safetensors'):
        from safetensors.torch import load_file
        M.load_state_dict(load_file(w), strict=False)
    elif w:
        M.load_state_dict(torch.load(w, 'cpu'), strict=False)
    return M


def run(M, x):
    d = x.device.type
    with torch.autocast(d, torch.bfloat16, enabled=d == 'cuda'):
        e = embed(M, x)
    p = torch.full((len(x), 1, 1, 2), R / 2, device=x.device)
    return M(image_embeddings=[t.float() for t in e], input_points=p,
             input_labels=torch.ones(len(x), 1, 1, dtype=int, device=d))


def pick(o, k=os.environ.get('TOKEN', '1')):
    z, s = o.pred_masks[:, 0], o.iou_scores[:, 0]
    return (z[:, [int(k)]], s[:, [int(k)]]) if k else (z, s)


@torch.no_grad()
def predict(M, a):
    z, s = pick(run(M, rgb(a / 255)[None].to(next(M.parameters()).device)))
    m = F.interpolate(z.float(), a.shape[:2], mode='bilinear')
    m, s = m[0].cpu().numpy() > 0, s[0].float().cpu().numpy()
    return m[s.argmax()], s.max()


edge = lambda m: np.r_[m[0], m[-1], m[:, 0], m[:, -1]].mean()
side = lambda m: max(np.ptp(np.flatnonzero(m.any(a))) for a in (0, 1)) + 1


def zoom(M, crop, r=None):
    r, Q = int(os.environ.get('RULE', 0) if r is None else r), []
    for k in range(3):
        if (c := crop(k)) is None:
            break
        Q.append((k, *predict(M, np.asarray(c[0])), c))
        if r in (0, 2) and edge(Q[-1][1]) < .02:
            break
    q = Q[-1]
    if r == 2 and q[0] < 2 and q[1].any() and side(q[1]) > len(q[1]) / 2 and (
            c := crop(q[0] + 1)) is not None:
        q = max(q, (q[0] + 1, *predict(M, np.asarray(c[0])), c),
                key=lambda q: q[2])
    if r in (1, 3):
        F = [q for q in Q if edge(q[1]) < .02] or [Q[-1]]
        b = max(q[2] for q in F)
        q = max(F, key=lambda q: q[2]) if r == 1 else max(
            [q for q in F if q[2] >= b - .05],
            key=lambda q: q[1].sum() * 4 ** q[0])
    return q
