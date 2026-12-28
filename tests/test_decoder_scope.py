import io
import zipfile

import pytest

from scripts.check_android_metadata import verify_decoder_scope


def apk(extra='', nested='', missing=False):
    out, inner = io.BytesIO(), io.BytesIO()
    with zipfile.ZipFile(inner, 'w') as packages:
        if nested:
            packages.writestr(nested, b'')
    with zipfile.ZipFile(out, 'w') as archive:
        archive.writestr('assets/sitepackages.zip', inner.getvalue())
        for abi in ('arm64-v8a', 'x86_64'):
            for module in ('_imaging', '_webp'):
                if not (missing and abi == 'x86_64' and module == '_webp'):
                    archive.writestr(f'lib/{abi}/libPIL-{module}.so', b'')
        if extra:
            archive.writestr(extra, b'')
    return zipfile.ZipFile(out)


def test_decoder_scope():
    with apk() as archive:
        verify_decoder_scope(archive)
    for bad in (apk(extra='lib/arm64-v8a/libPIL-_imagingmath.so'),
                apk(nested='PIL/_imagingmath.soref'), apk(nested='PIL/_imagingmath.pyi'),
                apk(missing=True)):
        with bad, pytest.raises(ValueError):
            verify_decoder_scope(bad)
