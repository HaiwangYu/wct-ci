#!/bin/bash
# Load-test the installed larwirecell: ldd + lar --print-description (dlopen of each plugin).
shopt -s expand_aliases
source /cvmfs/larsoft.opensciencegrid.org/setup_larsoft.sh >/dev/null 2>&1
D=$(cd "$(dirname "$0")" && pwd -P)
export PRODUCTS=$D/localProducts_larsoft_v11_00_00_e28_prof:/exp/dune/app/users/yuhw/products:$PRODUCTS
v=$(ls $D/localProducts_larsoft_v11_00_00_e28_prof/larwirecell | grep -v version | head -1)
setup larwirecell $v -q e28:prof || { echo SETUP-FAILED; exit 9; }
echo "larwirecell $v; $(ups active | grep -E '^(wirecell|spdlog) ' | awk '{print $1, $2}' | tr '\n' ' ')"
L=$LARWIRECELL_LIB; [ -d "$L" ] || L=$(dirname $(ls $D/localProducts*/larwirecell/$v/slf7*/lib/libWireCellLarsoft.so))
echo "ldd 'not found': $(ldd $L/*.so | grep -c 'not found')"
for p in WireCellToolkit WireCellNoiseFilter WireSchemaFileWriter WireSchemaService WCLS; do
  out=$(lar --print-description $p 2>&1); rc=$?
  if echo "$out" | grep -qiE "undefined symbol|cannot open|failed|exception"; then echo "$p: LOAD ERROR rc=$rc"; echo "$out" | grep -iE "undefined symbol|cannot open|failed|exception" | head -3
  else echo "$p: loaded (rc=$rc), $(echo "$out" | grep -m1 -E 'module_type|service_type|tool_type|provider' | sed 's/^ *//')"; fi
done
# WCT-side: larwirecell's WCT component libraries loaded by wire-cell's plugin manager
echo '[{type: "Pgrapher", data: {edges: []}}]' > /tmp/lwc-empty-$$.jsonnet
wire-cell -l stdout -L info -p WireCellGen -p WireCellSigProc -p WireCellPgraph -p WireCellLarsoft -p WireCellAIML -p WireCellQLMatch -a Pgrapher -c /tmp/lwc-empty-$$.jsonnet > /tmp/lwc-wc-$$.log 2>&1
echo "wire-cell with WireCellLarsoft/AIML/QLMatch plugins: rc=$?"; grep -iE "error|fail|undefined" /tmp/lwc-wc-$$.log | head -3; rm -f /tmp/lwc-empty-$$.jsonnet /tmp/lwc-wc-$$.log
