#!/bin/zsh
# Mutation check of the RW1 fix (487adb4): each mutant is a fresh copy of the branch tree without its .venv,
# so the test process imports the mutated abx/cli.py (printed per run).
S=$1
mut() { name=$1; shift
  rm -rf $S/mut && mkdir $S/mut && cp -R $S/tree-branch/abx $S/mut/abx && rm -rf $S/mut/abx/.venv
  for pair in "$@"; do from=${pair%%|||*}; to=${pair##*|||}
    python3 -I -c 'import sys; p,a,b=sys.argv[1:]; s=open(p).read(); assert s.count(a)==1, a; open(p,"w").write(s.replace(a,b))' \
      $S/mut/abx/abx/cli.py "$from" "$to"; done
  echo "## mutant $name"
  (cd $S/mut/abx && uv run -q python -c "
import pytest, abx.cli
print('imports', abx.cli.__file__)
print('lines', [l.strip() for l in open(abx.cli.__file__) if 'sent = ' in l or 'domain = status' in l])
pytest.main(['-q','-p','no:cacheprovider','tests/test_status.py','tests/test_pace.py'])
" < /dev/null 2>&1 | grep -E '^imports|^lines|^FAILED|passed|failed')
  echo; }
D_NEW='pace.domain_of(url) if url else self.domain'; D_OLD='pace.domain_of(url) or self.domain'
S_NEW='sent = domain and not restored'; S_OLD='sent = not restored'
mut M0-unmutated-branch
mut M1-old-fallback-only "$D_NEW|||$D_OLD"
mut M2-sent-without-domain-only "$S_NEW|||$S_OLD"
mut M3-both-lines-as-main "$D_NEW|||$D_OLD" "$S_NEW|||$S_OLD"
