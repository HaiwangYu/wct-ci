#!/bin/bash
# Build larwirecell (mrb) against larsoft v11_00_00 e28:prof and a locally
# built wirecell from /exp/dune/app/users/yuhw/products.  Run inside SL7:
#   .../build-framework-wirecell-ssi-build/in-sl7.sh ./build-larwirecell.sh [setup-only]
shopt -s expand_aliases
source /cvmfs/larsoft.opensciencegrid.org/setup_larsoft.sh >/dev/null 2>&1
export PRODUCTS=/exp/dune/app/users/yuhw/products:$PRODUCTS
D=$(cd "$(dirname "$0")" && pwd -P); cd "$D" || exit 9
setup mrb || { echo "setup mrb failed"; exit 8; }
export MRB_PROJECT=larsoft
[ -d srcs ] || mrb newDev -v v11_00_00 -q e28:prof -f || exit 7
source localProducts_larsoft_v11_00_00_e28_prof/setup || exit 6
[ -d srcs/larwirecell ] || mv larwirecell-src srcs/larwirecell || exit 5
cd srcs && mrb uc >/dev/null || exit 4
[ "$1" = setup-only ] && { echo "dev area ready: $MRB_TOP"; exit 0; }
cd "$MRB_BUILDDIR" && mrbsetenv || exit 3
echo "wirecell: $(ups active | grep '^wirecell')"
echo "spdlog:   $(ups active | grep '^spdlog')"
mrb i -j"${JOBS:-7}"
echo "mrb rc=$?"
