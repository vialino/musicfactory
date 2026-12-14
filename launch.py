"""Bootstrap an isolated studio from a Python 3.11 installation."""
import os
from pathlib import Path
import subprocess
import sys
import venv

root = Path(__file__).resolve().parent
env = root / '.venv'
python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
if not python.exists():
    venv.create(env, with_pip=True)
lock = (root / 'requirements.txt').read_bytes()
stamp = env / 'installed.txt'
if not stamp.exists() or stamp.read_bytes() != lock:
    subprocess.run([python, '-Im', 'pip', 'install', '--only-binary=:all:', '-r', 'requirements.txt'],
                   cwd=root, check=True)
    stamp.write_bytes(lock)
if '--basic' not in sys.argv and not (root/'.cache'/'complete').exists():
    if subprocess.call([python, 'install_samples.py'], cwd=root):
        print('Library setup incomplete. Built-in sounds available. Restart to retry.')
subprocess.run([python, 'server.py'], cwd=root, check=True)
