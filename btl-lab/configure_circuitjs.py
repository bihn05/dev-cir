"""Save the local CircuitJS build path used by lab.py."""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
LOCAL_CONFIG = ROOT / '.circuitjs-war.local'
LEGACY_CONFIG = ROOT / '.circuitjs-war'
SHARED_CONFIG = ROOT / '.circuitjs-war.shared'
MODULE_DIRS = ('circuitjs117', 'circuitjs1')


def configured_war():
    override = os.environ.get('CIRCUITJS_WAR')
    if override:
        return Path(override).expanduser().resolve()
    for config in (LOCAL_CONFIG, LEGACY_CONFIG, SHARED_CONFIG):
        try:
            lines = config.read_text(encoding='utf-8').splitlines()
        except FileNotFoundError:
            continue
        for line in lines:
            path = line.strip()
            if path and not path.startswith('#'):
                return (config.parent / Path(path).expanduser()).resolve()
    return None


def main():
    parser = argparse.ArgumentParser(description='Save the CircuitJS build directory for the BTL lab.')
    parser.add_argument('path', type=Path, help='CircuitJS build directory containing circuitjs.html')
    args = parser.parse_args()

    try:
        war = args.path.expanduser().resolve()
        if not (war / 'circuitjs.html').is_file() or not any((war / name).is_dir() for name in MODULE_DIRS):
            parser.error(f'{war} must contain circuitjs.html and either circuitjs117/ or circuitjs1/')

        # Replace the configuration atomically so the lab always reads a complete path.
        with TemporaryDirectory(dir=LOCAL_CONFIG.parent, prefix=f'{LOCAL_CONFIG.name}.') as staging:
            pending = Path(staging) / LOCAL_CONFIG.name
            pending.write_text(str(war) + "\n", encoding='utf-8')
            pending.replace(LOCAL_CONFIG)
    except (OSError, RuntimeError) as err:
        parser.error(str(err))

    print(f'CircuitJS path saved locally in {LOCAL_CONFIG.name}: {war}')


if __name__ == '__main__':
    main()
