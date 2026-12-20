# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/sura19/rle-entry/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/sura19/rle-entry/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Entry for the make.fun bounty "Fastest Run-Length Encoder". `main.py`
(Python 3.13, standard library only) reads the single test file from
`/input/<id>.in` (honouring `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`
when set) and writes the run-length encoding to `/output/<id>.out`:
each maximal run of lowercase letters becomes the letter followed by
its decimal length, with no separators (`aaabbc` → `a3b2c1`).

## Method

Instead of looping over letters in Python, the input is treated as one
big little-endian integer so CPython's C big-int arithmetic processes
every byte position in parallel:

- `X ^ (X >> 8)` is zero exactly at positions where a run continues,
  which yields 0/1 byte masks for run ends, continuations, and starts.
- Repeatedly AND-ing shifted copies of the continuation mask gives,
  for each position, whether its run is longer than k; summing those
  masks onto `'1'` bytes produces the length digit at every run start
  (runs too long for one digit get a `:` placeholder).
- Zeroing every non-start position, interleaving letters with digits,
  and deleting the zero bytes with `bytes.translate` compacts the
  answer in C. Placeholder runs are then expanded to their real
  length, measured by binary search with `bytes.startswith`.

Two fast paths cover the extremes: a single run is answered directly,
and inputs with very few runs are measured run by run instead of
compacting a mostly-zero table. When only a few runs reach length 5,
the digit loop stops early and those runs go through the placeholder
path. The program is deterministic and uses no network.
