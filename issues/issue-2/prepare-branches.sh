#!/usr/bin/env bash
# Build the local repo and branches used to CI-test WCT PR #541 here.
#
# Master cannot build against the UPS spdlog in this env (Spdlog.h #errors
# without SPDLOG_FMT_EXTERNAL), so both sides carry a test-only shim that
# falls back to spdlog's bundled fmt.
#
#   ci/master-shim        = upstream master + shim              (reference)
#   ci/pr541-merged-shim  = upstream master + merge PR + shim   (target)
#
# usage: prepare-branches.sh [REPO_DIR] [PR_NUMBER]
set -euo pipefail

repo="${1:-/exp/dune/app/users/yuhw/wct-pr-testing/pr541-repo}"
pr="${2:-541}"
upstream=https://github.com/WireCell/wire-cell-toolkit
gitci=(git -c user.name=wct-ci -c user.email=wct-ci@example.invalid)

rm -rf "$repo"
git clone -q "$upstream" "$repo"
cd "$repo"
git fetch -q "$upstream" master:upstream-master "refs/pull/$pr/head:pr-$pr"

git checkout -q -b ci/master-shim upstream-master
python3 - <<'EOF'
p = 'util/inc/WireCellUtil/Spdlog.h'
s = open(p).read()
old = '#else\n#error WCT requires SPDLOG to be compiled against external fmtlib\n#endif'
new = ('#else\n// wct-ci local shim: UPS spdlog here uses its bundled fmt\n'
       '#include <spdlog/fmt/bundled/core.h>\n#include <spdlog/fmt/bundled/args.h>\n#endif')
assert old in s, 'Spdlog.h no longer has the expected #error block'
open(p, 'w').write(s.replace(old, new))
EOF
"${gitci[@]}" commit -qam "wct-ci shim: allow bundled-fmt spdlog (local test only)"

git checkout -q -b "ci/pr$pr-merged-shim" upstream-master
"${gitci[@]}" merge -q --no-edit "pr-$pr"
"${gitci[@]}" cherry-pick ci/master-shim >/dev/null

git log --oneline -1 upstream-master
git log --oneline -1 "pr-$pr"
git branch --list 'ci/*'
