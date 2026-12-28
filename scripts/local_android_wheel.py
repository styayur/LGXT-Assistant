"""Give the decoder-only wheel a PEP 440 local identity and regenerate RECORD."""
import base64
import csv
import hashlib
import io
from pathlib import Path
import sys
import zipfile

VERSION = '13.0.0+lgxt.1'


def repackage(source, output):
    old = 'pillow-13.0.0.dist-info/'
    new = f'pillow-{VERSION}.dist-info/'
    target = output / source.name.replace('pillow-13.0.0-', f'pillow-{VERSION}-')
    rows = []
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, 'x') as dest:
        if len(set(src.namelist())) != len(src.namelist()) or old + 'METADATA' not in src.namelist():
            raise ValueError('Unexpected Pillow metadata')
        for info in src.infolist():
            if info.filename == old + 'RECORD':
                continue
            data = src.read(info)
            if info.filename.startswith(old):
                info.filename = new + info.filename[len(old):]
            if info.filename == new + 'METADATA':
                if data.count(b'\nVersion: 13.0.0\n') != 1:
                    raise ValueError('Unexpected source version')
                data = data.replace(b'\nVersion: 13.0.0\n', f'\nVersion: {VERSION}\n'.encode())
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')
            rows.append([info.filename, 'sha256=' + digest, len(data)])
            dest.writestr(info, data)
        rows.append([new + 'RECORD', '', ''])
        buf = io.StringIO(newline='')
        csv.writer(buf).writerows(rows)
        dest.writestr(new + 'RECORD', buf.getvalue().encode())


if __name__ == '__main__':
    for path in sys.argv[2:]:
        repackage(Path(path), Path(sys.argv[1]))
