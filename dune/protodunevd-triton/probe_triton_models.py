#!/usr/bin/env python3
# Usage: probe_triton_models.py local1.ts [local2.ts ...]
# Needs: pip install "tritonclient[grpc]" torch (CPU wheel is enough).
"""Identify which local TorchScript file each deployed Triton model is, by
sending the same random input to Triton and to each local candidate."""
import sys, numpy as np, torch, tritonclient.grpc as grpcclient
URL = "triton.fnal.gov:443"
cands = sys.argv[1:]
c = grpcclient.InferenceServerClient(url=URL, ssl=True)
torch.set_num_threads(8)
for model, shape in [("dnn_roi_PDVD", (1, 3, 476, 600)), ("dnn_roi", (1, 3, 800, 600))]:
    x = np.random.default_rng(1).uniform(0, 1, size=shape).astype(np.float32)
    inp = grpcclient.InferInput("INPUT__0", list(shape), "FP32"); inp.set_data_from_numpy(x)
    y_tr = c.infer(model, [inp], outputs=[grpcclient.InferRequestedOutput("OUTPUT__0")]).as_numpy("OUTPUT__0")
    print(f"== {model}: triton out shape {y_tr.shape}  mean={y_tr.mean():.6g}")
    for f in cands:
        try:
            m = torch.jit.load(f, map_location="cpu").eval()
            with torch.no_grad():
                y = m(torch.from_numpy(x)).numpy()
            d = np.abs(y - y_tr)
            print(f"   {f.split('/')[-1]:45s} max|diff|={d.max():.3e}  mean|diff|={d.mean():.3e}")
        except Exception as e:
            print(f"   {f.split('/')[-1]:45s} ERROR {str(e).splitlines()[0][:100]}")
