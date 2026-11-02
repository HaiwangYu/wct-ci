#!/bin/bash
# Run the PDVD standalone sim+SP+DNN-ROI check in a fresh run directory.
# Usage: run.sh <label> [wire-cell -A/--tla-code args ...]
#   run.sh torch3  -A dnnroi_flavor=3ch -A nticks=6000
#   run.sh triton3 -A dnnroi_flavor=3ch -A nticks=6000 -A inference_service=TritonService
# Must run inside the SL7 container (in-gpvm-sl7.sh).
set -uo pipefail
W=/exp/dune/data/users/yuhw/wct-ci/dune/protodunevd-triton
label=$1; shift
set +u; source $W/setup.sh >/dev/null 2>&1; set -u
out=$W/runs/$label; rm -rf $out; mkdir -p $out/dump; cd $out
cfg=pgrapher/experiment/protodunevd/wct-sim-check-dnnsp.jsonnet
echo "label=$label  args=$*  dunesw=$DUNESW_VERSION wirecell=$WIRECELL_VERSION" | tee run.info
{ echo "$@"; git -C /exp/dune/app/users/yuhw/dunereco rev-parse --short HEAD; git -C /exp/dune/app/users/yuhw/dunereco diff --stat; } >> run.info
/usr/bin/time -v wire-cell -l stdout -L debug -C elecGain=14 -C Nbit=14 "$@" -c $cfg > wct.log 2> time.log
rc=$?
echo "exit=$rc" | tee -a run.info
grep -E "Elapsed|Maximum resident" time.log | tee -a run.info
exit $rc
