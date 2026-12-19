Earlier runs of repro_carousel.py, kept so the final runs are not read as the only ones.
try1: the carousel flipped every 150 ms between two texts; settle's 0.3 s polls saw the same text each time (aliasing, inferred),
      so settle never reported 'cycling'. iframe beforeunload 1.5 s, 2 runs per tree.
try2: random 40-160 ms flips through three texts, beforeunload 1.5 s, 2 runs per tree:
      no cycling line in 3 of 4 runs. Branch 2/2 and main run 1 printed the page gone back to; main run 2 printed the
      page left with the cycling line. Settle probably had not stopped on the carousel within the 1.5 s hold (inferred).
Final (../carousel-*.txt): beforeunload 3 s so settle has time to stop on the carousel, 3 runs per tree.
