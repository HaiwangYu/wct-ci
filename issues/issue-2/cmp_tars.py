#!/usr/bin/env python3
# Compare the npy arrays in two WCT frame tar files (ref vs target).
# usage: cmp_tars.py REF.tar.bz2 TARGET.tar.bz2
import sys, tarfile, io, numpy as np
def load(p):
    out = {}
    with tarfile.open(p) as t:
        for m in t.getmembers():
            if m.name.endswith('.npy'):
                out[m.name] = np.load(io.BytesIO(t.extractfile(m).read()))
    return out
a, b = load(sys.argv[1]), load(sys.argv[2])
print(f"{sys.argv[1].split('/')[-2]}/{sys.argv[1].split('/')[-1]}: {len(a)} arrays")
if set(a) != set(b):
    print("  member names differ:", sorted(set(a) ^ set(b)))
for k in sorted(set(a) & set(b)):
    x, y = a[k], b[k]
    if x.shape != y.shape:
        print(f"  {k}: shape {x.shape} vs {y.shape}"); continue
    if np.array_equal(x, y):
        print(f"  {k}: identical {x.shape}")
    else:
        d = np.abs(x.astype(float) - y.astype(float))
        print(f"  {k}: DIFFER max|d|={d.max():.4g} n_diff={np.count_nonzero(d)}/{d.size} rms_ref={np.sqrt(np.mean(x.astype(float)**2)):.4g}")
