#!/usr/bin/env python3
"""
Measure the codec's real behaviour rather than assert it.

    python3 verify/verify.py           # print the measured figures
    python3 verify/verify.py --check   # assert correctness, exit 1 on failure

Mirrors include/closing_time_codec.hpp exactly, including the 32-bit unsigned
wraparound on the multiply, which is what the GBA does. Every figure quoted in
the README is produced by this script.
"""

import random
import sys
from collections import Counter

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_MASK = 0x13A7C5B
GRID_BITS = 0x1FFFFFF
INDEX = {c: i for i, c in enumerate(ALPHABET)}


def checksum(payload):
    mixed = payload ^ (payload >> 7) ^ (payload >> 13) ^ 0x1D
    mixed = (mixed * 0x15) & 0xFFFFFFFF          # 32-bit unsigned, as on hardware
    mixed ^= mixed >> 5
    return mixed & 31


def encode(grid):
    payload = (grid ^ CODE_MASK) & GRID_BITS
    packed = (payload << 5) | checksum(payload)
    return "".join(ALPHABET[(packed >> (i * 5)) & 31] for i in range(5, -1, -1))


def decode(code):
    if len(code) != 6:   # C++ reads only CODE_LENGTH chars and ignores the rest; reject instead
        return None
    packed = 0
    for ch in code:
        if ch not in INDEX:
            return None
        packed = (packed << 5) | INDEX[ch]
    payload = packed >> 5
    if checksum(payload) != (packed & 31):
        return None
    grid = (payload ^ CODE_MASK) & GRID_BITS
    return None if grid == 0 else grid


# Codes the game has already shipped. These must never change.
GOLDEN = {
    0x000ABCDE: "VBSEFD",
    0x0000001: "VW9C4U",
    0x1FFFFFF: "NMA7EX",
    0x1555555: "G8LJQ6",
    0x0AAAAAA: "3BXZTK",
    0x13A7C5B: "AAAAAU",
}

REJECTED = [
    "VW9C58",       # the empty grid: encode(0), already solved
    "vbsefd",       # lowercase
    "VBSEFI", "VBSEFO", "VBSEF0", "VBSEF1",   # excluded lookalikes
    "VBSEFE",       # bad checksum
    "VBSEF", "VBSEFDA", "",                   # wrong length
]


def check():
    failures = []

    if len(ALPHABET) != 32 or len(set(ALPHABET)) != 32:
        failures.append("alphabet is not 32 unique symbols")
    if any(c in ALPHABET for c in "IO01"):
        failures.append("alphabet contains I, O, 0 or 1")

    for grid, code in GOLDEN.items():
        if encode(grid) != code:
            failures.append(f"encode({grid:#09x}) = {encode(grid)!r}, want {code!r}")
        if decode(code) != grid:
            failures.append(f"decode({code!r}) = {decode(code)!r}, want {grid:#09x}")

    for code in REJECTED:
        if decode(code) is not None:
            failures.append(f"decode({code!r}) accepted, want rejected")

    rng = random.Random(1)
    for _ in range(200_000):
        grid = rng.randrange(1, 1 << 25)
        if decode(encode(grid)) != grid:
            failures.append(f"round trip failed for {grid:#09x}")
            break

    for failure in failures:
        print(f"FAIL  {failure}")
    print("check: " + ("FAILED" if failures else "ok"))
    return 1 if failures else 0


def main():
    random.seed(1)          # fixed, so the README figures are reproducible
    print("ALPHABET")
    print(f"  {len(ALPHABET)} symbols, {len(set(ALPHABET))} unique")
    print(f"  excludes I O 0 1: {not any(c in ALPHABET for c in 'IO01')}")

    print("\nROUND TRIP (1,000,000 random grids)")
    bad = sum(1 for _ in range(1_000_000)
              if (g := random.randrange(1, 1 << 25)) != decode(encode(g)))
    print(f"  failures: {bad}")

    print("\nSINGLE-CHARACTER TYPO (every position, every wrong symbol)")
    total = caught = silent = 0
    for _ in range(5000):
        g = random.randrange(1, 1 << 25)
        c = encode(g)
        for pos in range(6):
            for ch in ALPHABET:
                if ch == c[pos]:
                    continue
                total += 1
                r = decode(c[:pos] + ch + c[pos + 1:])
                if r is None:
                    caught += 1
                elif r != g:
                    silent += 1
    print(f"  tested         : {total:,}")
    print(f"  rejected       : {caught:,} ({caught / total * 100:.2f}%)")
    print(f"  silently wrong : {silent:,} ({silent / total * 100:.2f}%)")

    print("\nADJACENT TRANSPOSITION")
    total = caught = 0
    for _ in range(20000):
        g = random.randrange(1, 1 << 25)
        c = encode(g)
        for pos in range(5):
            if c[pos] == c[pos + 1]:
                continue
            total += 1
            if decode(c[:pos] + c[pos + 1] + c[pos] + c[pos + 2:]) is None:
                caught += 1
    print(f"  tested   : {total:,}")
    print(f"  rejected : {caught:,} ({caught / total * 100:.2f}%)")

    print("\nRANDOM STRINGS")
    n = 50000
    acc = sum(1 for _ in range(n)
              if decode("".join(random.choice(ALPHABET) for _ in range(6))) is not None)
    print(f"  accepted : {acc:,}/{n:,} ({acc / n * 100:.2f}%)   expected for 5 check bits 1/32 = 3.125%")

    print("\nCHECKSUM DISTRIBUTION (200,000 payloads)")
    d = Counter(checksum(random.randrange(0, 1 << 25)) for _ in range(200000))
    print(f"  values seen : {len(d)}/32")
    print(f"  min {min(d.values()):,}  max {max(d.values()):,}  ideal {200000 // 32:,}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        sys.exit(check())
    main()
