"""Save the local CircuitJS build path used by lab.py."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory


CONFIG_PATH = Path(__file__).resolve().with_name('.circuitjs-war')
MODULE_DIRS = ('circuitjs117', 'circuitjs1')


def main():
    parser = argparse.ArgumentParser(description='Save the CircuitJS build directory for the BTL lab.')
    parser.add_argument('path', type=Path, help='CircuitJS build directory containing circuitjs.html')
    args = parser.parse_args()

    try:
        war = args.path.expanduser().resolve()
        if not (war / 'circuitjs.html').is_file() or not any((war / name).is_dir() for name in MODULE_DIRS):
            parser.error(f'{war} must contain circuitjs.html and either circuitjs117/ or circuitjs1/')

        # Replace the configuration atomically so the lab always reads a complete path.
        with TemporaryDirectory(dir=CONFIG_PATH.parent, prefix=f'{CONFIG_PATH.name}.') as staging:
            pending = Path(staging) / CONFIG_PATH.name
            pending.write_text(str(war), encoding='utf-8')
            pending.replace(CONFIG_PATH)
    except (OSError, RuntimeError) as err:
        parser.error(str(err))

    print(f'CircuitJS path saved: {war}')


if __name__ == '__main__':
    main()
