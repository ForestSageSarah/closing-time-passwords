#!/usr/bin/env python3
"""
Measure the codec's real behaviour rather than assert it.

    python3 verify/verify.py

Mirrors include/closing_time_codec.hpp exactly, including the 32-bit unsigned
wraparound on the multiply, which is what the GBA does. Every figure quoted in
the README is produced by this script.
"""

import random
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
    if len(code) != 6:                           # C++ reads exactly CODE_LENGTH chars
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
    print(f"  accepted : {acc:,}/{n:,} ({acc / n * 100:.2f}%)   theoretical floor 1/32 = 3.125%")

    print("\nCHECKSUM DISTRIBUTION (200,000 payloads)")
    d = Counter(checksum(random.randrange(0, 1 << 25)) for _ in range(200000))
    print(f"  values seen : {len(d)}/32")
    print(f"  min {min(d.values()):,}  max {max(d.values()):,}  ideal {200000 // 32:,}")


if __name__ == "__main__":
    main()
