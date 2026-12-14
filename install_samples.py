"""Download fixed, hashed library files. Run separately from the studio."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.cache'


def fetch(entry):
    name, (url, size, digest) = entry
    path = CACHE / name
    if not path.resolve().is_relative_to(CACHE.resolve()):
        raise ValueError('Unsafe destination')
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
        return
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Checksum mismatch for ' + name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def install():
    entries = json.loads((ROOT / 'samples.json').read_text())
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, entries.items()))
    archive = next(name for name in entries if name.endswith('.tar.gz'))
    with tarfile.open(CACHE / archive) as package:
        for member in package:
            if member.isfile() and (('/jRhodes3d-st/' in member.name and member.name.endswith('.flac'))
                                    or member.name.endswith('jRhodes3d-st-no-xfade.sfz')):
                dest = CACHE / 'studio' / Path(member.name).name
                dest.write_bytes(package.extractfile(member).read())
    (CACHE/'complete').touch()
    print('Keys, drums, bass and cabinets installed. / Teclados, batería, bajo y pantallas instalados.')


if __name__ == '__main__':
    install()
