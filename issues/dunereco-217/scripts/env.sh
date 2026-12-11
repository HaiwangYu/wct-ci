# usage (inside SL7): source env.sh <develop|pr217>
shopt -s expand_aliases
source /cvmfs/dune.opensciencegrid.org/products/dune/setup_dune.sh >/dev/null 2>&1
setup dunesw v11_01_00d00 -q e28:prof || { echo "setup dunesw failed"; return 1; }
W=/exp/dune/data/users/yuhw/wct-pr-testing/dunereco-217-test
export FHICL_FILE_PATH=$W/fcl-$1:$FHICL_FILE_PATH
echo "variant=$1 dunereco=$(ups active | awk '$1=="dunereco"{print $2}') larwirecell=$(ups active | awk '$1=="larwirecell"{print $2}') wirecell=$(ups active | awk '$1=="wirecell"{print $2}')"
