"""Fastest run-length encoder for lowercase letters.

Method (developed for this entry): treat the whole input as one big
little-endian integer, so every byte position is processed in parallel
by CPython's C big-int arithmetic instead of a per-letter Python loop.

  X       input bytes as an int (byte i = letter i)
  Y       X ^ (X >> 8): byte i is letter[i] ^ letter[i+1], which is 0
          exactly when the run continues, and < 0x80 always (letters
          are a-z), so (Y + 0x7f..) & 0x80.. flags every position
          where a run ends.
  D       0/1 bytes marking run ends;  C = 1 - D marks continuations.
  P_k     byte i is 1 iff the run starting at i has length > k
          (P_1 = C, P_{k+1} = P_k & (C >> 8k)).
  S       digit bytes: '1' + P_1 + ... + P_9, so a run start holds
          its length as one digit, or ':' when the length is >= 10.

Run starts keep (letter, digit); every other position is zeroed.
Interleaving those two byte strings and deleting the zero bytes with
bytes.translate compacts everything to the answer in C.  Placeholder
runs (length >= 10, or >= 5 when there are only a few of them, which
lets the digit loop stop early) are then expanded: if they all share
one length a single replace does it, otherwise each is measured by
binary search with bytes.startswith and spliced in.  Inputs with very
few runs skip the big-int compaction entirely and are measured run by
run with the same binary search.
"""

import os


def encode(data):
    n = len(data)
    if data[:1] * n == data:
        # One single run (also covers the 1-letter input).
        return data[:1] + str(n).encode()

    x = int.from_bytes(data, "little")
    ones = int.from_bytes(b"\x01" * n, "little")

    y = x ^ (x >> 8)
    ends = ((y + ones * 0x7F) & (ones << 7)) >> 7  # 0/1: run ends here
    if ends.bit_count() * 64 < n:
        # Very few runs: measuring each one directly beats compacting
        # a mostly-zero table.
        pieces = []
        pos = 0
        while pos < n:
            letter = data[pos : pos + 1]
            lo, hi = 1, 2
            while pos + hi <= n and data.startswith(letter * hi, pos):
                lo, hi = hi, hi * 2
            if hi > n - pos:
                hi = n - pos + 1
            while lo + 1 < hi:
                mid = (lo + hi) // 2
                if data.startswith(letter * mid, pos):
                    lo = mid
                else:
                    hi = mid
            pieces.append(letter + str(lo).encode())
            pos += lo
        return b"".join(pieces)

    cont = ones ^ ends  # 0/1: same letter follows
    start01 = (ends << 8) | 1  # 0/1 at run starts
    start_mask = start01 * 0xFF  # 0xFF at run starts, else 0

    digits = ones * 0x31  # '1' in every byte
    p = cont
    q = cont
    placeholder = 0  # minimum length of a ':' run, 0 if there are none
    exact = None  # replacement when every ':' run has the same length
    for k in range(1, 10):
        if not p:
            break
        if k == 4 and (p & start01).bit_count() <= n // 1200:
            # Few runs reach length 5: mark them ':' now (digit bytes
            # jump from '4' straight to ':') and skip P_5..P_9.
            digits += p * 6
            placeholder = 5
            if not p & (q >> 8):  # P_5 empty: they are all exactly 5
                exact = b"5"
            break
        digits += p
        q >>= 8
        p &= q
    else:
        placeholder = 10
        if not p:  # P_10 empty: they are all exactly 10
            exact = b"10"

    odd = (digits & start_mask).to_bytes(n, "little")
    table = bytearray(2 * n)
    table[0::2] = (x & start_mask).to_bytes(n, "little")
    table[1::2] = odd
    out = table.translate(None, delete=b"\x00")

    if not placeholder:
        return out
    if exact is not None:
        return out.replace(b":", exact)

    # Measure each placeholder run and splice its real length in.
    starts = []
    i = odd.find(0x3A)  # ':'
    while i != -1:
        starts.append(i)
        i = odd.find(0x3A, i + 1)
    segments = out.split(b":")
    pieces = [segments[0]]
    for index, pos in enumerate(starts):
        letter = data[pos : pos + 1]
        lo, hi = placeholder, placeholder * 2
        while pos + hi <= n and data.startswith(letter * hi, pos):
            lo, hi = hi, hi * 2
        if hi > n - pos:
            hi = n - pos + 1
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if data.startswith(letter * mid, pos):
                lo = mid
            else:
                hi = mid
        pieces.append(str(lo).encode())
        pieces.append(segments[index + 1])
    return b"".join(pieces)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = os.listdir(input_dir)[0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()
    if data.endswith(b"\n"):
        data = data[:-1]
    if data.endswith(b"\r"):
        data = data[:-1]
    result = encode(data) if data else b""
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(output_dir, out_name), "wb") as handle:
        handle.write(result)
        handle.write(b"\n")


main()
