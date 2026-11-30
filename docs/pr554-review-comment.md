<!-- DRAFT for https://github.com/WireCell/wire-cell-toolkit/pull/554 -- not posted -->

<!-- Human preamble: edit this section on GitHub. -->
### Notes from Haiwang

_(to be added)_

---

### AI-assisted review (Claude Code)

This section was generated with Claude Code. It read the change and built the PR head with the Fermilab UPS/SSI build shim in the configuration LArSoft uses.

**What was tested**

- PR head `14c45269` (master `f604f815` + this PR), built as a numbered release (`0.38.3`, local tag only) so the release flags `-Werror -Wall -pedantic` are on.
- SSI shim = SciSoft master (`v0_37_1a`) setup: `spdlog v1_14_1b` with its built-in fmt (10.2.1), no `fmt` product, no `-DSPDLOG_FMT_EXTERNAL`, libtorch v2_1_1b include dir passed as-is. **No source patches** (the `Spdlog.h` patch SciSoft carried for 0.37.x is dropped).
- SL7, full `wcb build` (tests built) + `install`, then a smoke test of each installed flavor: UPS `setup`, no missing shared libraries, all plugins load, an empty Pgrapher job runs.

**Results**

| qual | root | build | smoke test |
|---|---|---|---|
| e26 prof (gcc 12.1) | v6_28_12 | OK | OK, 19 plugins |
| e28 prof (gcc 13.1) | v6_30_06 | OK | OK, 19 plugins |
| c14 prof (clang 14.0.6) | v6_28_12 | OK | OK, 18 plugins (no libtorch for c14) |

All WCT libraries reference only `fmt::v10` symbols (spdlog's bundled fmt) and none links `libfmt`, i.e. the same arrangement as the LArSoft `v10_20_09_03`+ stack.

**Review**

The `Spdlog.h` logic matches the cvmfs products: `spdlog v1_9_2` (fmt 8.0.1) and `v1_14_1b` (fmt 10.2.1) both ship `fmt/bundled/args.h` and `fmt/ostr.h` and leave `SPDLOG_FMT_EXTERNAL` undefined in `tweakme.h`, so the bundled branch is chosen with no extra flags. The external-fmt `spdlog v1_14_1` also leaves it undefined and has no bundled dir, so that setup needs `-DSPDLOG_FMT_EXTERNAL` from the build (pkg-config / CMake provide it; a plain waf build has to pass it in `CXXFLAGS`). The `fmt::runtime(...)` changes look right and are needed for C++20 compile-time format checking.

Minor, no change needed:
- `README.org` now says "SPDLOG 1.9.0 or newer (with either external or bundled fmt 8.0 or newer)", but the same list still has a separate "fmt 9" line. One of the two could be updated so they agree.
- The PR text mentions an explicit waf CLI option for the no-pkg-config case; in practice that means passing `-DSPDLOG_FMT_EXTERNAL` in `CXXFLAGS` (no new waf option is added).
- As noted, the libtorch hazard remains: its own fmt headers win if included before `Spdlog.h`. Fine today since both are fmt 10.

Looks good to merge from our side.
