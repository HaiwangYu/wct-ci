# Environment for the PDVD Triton study.  Source inside the SL7 container.
source /cvmfs/dune.opensciencegrid.org/products/dune/setup_dune.sh
setup dunesw v10_26_00d05 -q e26:prof
# Local dunereco jsonnet (branch protodunevd-triton) via the symlink farm,
# ahead of the release copy.
export WIRECELL_PATH=/exp/dune/app/users/yuhw/wire-cell-cfg:$WIRECELL_PATH
# Local TorchScript models (ts-model/unet-l23-cosmic500-e50.ts = Triton dnn_roi_PDVD).
export WIRECELL_PATH=/exp/dune/data/users/yuhw/wct-ci/dune/protodunevd-triton/models:$WIRECELL_PATH
