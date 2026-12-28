"""Compare anonymous downloads with the exact Windows draft bytes."""
from hashlib import file_digest
from pathlib import Path
import json
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def readback(tag, directory):
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+(?:-web)?', tag):
        raise ValueError('Invalid Windows release tag')
    env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT') if k in os.environ}
    records = {}
    with TemporaryDirectory() as tmp:
        for source in sorted(directory.iterdir()):
            name = source.name
            if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.+-]*', name) or source.is_symlink() or not source.is_file():
                raise ValueError('Unexpected candidate')
            target = Path(tmp) / name
            url = f'https://github.com/styayur/LGXT-Assistant/releases/download/{tag}/{name}'
            subprocess.run(['curl.exe', '-q', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
                            '--retry', '2', '--max-time', '120', '--max-filesize', str(source.stat().st_size),
                            '--output', str(target), url], check=True, timeout=380, env=env)
            records[name] = digest(target)
            if records[name] != digest(source):
                raise ValueError('Public release differs from draft: ' + name)
    if len(records) < 2 or 'SHA256SUMS.txt' not in records:
        raise ValueError('Missing release checksums or payload')
    return records


if __name__ == '__main__':
    print(json.dumps(readback(sys.argv[1], Path(sys.argv[2])), sort_keys=True))
