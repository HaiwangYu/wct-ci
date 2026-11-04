<!-- Posted to https://github.com/WireCell/wire-cell-toolkit/pull/541 -->

<!-- Human preamble: edit this section on GitHub. -->
### Notes from Haiwang

_(to be added)_

---

### AI-assisted review (Claude Code)

This section was generated with Claude Code. It read the changes and ran our local wct-ci comparison on this PR.

**What was tested**

- Target: current master `25364c06` (which includes #540) with this PR's head `be6c8dc3` merged in. Reference: master `25364c06`.
- Fermilab SL7 container, dunesw v10_17_00d00 `e26:prof` UPS stack. That stack's spdlog uses bundled fmt, so both sides carry the same one-line local shim to `Spdlog.h`; it is not part of the comparison.
- Full `./wcb --tests --alltests` on both, plus our PDSP gen (signal + noise) and sigproc jobs (Pgrapher).

**Results**

- Both build cleanly.
- The gen signal, gen noise and sigproc output frames are **bit-for-bit identical** to master, and wall time is unchanged (31 / 9 / 40 s on both). So in these jobs the new `Graph::execute()` scheduler and the shared `EmpiricalNoiseModel` cache don't change any output.
- The new `wcdoctest-iface`, `wcdoctest-aux` (FrameSync), `wcdoctest-pgraph` and `wcdoctest-gen` cases (DeposOrBust, DriftPlanes, shared noise cache) all pass.
- The only new test failure is `cfg/test/test-multifan.jsonnet` (item 2 below).

**Please address**

1. **The TopoGrapher removal is lost when merging into master.** #540 put `TopoGrapher.{h,cxx}`, `Graph::execute_drain()` and `doctest_pgraph_drain.cxx` on master as commit 151a5a88. This branch adds its own copy (a831b66a) and removes it again (ae37fed6), but does not contain 151a5a88. So `git merge` is clean but keeps master's copy: the result still registers `TopoGrapher`, has `execute_drain()` duplicating the new `execute()`, and `Graph.h` still says "Pgrapher keeps using execute()". Could you rebase on master and redo the removal there?
2. **`test-multifan.jsonnet` uses `std.all`.** It was added in jsonnet 0.19. The UPS stacks ship gojsonnet v0_18_0, so the test fails with `Field does not exist: all`. `multifan.jsonnet` itself is fine. With `std.all(xs)` replaced by `std.foldl(function(a, b) a && b, xs, true)`, the test passes on 0.18.
3. **`multifan.jsonnet` per-port `data`.** `data` is merged unchanged into every fan node in the tree, and the header suggests `{tag_rules: [...]}`. But `FrameFanout`/`FrameFanin` `tag_rules` (and FrameFanin `tags`) have one entry per port. Inner nodes and leaves have other multiplicities, so they get wrong-length rules, and leaves get rules for ports 0..m-1 rather than their global ports. Could the doc say that only port-independent data is supported? Alternatively, `data` could accept a function of the node's multiplicity and port offset, similar to how `funcs.jsonnet` `multifanin` replicates one rule per node multiplicity.

**Minor, no change needed**

- `EmpiricalNoiseModel::channel_spectrum()` now takes the instance mutex and the shared mutex on every call, including cache hits. That fixes the old unlocked read. Since all anodes now share one mutex, it may be worth a look at contention under multithreaded TbbFlow with many anodes.
- In `channel_spectrum()`, `m_channel_packkey_cache[chid]` is set before the spectrum is built. If building throws, a later call hits `channel_amp.at()` and gets `std::out_of_range` instead of the original error.
- The Pgraph `Hydra` wrapper returns before trimming its input edges when the body returns false. With the new write-back, a body that consumes input and then returns false would see it again. No current hydra does that; maybe add a sentence to the `IHydraNode` contract.

The rest reads as correct: the ready-set `execute()` (with the firing-for-firing doctest against the old rescan), the hydra any-queue write-back, the FrameSync and DeposOrBust fixes, the shared-cache key, `IDriftPlanes`/`DriftPlanes`, and `WireSchema::correct()`.
