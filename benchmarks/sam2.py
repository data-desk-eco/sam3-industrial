import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../engine'))
import numpy as np, torch
from transformers import Sam2Model
from esri import N, chip
from outline import shape

MEAN, STD = np.array([.485, .456, .406]), np.array([.229, .224, .225])


def predict(M, im):
    d = next(M.parameters()).device
    if d.type == 'cuda':
        g = lambda v: torch.from_numpy(v).to(d)
        a = ((g(np.array(im)).double() / 255 - g(MEAN)) / g(STD)).float()
    else:
        a = torch.from_numpy(((np.asarray(im) / 255 - MEAN) / STD)
                             .astype('float32'))
    with torch.no_grad():
        o = M(pixel_values=a.permute(2, 0, 1)[None].to(d),
              input_points=torch.tensor([[[[N / 2, N / 2]]]]).to(d),
              input_labels=torch.ones(1, 1, 1, dtype=torch.long).to(d),
              multimask_output=False)
    m = torch.nn.functional.interpolate(o.pred_masks[0].float(), (N, N),
                                        mode='bilinear')[0]
    return m[0].cpu().numpy() > 0, o.iou_scores[0, 0, 0].item()


def outline(M, lat, lon, get):
    for dz in (0, -1):
        im, inv = chip(lat, lon, dz, get)
        m, s = predict(M, im)
        g = shape(m, s, inv)
        if dz or g and np.r_[m[0], m[-1], m[:, 0], m[:, -1]].mean() < .02:
            break
    return (g, s) if g else (None, 0)


load = lambda w: Sam2Model.from_pretrained(w).eval()
