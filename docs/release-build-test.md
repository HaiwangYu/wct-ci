# Release build test: wire-cell-toolkit 0.38.1 / 0.38.2 as a UPS product

Status: **done: WCT 0.38.2 released; e26, e28, c14 all build** (2026-11-24). 0.38.1: e26 OK, e28/c14 failed on source errors, fixed in 0.38.2.

Goal: check that WCT [0.38.1](https://github.com/WireCell/wire-cell-toolkit/releases/tag/0.38.1)
(tag commit `054f7600`, 2026-11-17) builds, installs and declares as a UPS
product with the Fermilab SSI build shim, for one gcc and one clang qualifier.

Build repo: `/exp/dune/app/users/yuhw/build-framework-wirecell-ssi-build`
(branch `v0_36.x`, last used for 0.37.0 = `v0_37_0a`, e26 + c14, June 2026).

## Qualifiers

What cvmfs has, and what the build repo already supports (`verify_quals --cqual={e26,e28,c14}`):

| qual | compiler | C++ std (set by `build_wirecell.sh`) | all deps on cvmfs? | libtorch |
|---|---|---|---|---|
| e26 | gcc 12.1.0 | c++17 | yes | yes |
| **e28** | **gcc 13.1.0 (newest gcc)** | c++20 | yes | yes |
| **c14** | **clang 14.0.6 (newest usable clang)** | c++17, libc++ | yes | **no** (optional, skipped) |

- clang 15.0.7 is on cvmfs, but no dependency (spdlog, fmt, boost, root,
  hdf5, ...) is built for a `c15` qualifier, so c14 is the newest clang we can use.
- No gcc newer than 13.1.0 (`e28`) is on cvmfs.
- Deps from `ups/wirecell.table`, same for all three: spdlog v1_14_1 (external
  fmt), fmt v11_0_2, root v6_28_12, boost v1_82_0, jsoncpp v1_9_5b, gojsonnet
  v0_18_0a, tbb v2021_9_0, hdf5 v1_12_2b, libtorch v2_1_1b (optional), triton
  v2_25_0d (optional).

**Proposed:** build e28 prof and c14 prof (newest gcc and clang), plus e26 prof
because that is the qualifier dunesw/larsoft production uses. See open question 1.

## Pre-checks already done on the 0.38.1 source

| check | result |
|---|---|
| `Spdlog.h` `#error`s without `SPDLOG_FMT_EXTERNAL` (since 1387e712) | OK: the shim uses spdlog v1_14_1 built with external fmt and adds `-DSPDLOG_FMT_EXTERNAL` + `-lfmt` |
| in-script patch: clang structured-binding capture, `clus/src/NeutrinoEnergyReco.cxx` | still needed, 2 matching lines (sed patches both) |
| in-script patch: gcc 13 pessimizing-move, `quickhull/src/QuickHull.cxx` | already fixed upstream (0 matches, sed is a no-op) |
| in-script patch: gcc 13 dangling-reference, `aux/src/ClusterArrays.cxx` | still needed, matches |
| `wscript` `VERSION = ...` line the shim rewrites | present |
| `apps/apps/wcsonnet.cxx`, `wcwires.cxx` (removed by the shim) | present |
| new package `spng` | skipped by default (needs `--with-spng=yes`), no action |
| C++ standard | wscript default c++17; shim passes c++20 for e28 (as for 0.37.0) |

`sed` returns 0 even when nothing matches, so a stale patch would only show up
as a compile error, not as an early failure.

## Environment

Everything (bootstrap, build, smoke test) runs inside the Fermilab SL7
apptainer via the build repo's `in-sl7.sh` (sources `setup_dune.sh`). The
host is EL9 (glibc 2.34), but every dependency on cvmfs is an SL7 build
(`Linux64bit+3.10-2.17`), and the installed products carry that flavor, as
for dunesw/larsoft UPS releases. A native EL9 build would need Spack
(`spack-fnal-*` on cvmfs) and is out of scope.

## Resource limits (node dunebuild02: 16 cores, 30 GB RAM)

Keep the build under 50% of the node:

- **CPU**: `taskset -c 0-7` around the whole run, and `CETPKG_J=8` (the shim's
  `ncores` reads it; its default is already half the cores).
- **Memory**: run inside `systemd-run --user --scope -p MemoryMax=15G` (the
  user cgroup has the memory controller delegated here, so the cap is
  enforced). If a compile is OOM-killed, rerun that qualifier with `CETPKG_J=6`.
- **Serial**: one qualifier at a time.
- **Disk**: `/exp/dune/app/users/yuhw` uses 78 of 110 GiB. 0.37.0a (2 quals,
  build trees included) is 8 GiB, so three quals need about 12 GiB. If needed,
  delete the `build/` trees of already installed flavors, as before.

Previous timing (0.37.0, 8 jobs): e26 build 8.5 min, c14 6 min. Expect about
10 min per qualifier, 30-40 min in all.

## Steps

1. **Version bump** in the build repo, on a new local branch `v0_38.x` (not pushed):
   `version_info.sh`: `origpkgver=v0_38_1`, `pkgver=${origpkgver}a` (the `a`
   marks the in-script patches, as for `v0_36_1a` / `v0_37_0a`).
2. **Driver**: add `run-prof-builds.sh <cqual>...` (generalises
   `run-e26-c14-prof.sh`, keeps its `PRODUCTS` pinning), so
   `run-prof-builds.sh e26 e28 c14` builds them in order with one log per qualifier.
3. **Bootstrap** (clones tag 0.38.1, creates `products/wirecell/v0_38_1a`):
   ```bash
   cd /exp/dune/app/users/yuhw/build-framework-wirecell-ssi-build
   ./in-sl7.sh ./bootstrap.sh /exp/dune/app/users/yuhw/products/ > bootstrap-0.38.1.log 2>&1
   ```
4. **Build** in the background, capped:
   ```bash
   CETPKG_J=8 nohup systemd-run --user --scope -p MemoryMax=15G \
     taskset -c 0-7 ./in-sl7.sh ./run-prof-builds.sh e26 e28 c14 \
     > build-0.38.1-overall.log 2>&1 &
   ```
   Done when the overall log prints `ALL BUILDS DONE`.
5. **Pass criteria per qualifier**:
   - log has `INFO: wirecell is installed at .../wirecell/v0_38_1a/Linux64bit+3.10-2.17-<cq>-prof`
   - `bin/wire-cell` and `lib/libWireCellApps.so` exist in that dir
   - libtorch/triton plugins built where the deps exist (`libWireCellPytorch.so`,
     `libWireCellTriton.so` for e26/e28; not for c14)
6. **Smoke test** each installed flavour in the container:
   `setup wirecell v0_38_1a -q <cq>:prof -z /exp/dune/app/users/yuhw/products:$PRODUCTS`, then
   `wire-cell --help`, `ldd $(which wire-cell) | grep 'not found'` (expect none),
   and a short `wire-cell` run that only loads all plugins, e.g. `-p WireCellGen -p WireCellSigProc ...` with an empty config.
7. **Record** results in this doc (versions, times, warnings, any patch
   needed) and commit to wct-ci. Commit the build repo changes on its local
   branch only.

Watch for: new gcc 13 / clang 14 warnings promoted by `-Werror` in code that
is new since 0.37.0 (the most likely failure), and libtorch's bundled fmt v10
colliding with fmt v11 (already worked around in `build_wirecell.sh`).

## Out of scope

- Unit tests (`wcb --alltests`, i.e. `WANT_TESTS`), gen/sigproc validation:
  covered by the `run-ci.sh` comparison, not by this packaging check (see open question 2).
- debug builds, `c15`, publishing to scisoft/cvmfs.

## Decisions

1. gcc qualifiers: both e26 (production) and e28 (newest), plus c14.
2. No unit tests during the build (`WANT_TESTS` off): build, install, smoke test only.
3. Build repo: local branch `v0_38.x`, commit `113bfc3` (version bump +
   `run-prof-builds.sh`), not pushed to cdcvs.

## Results

Build repo branch `v0_38.x`: `113bfc3` version bump + driver, `051b342`
driver exports `JOBS`, `6a5e6c7` `smoke-test.sh`. Logs in the build repo:
`build-0.38.1-overall.log`, `build_v0_38_1a_<cq>_prof.log`.

| qual | result | build time (4 jobs) | notes |
|---|---|---|---|
| e26 prof | **OK**, installed + declared | 1h06m build, 67 min total | 846 tasks; 20 libs incl. Pytorch, Triton; smoke test passes |
| e28 prof | **FAIL** at task 559/845 | 48 min | gcc 13 `-Werror=dangling-reference`, `clus/test/doctest_wpid_params_fallback.cxx:46,50,54,58` |
| c14 prof | **FAIL** at task 140/508 | 6 min | clang `-Werror,-Wc++20-attribute-extensions`: `[[unlikely]]` in `clus/inc/WireCellClus/PRGraph.h:358,372`, `PRShower.h:422` |

waf stops at the first failing tasks, so e28 and c14 may have more errors
past these points.

### The two source errors

- **c14:** WCT builds as C++17 (wscript default), and `[[likely]]`/`[[unlikely]]`
  are C++20. clang warns (`-Wc++20-attribute-extensions`), `-Werror` makes it
  fatal. gcc accepts it silently in C++17, and e28 builds as C++20, so only
  clang fails. These are the only three uses in the tree. Real portability
  bug; fix upstream by dropping the attributes (or a C++17-safe macro).
- **e28:** `const auto& t = Facade::resolve_wpid_params(p, WirePlaneId(...), fb);`.
  The function returns a reference into the map `p`, so nothing dangles;
  gcc 13's `-Wdangling-reference` heuristic fires because a temporary
  `WirePlaneId` is passed by const reference. False positive, but fatal under
  `-Werror`. Fix: copy (`const auto t = ...`) or name the key. Test code only.

### Memory and parallelism

- `wcb build` ignores `CETPKG_J`: the shim passes `--jobs` only to
  `wcb configure`, and waf's build takes its job count from `$JOBS`, else the
  number of online CPUs (16 here; `taskset` does not change it). The first
  three attempts (`CETPKG_J` = 8, 5, 3) all ran 16 compiles and were
  OOM-killed at the 15 GB cap about 5 min in. `run-prof-builds.sh` now
  exports `JOBS`. `run-e26-c14-prof.sh` still has the problem (0.37.0 was
  probably built with 16 jobs).
- 0.38.1 `clus/` compiles are heavy at `-O3 -g` (gcc 12): peak RSS
  `TrackFitting.cxx` 3.7 GB, `NeutrinoShowerClustering.cxx` 3.0 GB,
  `TaggerCheckNeutrino.cxx` 2.8 GB, `doctest_clus_knob_defaults.cxx` 2.6 GB,
  `MultiAlgBlobClustering.cxx` 2.6 GB. With `JOBS=8` the build hit 15 GB;
  `JOBS=4` peaked at about 13 GB. Rule of thumb: about 4 jobs per 15 GB.

### Smoke test (e26)

`./in-sl7.sh ./smoke-test.sh e26 <log>`: UPS setup OK, `ldd` finds no missing
libraries for `wire-cell` and all 19 `libWireCell*.so`, all 19 plugins load,
an empty Pgrapher runs, rc 0.

### Next

- Report the two errors upstream (issue or PR on wire-cell-toolkit).
- To finish e28/c14 locally: add the two fixes as in-script patches in
  `build_wirecell.sh` (like the existing `ClusterArrays.cxx` one) and rebuild
  e28 and c14 (about 50 + 40 min at 4 jobs), then smoke test them.

## 0.38.2 (2026-11-24)

Decision (user): fix the code in WCT, not with build-script patches; push to
`master` and `0.38.x`; release 0.38.2 once all three qualifiers compile;
memory cap raised to 26 GB.

**Source fixes** (finding all of them: resumed the failed 0.38.1 build trees
with `wcb build -k`, two passes):

| file | compiler | problem | fix |
|---|---|---|---|
| `clus/inc/WireCellClus/PRGraph.h`, `PRShower.h` | clang 14 | `[[unlikely]]` is C++20 | dropped |
| `clus/src/CheckSTM_Michel.cxx`, `NeutrinoEnergyReco.cxx` | clang 14 | lambda captures a structured binding (not C++17) | `.first`/`.second` |
| `hio/src/Tensors.cxx` | clang 14 | `-Wsometimes-uninitialized` (`raise<>` not `[[noreturn]]`) | initialise `dtype` |
| `aux/src/ClusterArrays.cxx` | gcc 13 | `-Wdangling-reference` via multi_array proxy | copy |
| `clus/test/doctest_wpid_params_fallback.cxx` | gcc 13 | `-Wdangling-reference` (false positive) | copy |
| `util/test/doctest-configuration.cxx` | gcc 13 | `[[nodiscard]]` `std::hash` result discarded | `(void)` |

**WCT** (clone `/exp/dune/app/users/yuhw/wct-pr-testing/wct-0.38.2`):
- `0.38.x`: `8e664a47`, `07f3f919` (fixes), `5997d893` "Set version to 0.38.2"
  (`waft/release 0.38.2`), tag `0.38.2` (object `3ec40a33`).
- `master`: same fixes cherry-picked, `ecb239cd`, `f604f815`; source equals
  the tag except `version.txt`. Pushed directly (master needs no reviews).
- Release: https://github.com/WireCell/wire-cell-toolkit/releases/tag/0.38.2

**Build repo** (branch `v0_38.x`, pushed to cdcvs origin 2026-11-25 at `c494a5b`, incl. a `.gitignore` for logs): `3a484a8` drops the
in-script `sed` source patches (`NeutrinoEnergyReco`, `QuickHull`,
`ClusterArrays`), `pkgver=v0_38_2` (no letter: no local patches),
`bootstrap.sh` honours `WIRECELL_SOURCEURL` (used to bootstrap from the local
tag before pushing), `run-prof-builds.sh` `CLEAN_BUILD=1`.

**Verification** before pushing: SSI build of the local `0.38.2` tag from
scratch, no source patches, release flags, `JOBS=6`, 8 cores, 26 GB cap
(peak 14.7 GB):

| qual | tasks | build | install | smoke test |
|---|---|---|---|---|
| e26 prof | 846/846 | 47 min | OK | OK, 19 plugins |
| e28 prof | 846/846 | 48 min | OK | OK, 19 plugins |
| c14 prof | 830/830 | 33 min | OK | OK, 18 plugins (no libtorch) |

Installs: `/exp/dune/app/users/yuhw/products/wirecell/v0_38_2/Linux64bit+3.10-2.17-{e26,e28,c14}-prof`.
To free quota, the v0_38_1a build trees (21 GiB) were deleted and the 0.38.2
build trees removed after each install; the v0_38_1a e26 install remains.

## SciSoft feedback (2026-11-28): use spdlog's built-in fmt

SciSoft (Lynn Garren) cannot use an external fmt: per Redmine #30691,
larwirecell picked up libtorch's bundled fmt 10.1 headers ahead of external
fmt v11 and failed to link against a `libspdlog` built with `fmt::v11`.
LArSoft (`v10_20_09_03` and later) uses `spdlog v1_14_1b` with its built-in
fmt 10.2.1; wirecell `v0_37_1a` on cvmfs is built that way. Our 0.38.2 test
builds used the external-fmt shim (wirecell itself links fine because the
shim hides libtorch's `include/fmt`; downstream packages can't).

WCT 0.38's `Spdlog.h` `#error`s without `SPDLOG_FMT_EXTERNAL` (1387e712).
Proposal (restore built-in fmt support in WCT, 0.38.3; rebase shim on its
master `v0_37_1a`; validate e26/e28/c14 plus a larwirecell build) and
questions for Brett: https://github.com/WireCell/wire-cell-toolkit/issues/553

## 0.38.2 with spdlog's built-in fmt (Lynn's setup), 2026-11-28

Build repo branch `v0_38_2-builtin-fmt` (local, from shim master `v0_37_1a`):
`c8a9875` (`v0_38_2a`, `patch/wirecell-0.38.2.patch` = `Spdlog.h` only:
bundled `core.h`/`args.h` instead of the `#error`, bundled `ostream.h`; plus
our driver, smoke test, `.gitignore`, `WIRECELL_SOURCEURL`), `1949b81`
(`root v6_28_12` for e26/c14: `root v6_30_06` exists on cvmfs only for e28;
LArSoft v11 and wirecell `v0_37_1a` are e28-only). Source: public tag 0.38.2.

Limits: all 16 cores, `JOBS=8`, scope `MemoryMax=25G` (user: keep the node
below 95%). Peak 19.9 GB scope, 62% node memory.

| qual | spdlog | root | build | smoke test | fmt symbols |
|---|---|---|---|---|---|
| e26 prof | v1_14_1b | v6_28_12 | OK, 45 min | OK, 19 plugins | `fmt::v10` only, no libfmt |
| e28 prof | v1_14_1b | v6_30_06 | OK, 45 min | OK, 19 plugins | `fmt::v10` only, no libfmt |
| c14 prof | v1_14_1b | v6_28_12 | OK, 32 min | OK, 18 plugins (no libtorch) | `fmt::v10` only, no libfmt |

So 0.38.2 compiles with spdlog's bundled fmt 10.2.1 under the release
`-Werror` flags; the only WCT change needed is the `Spdlog.h` one proposed in
WireCell/wire-cell-toolkit#553. Not yet done: building larwirecell against it.
Installs: `/exp/dune/app/users/yuhw/products/wirecell/v0_38_2a/`.

## WCT PR #554 (Brett: allow spdlog bundled fmt again), 2026-11-30

PR head `14c45269` (master `f604f815` + PR), built as local tag `0.38.3` from
scratch clone `/exp/dune/app/users/yuhw/wct-pr-testing/pr554-src`; shim =
worktree `/exp/dune/app/users/yuhw/wct-pr-testing/ssi-pr554` of
`v0_38_2-builtin-fmt` with `pkgver=v0_38_3pr554` and the patch-file step
removed (uncommitted). spdlog v1_14_1b built-in fmt, no source patches,
release flags. 16 cores, `JOBS=8`, scope `MemoryMax=25G`: scope peak 23.7 GB,
**node peaked at 94%** (other users' load grew) -- use ~22 GB / 7 jobs next time.

| qual | root | build | smoke test |
|---|---|---|---|
| e26 prof | v6_28_12 | OK, 52 min | OK, 19 plugins, `fmt::v10` only |
| e28 prof | v6_30_06 | OK, 45 min | OK, 19 plugins, `fmt::v10` only |
| c14 prof | v6_28_12 | OK, 33 min | OK, 18 plugins, `fmt::v10` only |

Review: no blocking issues. Draft PR comment: `docs/pr554-review-comment.md`
(not posted). With #554 merged, a 0.38.3 release needs no shim patch file.

## WCT 0.38.3 released (2026-11-30)

- PR #554 review posted (https://github.com/WireCell/wire-cell-toolkit/pull/554#issuecomment-7293562431),
  then merged on `master` (merge `ce94a478`, pinned to the tested head `14c45269`).
- `0.38.x`: #554 cherry-picked (`3195f0a9`), `waft/release 0.38.3` -> `00a89a95`,
  tag `0.38.3` (object `1d65768a`). Source identical to the tested PR head and
  to master except `version.txt`, so the PR #554 test builds (e26/e28/c14, no
  patches, built-in fmt) stand for the release; not rebuilt from the tag.
- Release: https://github.com/WireCell/wire-cell-toolkit/releases/tag/0.38.3
- Shim: branch `v0_38_3` pushed to cdcvs (`e0f3258`), a fast-forward of
  SciSoft master `v0_37_1a`: spdlog v1_14_1b built-in fmt, no fmt product,
  root v6_30_06 (e28) / v6_28_12 (e26, c14), `pkgver=v0_38_3`, no patch file.
  Config identical to the tested `ssi-pr554` worktree except `pkgver`.
  Bootstrap from the public tag checked. The older `v0_38.x` branch on cdcvs
  (external fmt) is superseded.

## larwirecell (PR #67) against wirecell v0_38_3, 2026-11-30

- wirecell `v0_38_3` e28:prof built with the pushed shim branch `v0_38_3`
  from the public tag (50 min, `JOBS=7`, `MemoryMax=22G`; peak 19 GB, node 52%).
- larwirecell PR #67 (`c7f4a4e`, `wcls-wires`), only change: `ups/product_deps`
  `wirecell v0_38_1` -> `v0_38_3`. mrb dev area
  `/exp/dune/app/users/yuhw/wct-pr-testing/larwirecell-v0_38_3` on `larsoft v11_00_00`
  e28:prof (larevt/larsim v11_00_00); `mrbsetenv` picked `wirecell v0_38_3`
  (our products) and `spdlog v1_14_1b`. Scripts: `docs/larwirecell-v0_38_3/`.
- `mrb i`: **SUCCESS**, 0 compiler warnings.
- Libraries reference only `fmt::v10` (3 undefined, from libspdlog), no
  `fmt::v11`, no libfmt. `ldd`: nothing missing.
- `lar --print-description` loads WireCellToolkit, WireCellNoiseFilter,
  WireSchemaFileWriter (modules), WireSchemaService, WCLS (tool);
  `wire-cell` loads WireCellLarsoft, WireCellAIML, WireCellQLMatch: rc 0.

So the link failure of the external-fmt setup (Redmine #30691) does not occur
with built-in fmt. Not run: an actual lar job with data.

To free quota, the e26/c14 flavors of the `v0_38_3pr554` test product were
removed (e28 kept).
