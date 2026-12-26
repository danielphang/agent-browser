// Review lens: does the head's wait expression keep every match main makes?
// main:  P.includes(W)
// head:  (' ' + P + ' ').replace(/\s+/g, ' ').includes(W.replace(/\s+/g, ' '))
// Random page texts P and wanted strings W over an alphabet heavy in whitespace (U+00A0, \n, \t, U+FEFF, U+001F, U+0085).
const A = ['a', 'b', '$', '4', ' ', ' ', ' ', '\n', '\t', '﻿', '\x1f', '\u0085', ' '];
const pick = n => Array.from({length: n}, () => A[Math.floor(Math.random() * A.length)]).join('');
const head = (P, W) => (' ' + P + ' ').replace(/\s+/g, ' ').includes(W.replace(/\s+/g, ' '));
let trials = 0, mainHits = 0, lost = [];
for (let i = 0; i < 200000; i++) {
  const P = pick(1 + Math.floor(Math.random() * 12));
  const s = Math.floor(Math.random() * P.length), e = s + Math.floor(Math.random() * (P.length - s + 1));
  const W = Math.random() < 0.7 ? P.slice(s, e) : pick(1 + Math.floor(Math.random() * 5));
  trials++;
  if (P.includes(W)) { mainHits++; if (!head(P, W)) lost.push([P, W]); }
}
console.log(JSON.stringify({trials, mainHits, lostByHead: lost.length, examples: lost.slice(0, 5)}));
process.exit(lost.length ? 1 : 0);
