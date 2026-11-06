# issue-2: validate wire-cell-toolkit PR #541

- Tracking issue: https://github.com/HaiwangYu/wct-ci/issues/2
- PR: https://github.com/WireCell/wire-cell-toolkit/pull/541 (brettviren,
  branch `wcls-wires`, head `be6c8dc3`, 9 commits, +1837/-140). Needed for
  https://github.com/LArSoft/larwirecell/pull/67.
- Base at review time: master `25364c06` (merge of #540, TopoGrapher), 2026-11-04.

The PR comment (`review-comment.md`) is posted at
https://github.com/WireCell/wire-cell-toolkit/pull/541#issuecomment-6643298694.
It has an AI section and a preamble for human notes.

## What the PR changes

| commit | area | change |
|---|---|---|
| a831b66a | pgraph, cfg, util | adds TopoGrapher + `Graph::execute_drain()`; `cfg/multifan.jsonnet`; `WireSchema::correct()` |
| b1c8ad88 | iface | typed `IHydraNode` adapters write the body's leftover input back to the any queues; VV casts element-wise |
| c42a987e | aux | `FrameSync` clears the input it buffers |
| 0d5bad6b | gen | `DeposOrBust` empty frame: `traces()` returns an empty vector, not null |
| d5a19421 | gen | `EmpiricalNoiseModel` instances share spectrum caches (weak-pointer registry keyed on config) |
| a78aacf8 | iface, gen, cfg | new `IDriftPlanes`, `DriftPlanes`; `AnodePlane`/`Drifter` take `drift_planes` |
| ae37fed6 | pgraph | `Graph::execute()` uses the ready-set scheduler; TopoGrapher removed |
| 8017d89b | pgraph docs | examination docs |
| be6c8dc3 | sigproc/test | `check-ctoffset` FD-VD drift-distance closure check (manual; `--alltests` skips `check-*` scripts) |

## How it is tested

The usual wct-ci comparison (`ci-utilities/run-ci.sh`): build both sides,
`./wcb --tests --alltests`, gen and sigproc validation, merged report.

**Env problem.** Since 1387e712, master's `util/inc/WireCellUtil/Spdlog.h`
`#error`s unless spdlog uses an external fmt. Every UPS spdlog on cvmfs here
(v1_5_0 through v1_14_1b, all qualifiers) uses the bundled fmt, so master does
not build as is. Workaround: a test-only shim on both sides that includes
`spdlog/fmt/bundled/core.h` and `args.h` in the `#else` branch. Both sides get
the identical shim, so it cancels in the comparison.

**Branches** (made by `prepare-branches.sh` in
`/exp/dune/app/users/yuhw/wct-pr-testing/pr541-repo`):

- reference `ci/master-shim` = master + shim
- target `ci/pr541-merged-shim` = master + merge of PR head + shim

The target is the merge, not the PR head, because the merge is what would
land and it exposes finding 1 below.

**Run.** `run-ci.sh` got a `--ref-local <repo>` option (build the reference
from a local repo, like `--target-local` does for the target). On dunebuild03,
capped at 8 cores:

```bash
cd /exp/dune/app/users/yuhw/wct-ci/ci-utilities
R=/exp/dune/app/users/yuhw/wct-pr-testing/pr541-repo
JOBS=8 nohup taskset -c 0-7 \
  /cvmfs/oasis.opensciencegrid.org/mis/apptainer/current/bin/apptainer exec --ipc --pid \
  -B /cvmfs,/exp,/nashome,/opt,/run/user,/etc/hostname,/etc/hosts,/etc/krb5.conf \
  /cvmfs/singularity.opensciencegrid.org/fermilab/fnal-dev-sl7:latest \
  /bin/bash -c "./run-ci.sh --ref ci/master-shim --ref-local $R --target-local $R --target-ref ci/pr541-merged-shim" \
  > /exp/dune/app/users/yuhw/wct-pr-testing/run-ci-pr541-merged-vs-master-.log 2>&1 &
# then, outside the container:
./make-report.sh /exp/dune/app/users/yuhw/wct-pr-testing/run-20261104-125726-target-local-ci_pr541-merged-shim
```

- Run dir: `/exp/dune/app/users/yuhw/wct-pr-testing/run-20261104-125726-target-local-ci_pr541-merged-shim`
- Log: `/exp/dune/app/users/yuhw/wct-pr-testing/run-ci-pr541-merged-vs-master-.log`

## Status

| step | state |
|---|---|
| code read | done |
| ref build `ci/master-shim` | done, clean (12:57-13:29); confirms the shim works |
| target build `ci/pr541-merged-shim` | done, clean |
| unit tests ref vs target | done: 38 vs 40 failures, 2 target-only, both explained below |
| gen / sigproc validation | done: bit-identical to master |
| report PDF | done |
| PR comment drafted | done: `review-comment.md` |
| PR comment posted | done: [comment](https://github.com/WireCell/wire-cell-toolkit/pull/541#issuecomment-6643298694); human preamble to be filled in |

## Findings from reading the code

1. **Blocking: TopoGrapher survives a merge into master.** #540 (merged
   2026-11-04) added `TopoGrapher.{h,cxx}`, `Graph::execute_drain()` and
   `pgraph/test/doctest_pgraph_drain.cxx`. The PR branch adds its own copy
   (a831b66a) and removes it (ae37fed6), but does not contain #540's commit
   151a5a88. Relative to the merge base the PR side has no TopoGrapher, so git
   keeps master's: `git merge` is clean, and the result still registers
   TopoGrapher, has `execute_drain()` duplicating the new `execute()`, and a
   `Graph.h` comment saying "Pgrapher keeps using execute()". Fix: rebase on
   master and redo the removal.
2. **`cfg/multifan.jsonnet` per-port data.** `data` is merged unchanged into
   every fan node in the tree, and the header suggests `{tag_rules: [...]}`.
   `FrameFanout`/`FrameFanin` `tag_rules` (and FrameFanin `tags`) are one
   entry per port, so nodes whose multiplicity differs from the full N get
   wrong-length rules and leaves get rules for ports 0..m-1, not their global
   ports. Only port-independent data is safe. `funcs.jsonnet` `multifanin`
   handles this by replicating one rule per node multiplicity.
3. Nits:
   - Pgraph `Hydra` wrapper (`Wrappers.h`) returns before trimming inputs when
     the body returns false, so input consumed by a body that then returns
     false is re-delivered. No current hydra does this.
   - `EmpiricalNoiseModel::channel_spectrum()` takes the instance mutex and the
     shared mutex on every call, including cache hits (previously lock-free,
     and racy). All anodes now share one mutex; worth checking contention under
     multithreaded TbbFlow.
   - `m_channel_packkey_cache[chid]` is set before the spectrum is computed; if
     that throws, the next call hits `channel_amp.at()` and gets
     `std::out_of_range`.
4. Read as correct:
   - `Graph::execute()` ready-set scheduler: runnability changes only when the
     node or a neighbor fires, and rank is a total order, so it picks the same
     node as the old reverse rescan. `doctest_pgraph_execute.cxx` checks this
     firing for firing.
   - Hydra any-queue write-back (TT/VT/TV/VV), FrameSync clear, DeposOrBust
     empty trace vector. TbbFlow `HydraCat` passes a fresh one-element queue
     per call, so it is unaffected.
   - Shared spectrum cache: key covers spectra (file name or JSON dump),
     nsamples, fft length, period, wire-length/gain/shaping resolution;
     entries are never erased so returned references stay valid; lock order
     is consistent.
   - `IDriftPlanes` / `DriftPlanes`, `AnodePlane`/`Drifter` "not both" checks,
     `WireSchema::correct()` refactor of `load()`'s fixer chain.
   - `check-ctoffset` data files (`protodunevd_FR_imbalance3p_260501`,
     `dunevd-coldbox-elecresp-top-psnorm_400`, `pdvd-*-noise-spectra-*`)
     exist in upstream wire-cell-data.

Not covered here: the PR head on its own (only the merge is built), and
FD-VD full-job memory/runtime (the PR quotes 7.06 -> 5.74 GB peak).

## CI results

Run dir `/exp/dune/app/users/yuhw/wct-pr-testing/run-20261104-125726-target-local-ci_pr541-merged-shim`,
report `report-local-ci_pr541-merged-shim-vs-ci_master-shim.pdf`, summary
`01-pr-review.txt` (all local, not in git).

**Build.** Both sides build cleanly with the shim.

**Unit tests** (`./wcb --tests --alltests`): reference 38 failures, target 40.
The 38 are common to both (env: data files, ROOT/pytorch tests, bats needing
inputs). No reference-only failures. Target-only:

| test | cause | PR problem? |
|---|---|---|
| `build/gen/wcdoctest-gen` | the new `doctest_driftplanes` and `doctest_empiricalnoisemodel_shared` call `Testing::anodes("pdsp")`, which needs `detectors.jsonnet`; the CI `setup.sh` `WIRECELL_PATH` (wirecell v0_33_0 cfg) lacks it. With `detectors.jsonnet` on the path (`/exp/dune/app/users/yuhw/wire-cell-data`, as the `in-gpvm-sl7.sh` wcdev setup gives) all 23 cases / 825 assertions pass. | no (env); same cause as the common `wcdoctest-aux/img/...` failures |
| `cfg/test/test-multifan.jsonnet` | `RUNTIME ERROR: Field does not exist: all`: `std.all` needs jsonnet >= 0.19, UPS has gojsonnet v0_18_0 (newest on cvmfs). With `std.all` replaced by `std.foldl(function(a, b) a && b, xs, true)` the test passes. | yes, portability (reported) |

New doctests with a full `WIRECELL_PATH`: `wcdoctest-iface` (47 assertions),
`wcdoctest-pgraph` (58), `wcdoctest-aux` (32 cases incl. FrameSync),
`wcdoctest-gen` (23 cases): all pass.

**gen / sigproc** (PDSP, Pgrapher). Compared the npy arrays inside the
output tars:

| output | result |
|---|---|
| gen `signal.tar.bz2` frame (2560 x 6000) | identical |
| gen `noise.tar.bz2` frame (2560 x 6000) | identical |
| sigproc `sp.tar.bz2` frame + summary | identical |

(`cmp_tars.py ref-gen/signal.tar.bz2 pr-gen/signal.tar.bz2`, etc.)

Wall time, ref vs target: signal 30.8 / 30.7 s, noise 9.2 / 9.0 s, sigproc
40.6 / 40.0 s.

So for these jobs the new scheduler and the shared noise cache change neither
output nor time. The jobs are single-APA and too small to show the O(V^2)
gain or the multi-anode memory saving.

## PR update `507bd088` (force push, 2026-11-05)

Checked 2026-11-06 against the three requested changes:

| item | state | how checked |
|---|---|---|
| 1. rebase, TopoGrapher removal | fixed | PR now based on master `25364c06` (contains 151a5a88); no `TopoGrapher` / `execute_drain` in code, only history notes in `pgraph/docs/examination/*.md` |
| 2. `std.all` in test | fixed | local `all()` via `foldl`; `test-multifan.jsonnet` passes on gojsonnet v0_18_0 |
| 3. multifan per-port `data` | fixed | `data` may be `function(node)` with `multiplicity`, `leaf`, `offset`, `ports`; doc says objects are port-independent only. The 12-way `FrameFanout` example now gives leaf rules `orig0..5` and `orig6..11`, root plain copy |

`git range-diff`: commits 2-9 identical patches; commit 1 drops the
intermediate TopoGrapher; commit 10 is the multifan fix. Tree diff vs the
CI-tested `ci/pr541-merged-shim` (excluding the shim): only the TopoGrapher
files, `Graph::execute_drain()`, `doctest_pgraph_drain.cxx` removed, plus
`cfg/multifan.jsonnet` and its test. The tested Pgrapher/gen/sigproc code is
unchanged, so the CI results above still apply.
The three minor nits were not changed (marked "no change needed").

### CI on `507bd088` (2026-11-06)

`ci/pr541-507bd088-shim` = PR head `507bd088` + shim (made by hand in
`pr541-repo`), against `ci/master-shim`, same launch as above with
`--target-ref ci/pr541-507bd088-shim`.

- Run dir `/exp/dune/app/users/yuhw/wct-pr-testing/run-20261106-125531-target-local-ci_pr541-507bd088-shim`,
  log `run-ci-pr541-507bd088-vs-master.log`.
- Build: both clean.
- Unit tests: reference 38, target 39 failures. The only target-only one is
  `wcdoctest-gen` (env, as before). `test-multifan.jsonnet` now passes.
- With the wcdev `WIRECELL_PATH` (includes `wire-cell-data`): `wcdoctest-gen`
  23/23 cases, `wcdoctest-aux` 32/32, `wcdoctest-pgraph` 3/3,
  `wcdoctest-iface` 2/2, all pass.
- gen signal, gen noise, sigproc frames: bit-identical to master. Wall time
  ref / target: signal 30.8 / 30.6 s, noise 9.3 / 9.3 s, sigproc 40.2 / 40.2 s.
