#!/usr/bin/env python3
"""Compare DNNROIFinding debug dumps from a wct-sim-check-dnnsp.jsonnet
`inference_service=Both` run: the same SP frame per anode/plane was sent to
TorchService (local TorchScript) and TritonService.

Usage: compare_dumps.py DUMP_DIR [--plot out.png] [--model local.ts]

Each dump <service>_anode<A>_<plane>_call<N>.pt holds (input, output, meta).
Checks per call:
  * inputs bit-identical between the two services (proves same input),
  * output difference (max/mean abs, relative to output range),
  * ROI mask agreement: pixels with output > mask_thresh (what DNNROIFinding
    turns into ROIs).
--model: also run that TorchScript in this Python process on the dumped input
(a third, independent evaluation).
"""
import glob, os, re, sys
import numpy as np, torch

d = sys.argv[1]
plot = sys.argv[sys.argv.index("--plot") + 1] if "--plot" in sys.argv else None
model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else None
local = torch.jit.load(model, map_location="cpu").eval() if model else None

def load(p):
    try:
        obj = torch.load(p, weights_only=False)
    except Exception:
        obj = torch.jit.load(p)  # never reached for pickle_save output, kept for clarity
    inp, out, meta = obj
    return inp.numpy(), out.numpy(), dict(meta)

pat = re.compile(r"torch_(anode\d+)_([uvw])_call(\d+)\.pt$")
rows, worst = [], None
for ft in sorted(glob.glob(os.path.join(d, "torch_*.pt"))):
    m = pat.search(ft); fr = ft.replace("/torch_", "/triton_")
    if not m or not os.path.exists(fr):
        print("missing pair for", ft); continue
    xi, yt, meta = load(ft); xr, yr, _ = load(fr)
    thr = float(meta.get("mask_thresh", 0.5))
    same_in = xi.shape == xr.shape and np.array_equal(xi, xr)
    diff = np.abs(yt.astype(np.float64) - yr)
    mt, mr = yt > thr, yr > thr
    row = dict(key=f"{m.group(1)}/{m.group(2)}", shape=tuple(xi.shape), same_in=same_in,
               maxabs=diff.max(), meanabs=diff.mean(), outmax=float(np.abs(yt).max()),
               nroi_t=int(mt.sum()), nroi_r=int(mr.sum()), flips=int((mt != mr).sum()),
               bitwise=bool(np.array_equal(yt, yr)), thr=thr)
    if local is not None:
        with torch.no_grad():
            yl = local(torch.from_numpy(xi)).numpy()
        row["py_vs_torch"] = float(np.abs(yl - yt).max()); row["py_vs_triton"] = float(np.abs(yl - yr).max())
    rows.append(row)
    if worst is None or row["nroi_t"] > worst[0]["nroi_t"]:
        worst = (row, xi, yt, yr)

hdr = f"{'anode/plane':12s} {'input shape':18s} {'same input':>10s} {'bitwise out':>11s} {'max|dy|':>9s} {'mean|dy|':>9s} {'max|y|':>7s} {'ROI px torch':>12s} {'ROI px triton':>13s} {'flips':>6s}"
if local is not None: hdr += f" {'py-vs-torch':>11s} {'py-vs-triton':>12s}"
print(hdr)
for r in rows:
    line = (f"{r['key']:12s} {str(r['shape']):18s} {str(r['same_in']):>10s} {str(r['bitwise']):>11s} {r['maxabs']:9.2e} {r['meanabs']:9.2e} "
            f"{r['outmax']:7.3f} {r['nroi_t']:12d} {r['nroi_r']:13d} {r['flips']:6d}")
    if local is not None: line += f" {r['py_vs_torch']:11.2e} {r['py_vs_triton']:12.2e}"
    print(line)
n = len(rows)
print(f"\ncalls compared: {n}   mask_thresh: {rows[0]['thr'] if rows else '?'}")
print(f"inputs identical in all calls: {all(r['same_in'] for r in rows)}")
print(f"outputs bit-identical: {sum(r['bitwise'] for r in rows)}/{n}")
print(f"max |torch - triton| over all calls: {max(r['maxabs'] for r in rows):.3e}")
print(f"ROI mask pixels: torch {sum(r['nroi_t'] for r in rows)}, triton {sum(r['nroi_r'] for r in rows)}, "
      f"differing {sum(r['flips'] for r in rows)}")

if plot and worst:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    r, xi, yt, yr = worst
    fig, axs = plt.subplots(1, 4, figsize=(20, 4.6))
    panels = [(xi[0, 0], f"input ch0 (loose_lf)", "viridis", None),
              (yt[0, 0], "TorchScript output", "viridis", (0, 1)),
              (yr[0, 0], "Triton output", "viridis", (0, 1)),
              (yt[0, 0] - yr[0, 0], "TorchScript - Triton", "RdBu_r", None)]
    for ax, (img, ttl, cm, lim) in zip(axs, panels):
        if lim is None and cm == "RdBu_r":
            v = max(np.abs(img).max(), 1e-12); lim = (-v, v)
        im = ax.imshow(img, aspect="auto", origin="lower", cmap=cm, interpolation="nearest",
                       vmin=None if lim is None else lim[0], vmax=None if lim is None else lim[1])
        ax.set_title(f"{r['key']}: {ttl}", fontsize=10); ax.set_xlabel("time slice (10 ticks)"); ax.set_ylabel("wire")
        fig.colorbar(im, ax=ax)
    fig.suptitle(f"PDVD DNN-ROI, same SP frame: local TorchScript vs Triton (max |diff| {r['maxabs']:.2e}, ROI flips {r['flips']})")
    fig.tight_layout(); fig.savefig(plot, dpi=90); print("wrote", plot)
