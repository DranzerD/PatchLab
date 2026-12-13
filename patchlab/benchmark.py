"""Run a paired, counterbalanced local experiment. One process uses the model at a time."""
import argparse
from pathlib import Path
from types import SimpleNamespace

from .__main__ import MODES, run
from .tasks import TASKS

SEEDS = (17, 29)
SPLIT = 20261123


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if list(args.output.glob('*.json')):
        parser.error('Use a fresh output directory for a complete matrix.')
    failed = False
    for i, task in enumerate(TASKS):
        for j, seed in enumerate(SEEDS):
            offset = (i + 2*j) % len(MODES)
            for mode in MODES[offset:] + MODES[:offset]:
                settings = SimpleNamespace(task=task, seed=seed, split_seed=SPLIT, budget=2048,
                                           model='qwen3:4b', cpu=False, output=args.output)
                failed |= run(settings, mode) == 'infrastructure_error'
    raise SystemExit(int(failed))


if __name__ == '__main__':
    main()
