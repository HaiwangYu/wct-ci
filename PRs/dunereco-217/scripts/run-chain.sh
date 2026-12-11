#!/bin/bash
# Minimal chain for DUNE/dunereco#217 (inside SL7):
#   gen (1 GENIE nu) -> g4 -> standard detsim with develop and with develop+PR wirecell_dune.fcl
W=/exp/dune/data/users/yuhw/wct-pr-testing/dunereco-217-test; R=$W/run; cd $R
step() { local v=$1 name=$2; shift 2; ( source $W/env.sh $v >/dev/null; s=$SECONDS; "$@" > $R/$name.log 2>&1; rc=$?; echo "$name rc=$rc ($((SECONDS-s)) s)" ); }
[ -f gen.root ] || step develop gen  taskset -c 2 lar -c prodgenie_nu_dunevd10kt_1x8x6_3view_30deg.fcl -n 1 -o gen.root
[ -f g4.root ]  || step develop g4   taskset -c 2 lar -c standard_g4_dunevd10kt_1x8x6_3view_30deg.fcl -s gen.root -n 1 -o g4.root
step develop detsim-develop taskset -c 2 lar -c standard_detsim_dunevd10kt_1x8x6_3view_30deg.fcl -s g4.root -n 1 -o detsim-develop.root &
step pr217   detsim-pr217   taskset -c 3 lar -c standard_detsim_dunevd10kt_1x8x6_3view_30deg.fcl -s g4.root -n 1 -o detsim-pr217.root &
wait
[ -f detsim-pr217.root ] && step pr217 eventdump-pr217 lar -c eventdump.fcl -s detsim-pr217.root -n 1
echo CHAIN-DONE
