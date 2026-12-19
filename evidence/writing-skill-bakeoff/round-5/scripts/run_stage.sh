#!/bin/bash
# Run a stage's calls, at most 6 at once. Usage: run_stage.sh ROUND_DIR stage1|stage2
R=$1; stage=$2; J=$R/runs/jobs-$stage.txt; mkdir -p $R/runs; : > $J
if [ $stage = stage1 ]; then
  for run in 1 2; do
    for a in A0 A1 A2 A3 A4 A5; do echo "fable-default $a-r$run fable default" >> $J; done
    for a in A0 A1 A3 A4; do
      echo "fable-low $a-r$run fable low" >> $J; echo "fable-high $a-r$run fable high" >> $J; echo "opus-default $a-r$run opus default" >> $J
    done
  done
else
  for run in 1 2; do for a in A6 A7 A8; do echo "fable-default $a-r$run fable default" >> $J; done; done
fi
xargs -P 6 -L 1 $R/scripts/run_one.sh $R < $J
echo "$(date +%T) $stage done"
