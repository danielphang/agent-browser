#!/bin/bash
# usage: proof.sh <abx project dir> <label>  -- the issue's Done-when through drive.sh on roleframes.html and its ?only= pages
D=$(dirname "$0")
P_ABX=$1; LABEL=$2
echo "# loadavg: $(sysctl -n vm.loadavg)"
for pg in "roleframes.html region app none object embed" "roleframes.html?only=object object" "roleframes.html?only=embed embed"; do
  set -- $pg; echo "########## $1"; "$D/drive.sh" "$P_ABX" "$LABEL" "$@"
done
