"""Trusted task contracts. Only the contract text and public feedback enter prompts."""
from dataclasses import dataclass
import math
import random


def balanced(text):
    while '()' in text:
        text = text.replace('()', '')
    return not text


@dataclass(frozen=True)
class Task:
    name: str
    category: str
    contract: str
    public: tuple
    oracle: object
    arity: int
    strings: bool = False

    def valid(self, pair):
        if not isinstance(pair, list) or len(pair) != self.arity:
            return False
        if self.strings:
            s = pair[0]
            return isinstance(s, str) and len(s) <= 64 and set(s) <= {'(', ')'}
        return all(type(n) is int and 0 <= n <= 1_000_000 for n in pair)

    def heldout(self, seed):
        rng = random.Random(seed)
        cases = set()
        while len(cases) < 48:
            if self.strings:
                # Mix guaranteed balanced and unconstrained strings.
                s = ''
                for _ in range(rng.randint(1, 16)):
                    s = '(' + s + ')' if rng.randrange(2) else s + '()'
                if rng.randrange(2):
                    s = ''.join(rng.choices('()', k=rng.randrange(33)))
                pair = (s,)
            elif self.arity == 2:
                factor = rng.randint(1, 64)
                pair = (factor * rng.randrange(128), factor * rng.randrange(128))
            else:
                pair = (rng.randrange(1_000_001),)
            if pair not in self.public:
                cases.add(pair)
        return sorted(cases)


TASKS = {t.name: t for t in (
    Task('gcd', 'recursive arguments', 'greatest common divisor of two nonnegative integers',
         ((35, 21), (7, 0), (0, 9), (18, 12)), math.gcd, 2),
    Task('bitcount', 'bitwise update', 'number of set bits in a nonnegative integer',
         ((0,), (1,), (127,), (128,)), int.bit_count, 1),
    Task('is_valid_parenthesization', 'termination condition',
         'whether a string of parentheses is properly nested',
         (('',), ('(()',), (')(',), ('(())',)), balanced, 1, True),
)}
