"""A substituted anonymous response fails even when every request succeeds."""
import hashlib

import pytest

from scripts import read_windows_release


@pytest.mark.parametrize('substitution', [None, 'LGXT-App.exe', 'SHA256SUMS.txt'])
def test_anonymous_release_read(tmp_path, monkeypatch, substitution):
    payload = tmp_path / 'LGXT-App.exe'
    payload.write_bytes(b'non-executable test fixture')
    sha = hashlib.sha256(payload.read_bytes()).hexdigest()
    (tmp_path / 'SHA256SUMS.txt').write_text(f'{sha}  {payload.name}\n')
    monkeypatch.setenv('GH_TOKEN', 'synthetic-token')

    def download(args, **kwargs):
        assert 'GH_TOKEN' not in kwargs['env']
        assert args[:2] == ['curl.exe', '-q']
        target = read_windows_release.Path(args[args.index('--output') + 1])
        assert args[-1] == f'https://github.com/styayur/LGXT-Assistant/releases/download/v4.1.0/{target.name}'
        target.write_bytes(b'tampered' if target.name == substitution else (tmp_path / target.name).read_bytes())

    monkeypatch.setattr(read_windows_release.subprocess, 'run', download)
    if substitution:
        with pytest.raises(ValueError, match='differs'):
            read_windows_release.readback('v4.1.0', tmp_path)
    else:
        assert read_windows_release.readback('v4.1.0', tmp_path)[payload.name] == sha
    with pytest.raises(ValueError, match='tag'):
        read_windows_release.readback('v4.1.0/../../', tmp_path)
