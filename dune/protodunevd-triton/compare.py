#!/usr/bin/env python3
"""Compare two Magnify ROOT files from wct-sim-check-dnnsp.jsonnet runs.

Usage: compare.py A.root B.root [labelA labelB] [--plot out.png]

Every histogram present in both files is compared bin by bin.  Histograms
are grouped by their tag (e.g. hu_dnnsp3 -> "dnnsp", hu_gauss0 -> "gauss").
Non-DNN tags (orig, raw, gauss, wiener, ...) are the determinism control:
they are produced upstream of DNN-ROI and must be bit-identical between a
TorchScript and a Triton run.  The "dnnsp" tag is the DNN-ROI result.
"""
import re, sys, collections
import numpy as np
import uproot

args = [a for a in sys.argv[1:] if not a.startswith("--")]
plot = None
if "--plot" in sys.argv:
    plot = sys.argv[sys.argv.index("--plot") + 1]
    args = [a for a in args if a != plot]
fa, fb = args[0], args[1]
la, lb = (args[2], args[3]) if len(args) >= 4 else ("A", "B")

A, B = uproot.open(fa), uproot.open(fb)
def hists(f):
    out = {}
    for k, cls in f.classnames(recursive=True).items():
        if cls.startswith("TH1") or cls.startswith("TH2"):
            out[k.split(";")[0]] = f[k]
    return out
ha, hb = hists(A), hists(B)
common = sorted(set(ha) & set(hb))
only_a, only_b = sorted(set(ha) - set(hb)), sorted(set(hb) - set(ha))

def tag_of(name):
    base = name.split("/")[-1]
    m = re.match(r"h[uvw]_(.+?)(\d+)$", base)
    return m.group(1) if m else base

rows = collections.OrderedDict()
worst = {}
for k in common:
    a, b = ha[k].values(flow=False), hb[k].values(flow=False)
    t = tag_of(k)
    r = rows.setdefault(t, dict(nh=0, nbins=0, ndiff=0, maxabs=0.0, sum_a=0.0, sum_b=0.0, shape_mismatch=0))
    r["nh"] += 1
    if a.shape != b.shape:
        r["shape_mismatch"] += 1  # sparse Magnify hists are sized by content
        r["ndiff"] += 1
        continue
    d = np.abs(a.astype(np.float64) - b.astype(np.float64))
    r["nbins"] += d.size
    r["ndiff"] += int(np.count_nonzero(d))
    if d.max(initial=0) > r["maxabs"]:
        r["maxabs"] = float(d.max(initial=0)); worst[t] = k
    r["sum_a"] += float(np.abs(a).sum()); r["sum_b"] += float(np.abs(b).sum())

print(f"A = {la}: {fa}\nB = {lb}: {fb}")
print(f"histograms: {len(common)} common, {len(only_a)} only in A, {len(only_b)} only in B")
print(f"{'tag':16s} {'nhist':>5s} {'bins':>12s} {'bins differ':>12s} {'max|A-B|':>11s} {'sum|A|':>13s} {'sum|B|':>13s}  worst hist")
all_identical = True
for t, r in rows.items():
    if r["ndiff"] or r["shape_mismatch"]:
        all_identical = False
    print(f"{t:16s} {r['nh']:5d} {r['nbins']:12d} {r['ndiff']:12d} {r['maxabs']:11.4g} {r['sum_a']:13.6g} {r['sum_b']:13.6g}  {worst.get(t, '') if r['ndiff'] else ''}"
          + (f"  SHAPE MISMATCH x{r['shape_mismatch']}" if r["shape_mismatch"] else ""))
print("RESULT:", "IDENTICAL (bit-for-bit)" if all_identical else "DIFFERENCES FOUND (see table)")

if plot:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [k for k in common if tag_of(k) == "dnnsp"][:6]
    if not names:
        print("no dnnsp histograms to plot"); sys.exit(0 if all_identical else 1)
    fig, axs = plt.subplots(len(names), 3, figsize=(15, 3.2 * len(names)), squeeze=False)
    for i, k in enumerate(names):
        a, b = ha[k].values(flow=False), hb[k].values(flow=False)
        vmax = max(np.abs(a).max(), 1e-9)
        for j, (img, ttl) in enumerate([(a, la), (b, lb), (a - b, f"{la} - {lb}")]):
            im = axs[i, j].imshow(img.T, aspect="auto", origin="lower", cmap="RdBu_r" if j == 2 else "viridis",
                                  vmin=-vmax if j == 2 else 0, vmax=vmax, interpolation="nearest")
            axs[i, j].set_title(f"{k.split('/')[-1]}: {ttl}", fontsize=9)
            axs[i, j].set_xlabel("channel index"); axs[i, j].set_ylabel("tick")
            fig.colorbar(im, ax=axs[i, j])
    fig.tight_layout(); fig.savefig(plot, dpi=90)
    print("wrote", plot)
sys.exit(0 if all_identical else 1)
