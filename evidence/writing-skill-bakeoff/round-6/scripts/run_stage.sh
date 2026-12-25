#!/bin/bash
# Run a stage's calls, at most 6 at once. Usage: run_stage.sh ROUND_DIR CLEAN_DIR stage1|stage2   (ROUND_DIR absolute)
R=$1; clean=$2; stage=$3; J=$R/runs/jobs-$stage.txt; mkdir -p $R/runs; : > $J
arms="A0 A3 A4 B1"; [ $stage = stage2 ] && arms="B3"
for run in 1 2; do for a in $arms; do
  echo "fable-default $a-r$run fable" >> $J; echo "opus-default $a-r$run opus" >> $J
done; done
xargs -P 6 -L 1 $R/scripts/run_one.sh $R $clean < $J
echo "$(date +%T) $stage done"
