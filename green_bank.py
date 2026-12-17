"""Install the CC0 Green recordings from the pinned Karoryfer release."""
import hashlib
from pathlib import Path
import tempfile
import urllib.request
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent
BANK = ROOT / 'green'
URL = 'https://github.com/sfzinstruments/karoryfer.black-and-green-guitars/releases/download/v1.000/Karoryfer_Black_And_Green_Guitars_1000.zip'
SHA = 'ba95221d32fb6386c5d0a0799b93904fd55520aca017c5f121da290075c140c0'


def ready():
    marker = BANK / 'ready'
    return marker.is_file() and marker.read_text() == SHA and sum(
        1 for f in BANK.glob('*/*.wav') if f.stat().st_size > 44) == 806


def install(archive=None):
    if ready():
        return
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        tmp = Path(folder)
        if archive is None:
            archive = tmp / 'source.zip'
            with urllib.request.urlopen(URL, timeout=180) as src, archive.open('wb') as out:
                shutil.copyfileobj(src, out)
        with open(archive, 'rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != SHA:
                raise ValueError('Green guitar archive checksum mismatch')
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if name.startswith(('Samples/green/ord/', 'Samples/green/stac/',
                                    'Samples/green/rel/', 'Samples/green/hammer/')) and name.endswith('.wav') and '_p_' not in name:
                    z.extract(name, tmp)
        staged = tmp / 'Samples' / 'green'
        (staged / 'ready').write_text(SHA)
        if BANK.exists():
            shutil.copytree(staged, BANK, dirs_exist_ok=True, ignore=shutil.ignore_patterns('ready'))
            (BANK / 'ready').write_text(SHA)
        else:
            staged.replace(BANK)


if __name__ == '__main__':
    install()
