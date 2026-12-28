"""Read APK payloads by exact member identity. Never extract them to disk."""
import email.parser
import hashlib
import io
import re
import stat
import zipfile
from urllib.parse import quote


def inventory(archive):
    members, components, collisions, packages = [], [], [], set()
    remaining = 1024 * 1024 * 1024

    def visit(current, parent, depth):
        nonlocal remaining
        seen, folded = set(), {}
        for entry in current.infolist():
            name = entry.filename
            key = name.removesuffix('/')
            if (key in seen or name != entry.orig_filename or '\\' in name or ':' in name or
                    any(segment in ('', '.', '..') for segment in key.split('/')) or
                    stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError('Unsafe or duplicate APK member: ' + name)
            seen.add(key)
            if key.casefold() in folded:
                # Android resource keys are case-sensitive. Preserve both hashes.
                if depth or not key.startswith('res/') or not folded[key.casefold()].startswith('res/'):
                    raise ValueError('Ambiguous path outside Android resources')
                collisions.append([folded[key.casefold()], key])
            folded[key.casefold()] = key
            if entry.is_dir():
                continue
            remaining -= entry.file_size
            if remaining < 0 or len(members) >= 50000:
                raise ValueError('APK inspection budget exceeded')
            with current.open(entry) as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            members.append({'archive': parent, 'name': name, 'sha256': digest, 'size': entry.file_size})
            if name.lower().endswith('.zip'):
                if depth >= 2 or entry.file_size > 192 * 1024 * 1024:
                    raise ValueError('Unexpected nested archive size or depth')
                with zipfile.ZipFile(io.BytesIO(current.read(entry))) as child:
                    visit(child, parent + [name], depth + 1)
            if parent == ['assets/sitepackages.zip'] and name.endswith('.dist-info/METADATA'):
                if entry.file_size > 4 * 1024 * 1024:
                    raise ValueError('Oversized Python package metadata')
                metadata = email.parser.BytesParser().parsebytes(current.read(entry), headersonly=True)
                project = re.sub(r'[-_.]+', '-', metadata['Name'] or '').lower()
                version = metadata['Version']
                if not project or not version or project in packages:
                    raise ValueError('Missing or duplicate Python distribution')
                packages.add(project)
                purl = 'pkg:pypi/' + quote(project, safe='') + '@' + quote(version, safe='')
                properties = [{'name': 'apk:metadata', 'value': name},
                              {'name': 'apk:metadata:sha256', 'value': digest}]
                for field in ('Requires-Dist', 'License-Expression', 'License-File'):
                    properties.extend({'name': 'python:' + field, 'value': str(value)}
                                      for value in metadata.get_all(field, []))
                components.append({'type': 'library', 'name': project, 'version': version,
                                   'bom-ref': purl, 'purl': purl, 'properties': properties})

    visit(archive, [], 0)
    if not {'flet', 'pillow', 'flet-secure-storage'} <= packages:
        raise ValueError('Missing core Python distribution metadata')
    return {'members': members, 'caseSensitiveResourcePairs': collisions,
            'scope': 'APK and ZIP members, Python distributions only. Native and Dart ownership incomplete.',
            'pythonBom': {'bomFormat': 'CycloneDX', 'specVersion': '1.6', 'version': 1,
                          'components': components, 'compositions': [{'aggregate': 'incomplete'}]}}
