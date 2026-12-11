#!/bin/bash
# run a command in the SL7 container (dunebuild: no /pnfs bind)
exec /cvmfs/oasis.opensciencegrid.org/mis/apptainer/current/bin/apptainer exec --ipc --pid \
  -B /cvmfs,/exp,/nashome,/opt,/run/user,/etc/hostname,/etc/hosts,/etc/krb5.conf \
  /cvmfs/singularity.opensciencegrid.org/fermilab/fnal-dev-sl7:latest /bin/bash -c "$*"
