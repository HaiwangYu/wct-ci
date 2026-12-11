#!/bin/bash
# usage (inside SL7): jsonnet-test.sh <develop|pr217>
# Dump the 1x8x6 30deg sim_nfsp block, compile its jsonnet as WCLS would
# (params -> --ext-str, structs -> --ext-code), save the JSON.
v=$1; W=/exp/dune/data/users/yuhw/wct-pr-testing/dunereco-217-test; O=$W/jsonnet/$v
source $W/env.sh $v || exit 9
mkdir -p $O && cd $O
printf '#include "wirecell_dune.fcl"\nblk: @local::dune10kt_dunefd_vertdrift_1x8x6_3view_30deg_sim_nfsp\n' > blk.fcl
fhicl-dump blk.fcl > blk.dump 2>&1 || { echo "fhicl-dump failed"; tail blk.dump; exit 8; }
python3 - blk.dump > args.txt <<'PY'
import sys, re
txt = open(sys.argv[1]).read()
def block(name):
    m = re.search(r'\b%s:\s*\{' % name, txt); i = m.end(); d = 1; j = i
    while d: d += {'{':1,'}':-1}.get(txt[j],0); j += 1
    return txt[i:j-1]
for sec, flag in (('params','--ext-str'), ('structs','--ext-code')):
    for line in block(sec).splitlines():
        m = re.match(r'\s*(\w+):\s*(.+?)\s*$', line)
        if not m: continue
        k, val = m.groups()
        if flag == '--ext-str': val = val.strip('"')
        print(flag); print('%s=%s' % (k, val))
PY
cfg=$(python3 -c "import re;t=open('blk.dump').read();print(re.search(r'configs:\s*\[\s*\"([^\"]+)\"',t).group(1))")
J=(); IFS=: read -ra P <<< "$WIRECELL_PATH"; for ((i=${#P[@]}-1; i>=0; i--)); do J+=(-J "${P[i]}"); done  # jsonnet: right-most -J wins; WCT: first in WIRECELL_PATH wins
mapfile -t A < args.txt
echo "config: $cfg; process_mode: $(grep -A1 -x -- '--ext-str' args.txt | grep '^process_mode=')"
jsonnet "${J[@]}" "${A[@]}" "$(for p in "${P[@]}"; do [ -f "$p/$cfg" ] && echo "$p/$cfg" && break; done)" > cfg.json 2> jsonnet.err
echo "jsonnet rc=$? ; $(wc -c < cfg.json) bytes"; head -3 jsonnet.err
