"""Locate known six-base motifs on both strands of a seeded DNA sequence and total hits per motif."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "each window is checked against a list of motifs with a linear membership test and index lookup instead of a dict keyed by motif"}

BASES = "ACGT"
K = 6


def decode(number):
    letters = []
    for _ in range(K):
        letters.append(BASES[number % 4])
        number //= 4
    return "".join(letters)


def make_sequence(length, seed):
    rng = random.Random(seed)
    return "".join(rng.choices(BASES, k=length))


def reverse_complement(seq):
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def gc_profile(seq, width):
    return [seq[i:i + width].count("G") + seq[i:i + width].count("C") for i in range(0, len(seq), width)]


def count_hits(seq, motifs):
    counts = [0] * len(motifs)
    for i in range(len(seq) - K + 1):
        window = seq[i:i + K]
        if window in motifs:
            counts[motifs.index(window)] += 1
    return counts


def workload(scale):
    rng = random.Random(5)
    motifs = [decode(n) for n in rng.sample(range(4 ** K), 400)]
    seq = make_sequence(60000 * scale, 6)
    forward = count_hits(seq, motifs)
    reverse = count_hits(reverse_complement(seq), motifs)
    profile = gc_profile(seq, 50)
    digest = 0
    for i in range(len(motifs)):
        digest = (digest * 31 + forward[i] * 7 + reverse[i]) % 1000003
    return (sum(forward), sum(reverse), max(profile), digest)
