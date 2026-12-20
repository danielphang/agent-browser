#!/bin/bash
# #165 r4 verifier: the V1/V2 (B1/B2) shapes, the r1 fold point, the rvf1 edge points and the merged role rows,
# on main (git archive origin/main abx, $1) and the branch HEAD (abx/, $2), same tools, DPR 1 and 2.
# Ports: frame_edge 9341, clip_shapes 9342, role_rows 9343, edge_click 9345, fold_click 9346 (headless, data: pages).
MAIN=$1; HEAD=$2; T=$(dirname "$0")
for dpr in 1 2; do
  for tool in frame_edge clip_shapes edge_click; do
    for side in main branch; do
      A=$MAIN; [ $side = branch ] && A=$HEAD
      echo "### $tool dpr $dpr $side"
      uv run --project "$HEAD" python -I "$T/$tool.py" "$A" $dpr; echo "exit=$?"
    done
  done
done
