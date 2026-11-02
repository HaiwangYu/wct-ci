# ProtoDUNE-VD DNN-ROI: Triton inference option (stage 1)

Tracking issue: https://github.com/HaiwangYu/wct-ci/issues/1

**Result:** with the same SP frames, local TorchScript (`TorchService`) and
Triton (`TritonService`, `triton.fnal.gov:443`) give the **same DNN-ROI
result**. The model outputs agree to a max abs difference of 5.6e-6 on a 0..1
scale. The ROI masks are identical, with 0 of 8179 pixels differing, so the
final `dnnsp` signal is identical. The outputs are not bit-identical, as
expected from two different libtorch builds.

## Setup

| item | value |
|---|---|
| dunesw | v10_26_00d05 `e26:prof` (latest on cvmfs, 2026-10-21) |
| wirecell / larwirecell | v0_37_1 / v10_04_03 |
| triton client / libtorch / grpc | v2_25_0d / v2_1_1b / v1_35_0c |
| dunereco | `/exp/dune/app/users/yuhw/dunereco`, branch `protodunevd-triton` (= develop `ca41ef70`) + uncommitted changes, saved in `dunereco-protodunevd-triton.patch` |
| Triton server | `triton.fnal.gov:443`, TLS, Triton 2.59.1 |

`setup.sh` sets the environment, including the jsonnet symlink farm
`/exp/dune/app/users/yuhw/wire-cell-cfg` and `models/` for the local
TorchScript file. `run.sh <label> [wire-cell -A ...]` runs one job in
`runs/<label>/`, inside the SL7 container:

```
in-gpvm-sl7.sh taskset -c 0-7 ./run.sh both3 -A dnnroi_flavor=3ch -A nticks=6000 \
    -A inference_service=Both -A dnn_dump_dir=dump
python3 compare_dumps.py runs/both3/dump --plot plots/x.png --model models/ts-model/unet-l23-cosmic500-e50.ts
```

## What is on the Triton server (probed 2026-10-26)

| model | state | dims | identified as (`probe_triton_models.py`) |
|---|---|---|---|
| `pdhd_dnnroi` | UNAVAILABLE, no versions | config 6 x 1600 x 1500 | cannot be called |
| `dnn_roi_PDVD` | READY, CPU | 3 x 476 x 600 | `unet-l23-cosmic500-e50.ts`, max diff 2.1e-6 |
| `dnn_roi` | READY, CPU | 3 x 800 x 600 | `unet-l23-cosmic500-e50.ts`, max diff 2.2e-6 |

- `pdhd_dnnroi`, the model named in the plan, is not loaded. It is also a PDHD
  model with fixed stacked-U+V dims, 1600 channels x 1500 slices. A PDVD
  per-plane tensor has 476 channels, so it could not use it even when loaded.
- The only PDVD model served is the legacy 3-channel UNet. The 6-channel
  model this config uses by default, `dnnroi/pdvd/pipe_distill_nestedunet_6ch.ts`,
  is not on any `WIRECELL_PATH` directory nor on the DUNE stash. The stash only
  has `dnn-roi/pdvd/20260615/pipe_distill_transformer_6ch.ts`. So the default
  6-ch config cannot run as shipped, locally or on Triton.
- Triton dims are fixed, but WCT sizes the tensor from the frame. It is
  (1, nchan, wires per plane, ticks / tick_per_slice), so the readout length
  must match the deployed width. 3-ch PDVD at rebin 10 needs 6000 ticks. The
  sim default is 6400.

## Config changes (`dunereco-protodunevd-triton.patch`)

`protodunevd/wct-sim-check-dnnsp.jsonnet` gets top-level arguments, all
defaulted so plain use keeps the original DNN-ROI setup:

| argument | default | meaning |
|---|---|---|
| `inference_service` | `TorchService` | or `TritonService`, or `Both` for validation |
| `dnnroi_flavor` | `6ch` | `6ch` = `dnnroi_pp.jsonnet`; `3ch` = `dune-vd/dnnroi.jsonnet` |
| `dnn_model` | flavor default | local TorchScript file |
| `triton_url`, `use_ssl` | `triton.fnal.gov:443`, `true` | server |
| `triton_model` | `dnn_roi_PDVD` for 3ch, none for 6ch | model name on the server |
| `nticks` | sim default 6400 | readout ticks |
| `dnn_dump_dir` | off | DNNROIFinding dumps model input and output `.pt` per call |

`TritonService` runs with `soft_fail: false`. Its default of `true` returns an
all-zero tensor on any error, which silently gives empty DNN ROIs.

`Both` mode fans each anode's SP frame to a TorchService and a TritonService
DNN-ROI in the same job, so both see exactly the same input.

Two fixes were needed to make the standalone config run at all. Both were
already broken on develop:
- Since `b1dfc2a3`, `nf.jsonnet` defaults to input tag `orig`, but the sim
  digitizers tag `orig<N>`. The noise filter forwarded empty frames. The fix
  passes `intraces='orig%d'`.
- `sp.jsonnet` defaults to L1SP `dump` mode, which requires dense SP output and
  aborts on this config's sparse frames. The fix turns L1SP off, as
  `wcls-nf-sp.jsonnet` does.

Shared files, with defaults unchanged:
- `dune-vd/dnnroi.jsonnet` gets an optional `debugfile` argument.
- `dune-vd/dnnroi.jsonnet` and `protodunevd/dnnroi_pp.jsonnet` name their
  Retagger from the prefix. The name is identical for the default prefix, and
  unique when two DNN-ROI subgraphs serve one anode.

The new default config equals the old one except for the two fixes. That is
8 noise-filter tags, plus 8 L1SP filters and 32 splitter and merger nodes
removed. The DNN-ROI part is identical.

## Validation (`runs/both3`, `compare_dumps.py`)

16 calls, U and V for 8 anodes, 3 x 476 x 600 each:

| check | result |
|---|---|
| inputs identical between services | yes, all 16 calls |
| max abs(TorchScript - Triton) | 5.6e-6 |
| outputs bit-identical | 0 of 16 |
| ROI pixels above 0.5 threshold | 8179 vs 8179, 0 differ |
| Python torch 2.8 on the same input | within 2.2e-6 of WCT TorchScript, 5.5e-6 of Triton |

The ROI is a hard threshold, `Array::mask` with `mask > thresh`, so identical
masks give identical `dnnsp` waveforms. Full table:
`runs/both3/compare_dumps.txt`. Plot: `plots/dnnroi_torch_vs_triton_both3.png`.

| timing per call | median |
|---|---|
| local TorchScript, 8 cores | 6.4 s |
| Triton round trip, server CPU instance | 1.0 s |

## Why separate runs cannot be compared

`runs/torch3` and `runs/triton3` are separate jobs, the second fully through
Triton, with 16 calls and no errors. Their outputs differ upstream of DNN-ROI.
Two TorchScript-only runs, `torch3` and `torch3b`, differ the same way. The
simulated noise on anodes 0 to 4 changes run to run, while anodes 5 to 7 stay
bit-identical. The seeds are fixed and Pgrapher's node order is deterministic,
so the variation comes from inside the noise simulation, which shares one
`Random` across all anodes. This is a WCT reproducibility issue to follow up
separately. It is why the validation uses `Both` mode.

Also seen: `magnifyio.dnndecon_pipe` writes no `dnnsp` histograms to the
Magnify file in any run.

## Next

- Ask EAF to load a 6-ch PDVD model with a PDVD-compatible shape. Either
  `[6, 476, -1]` or a fixed width matching the readout. Also settle which 6-ch
  file is the reference, since the one this config names does not exist.
- Fix `pdhd_dnnroi` loading on the server if PDHD is next.
- Stage 2: propagate the option to the other DNN-ROI configs and validate on
  real data with `Both` mode.

## Files

| file | purpose |
|---|---|
| `setup.sh`, `run.sh` | environment and job runner |
| `compare_dumps.py` | exact per-call comparison of `Both`-mode dumps |
| `compare.py` | histogram comparison of two Magnify files |
| `probe_triton_models.py` | identifies which local `.ts` a Triton model is |
| `dunereco-protodunevd-triton.patch` | the config changes |
| `models/ts-model/` | local copy (symlink) of the 3-ch model |
| `runs/`, `plots/` | job outputs; each `runs/*/` has about 1.1 GB of Magnify ROOT |
