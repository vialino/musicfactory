"""Install private dependencies, verify the studio, and optionally launch it."""
import argparse
import os
import locale
from pathlib import Path
import subprocess
import sys
import venv

root = Path(__file__).resolve().parent
env = root / '.venv'
python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def run(*args, check=True):
    return subprocess.run([python, *args], cwd=root, check=check).returncode


def main():
    es = os.environ.get('MF_LANG', '') == 'es' or (locale.getlocale()[0] or '').lower().startswith(('spanish','es'))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup', action='store_true', help='Install and test without opening the browser')
    parser.add_argument('--basic', action='store_true', help='Skip optional instrument downloads')
    args = parser.parse_args()
    if sys.version_info[:2] not in ((3, 11), (3, 12)):
        raise SystemExit('Usa Python 3.11 o 3.12 con venv y pip.' if es else 'Use Python 3.11 or 3.12 with venv and pip.')
    if not python.exists():
        venv.create(env, with_pip=True)
    lock = (root / 'requirements.txt').read_bytes()
    stamp = env / 'installed.txt'
    if args.setup or not stamp.exists() or stamp.read_bytes() != lock:
        run('-Im', 'pip', 'install', '--only-binary=:all:', '-r', 'requirements.txt')
        run('-Im', 'pip', 'check')
        stamp.write_bytes(lock)
    import runpy
    green_ready = runpy.run_path(str(root / 'green_bank.py'))['ready']
    incomplete = False
    if not args.basic and (args.setup or not (root/'.cache'/'complete').exists() or not green_ready()):
        incomplete = bool(run('install_samples.py', check=False))
        if incomplete:
            print('Instalación incompleta. Reintenta o usa --basic.' if es else 'Library setup incomplete. Retry setup or use --basic.')
    if args.setup:
        run('-m', 'unittest', '-v')
        if incomplete:
            raise SystemExit(2)
        print('Pruebas superadas. Intérprete MCP:' if es else 'Studio checks passed. MCP interpreter:', python)
        print('Script MCP:' if es else 'MCP script:', root / 'factory_mcp.py')
    else:
        run('server.py')


if __name__ == '__main__':
    main()
