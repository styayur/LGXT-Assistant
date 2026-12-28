import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote

import pytest

from scripts.android_inventory import inventory
from scripts.check_android_device import inspect_input


def test_warnings_and_migration_are_visible():
    for name in ('README.md', 'README.zh-CN.md', 'docs/index.html', 'docs/release-channels.md',
                 'docs/android-beta.md', 'SECURITY.md'):
        text = Path(name).read_text(encoding='utf-8')
        assert re.search(r'(?:Do not install|请勿安装).{0,40}3\.2\.0.{0,20}3\.2\.1.{0,20}4\.1\.0-web', text), name
        assert 'android-beta.md' in text or 'Back up, verify, reinstall and restore' in text
    for path in [*Path('docs').rglob('*.md'), *Path('docs').rglob('*.html'), *Path('.').glob('README*.md')]:
        text = unquote(path.read_text(encoding='utf-8')).lower()
        assert not re.search(r'/releases/download/v(?:3\.2\.[01]|4\.1\.0-web)/[^\s"<>)]*\.apk', text), path


def test_device_refuses_quarantine_by_bytes(tmp_path, monkeypatch):
    payload = tmp_path / 'renamed.apk'
    payload.write_bytes(b'synthetic history')
    with pytest.raises(ValueError, match='frozen'):
        inspect_input(payload, historical=True)
    record = {'tag': 'v3.2.1', 'apkDigest': hashlib.sha256(payload.read_bytes()).hexdigest()}
    monkeypatch.setattr(Path, 'read_text', lambda path: json.dumps([record]))
    assert inspect_input(payload, historical=True) == record
    with pytest.raises(ValueError, match='never be installed'):
        inspect_input(payload)


def archive(rows):
    file = io.BytesIO()
    with zipfile.ZipFile(file, 'w') as z:
        for name, data in rows:
            z.writestr(name, data)
    return file.getvalue()


def test_nested_metadata_and_resource_case():
    payload = archive([(name + '.dist-info/METADATA', f'Name: {name}\nVersion: 1.0\n')
                       for name in ('flet', 'pillow', 'flet-secure-storage')])
    raw = archive([('assets/sitepackages.zip', payload), ('res/A', b'1'), ('res/a', b'2')])
    with zipfile.ZipFile(io.BytesIO(raw)) as apk:
        result = inventory(apk)
        assert result['caseSensitiveResourcePairs'] == [['res/A', 'res/a']]
        assert len(result['pythonBom']['components']) == 3
        assert len(result['members']) == 6
        assert result['members'][0]['sha256'] == hashlib.sha256(payload).hexdigest()
        assert result['members'][-1]['sha256'] != result['members'][-2]['sha256']


@pytest.mark.parametrize('path', ['../escape', '/absolute', 'C:/drive', 'lib/mixed', 'lib/./relative'])
def test_nested_members_reject_unsafe_paths(path):
    raw = archive([('assets/app.zip', archive([('lib/Mixed', b'1'), (path, b'2')]))])
    with zipfile.ZipFile(io.BytesIO(raw)) as apk, pytest.raises(ValueError, match='path|Unsafe'):
        inventory(apk)
