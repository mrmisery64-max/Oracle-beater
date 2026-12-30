"""
Oracle beater for the Aaronson Oracle (elsehow/aaronson-oracle version).

How it works:
  The oracle predicts your next key from your last 5 keys, using counts of
  what followed each 5-key pattern before. It is deterministic, so we keep an
  exact copy of its model, ask the copy what it will predict, and press the
  opposite key. Every prediction then misses.

Usage:
  python oracle_beater.py              # print a 150-key sequence to type
  python oracle_beater.py 300          # print a 300-key sequence
  python oracle_beater.py --live       # interactive: shows the next key one at a time

Note: other oracle websites may use different rules (other pattern lengths,
other tie-breaking, 3- and 4-gram fallbacks). This mirror matches the
elsehow/aaronson-oracle code exactly. Against a different version, use
--adaptive, which beats whatever simple pattern-predictor it faces on average.
"""

import sys
from collections import defaultdict

N = 5  # the oracle looks at the last 5 keys


class OracleMirror:
    """Exact copy of the elsehow/aaronson-oracle prediction rule."""

    def __init__(self):
        self.model = {}  # pattern -> {"f": count, "d": count}
        self.history = []

    def predict(self):
        """What the oracle will predict for the next key (None before 5 keys)."""
        if len(self.history) < N:
            return None
        pattern = "".join(self.history[-N:])
        counts = self.model.get(pattern)
        if counts is None:
            return "f"  # unseen pattern -> 'f'
        if counts["f"] > counts["d"]:
            return "f"
        return "d"  # ties (including 0-0) -> 'd'

    def observe(self, key):
        """Update the model with the key actually pressed."""
        if len(self.history) >= N:
            pattern = "".join(self.history[-N:])
            if pattern not in self.model:
                self.model[pattern] = {"f": 0, "d": 0}
            self.model[pattern][key] += 1
        self.history.append(key)


class AdaptiveBeater:
    """
    For oracle versions whose exact rules are unknown: track 3-, 4- and 5-key
    patterns, guess what a pattern-predictor would say, and press the opposite.
    """

    def __init__(self):
        self.counts = {n: defaultdict(lambda: {"f": 0, "d": 0}) for n in (3, 4, 5)}
        self.history = []

    def likely_prediction(self):
        for n in (5, 4, 3):  # longest pattern with data wins
            if len(self.history) >= n:
                c = self.counts[n]["".join(self.history[-n:])]
                if c["f"] != c["d"]:
                    return "f" if c["f"] > c["d"] else "d"
        return "f"

    def observe(self, key):
        for n in (3, 4, 5):
            if len(self.history) >= n:
                self.counts[n]["".join(self.history[-n:])][key] += 1
        self.history.append(key)


def opposite(key):
    return "d" if key == "f" else "f"


def generate(length, beater_cls=OracleMirror):
    """Build a key sequence where each key is the opposite of the predicted one."""
    beater = beater_cls()
    seq = []
    start = ["f", "d", "f", "f", "d"]  # first 5 keys: the oracle makes no prediction yet
    for i in range(length):
        if i < N:
            key = start[i]
        else:
            guess = beater.predict() if isinstance(beater, OracleMirror) else beater.likely_prediction()
            key = opposite(guess)
        beater.observe(key)
        seq.append(key)
    return seq


def score_against_real_oracle(seq):
    """Replay the sequence through a fresh copy of the real oracle; return its accuracy."""
    oracle = OracleMirror()
    hits = total = 0
    for key in seq:
        guess = oracle.predict()
        if guess is not None:
            total += 1
            hits += guess == key
        oracle.observe(key)
    return hits, total


def live():
    beater = OracleMirror()
    print("Type the key shown, in the oracle page, then press Enter here for the next one.")
    print("Type q and Enter to quit.\n")
    start = ["f", "d", "f", "f", "d"]
    i = 0
    while True:
        if i < N:
            key = start[i]
        else:
            key = opposite(beater.predict())
        if input(f"Key {i + 1}: press  {key.upper()}  ").strip().lower() == "q":
            break
        beater.observe(key)
        i += 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--live" in args:
        live()
        sys.exit()
    adaptive = "--adaptive" in args
    nums = [a for a in args if a.isdigit()]
    length = int(nums[0]) if nums else 150

    seq = generate(length, AdaptiveBeater if adaptive else OracleMirror)
    hits, total = score_against_real_oracle(seq)

    print("Type these keys in order (grouped by 10):\n")
    for i in range(0, len(seq), 10):
        print(f"{i + 1:>4}: " + " ".join(seq[i:i + 10]).upper())
    print(f"\nSimulated oracle accuracy on this sequence: {hits}/{total} = {hits / total:.0%}")
