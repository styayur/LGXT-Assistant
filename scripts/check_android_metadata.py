"""Validate APK identity. Temporary debug certificates require an explicit test flag."""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import zipfile
import sys
import tomllib
from pathlib import Path


if __package__:
    from .android_inventory import inventory
else:
    from android_inventory import inventory


def project_identity():
    project = tomllib.loads((Path(__file__).resolve().parents[1] / 'mobile/pyproject.toml').read_text(encoding='utf-8'))
    return project['project']['version'], project['tool']['flet']['build_number']


def validate_badging(info):
    version, code = project_identity()
    lines = info.splitlines()
    for expected in ("name='io.github.styayur.lgxt_assistant_mobile'", f"versionName='{version}'", f"versionCode='{code}'"):
        if expected not in lines[0]: raise ValueError('Incorrect Android metadata: ' + expected)
    if "sdkVersion:'24'" not in lines or "targetSdkVersion:'36'" not in lines:
        raise ValueError('Android SDK levels must be min 24 / target 36')
    if 'application-debuggable' in lines:
        raise ValueError('Debuggable application cannot be released')


def app_payload(archive):
    raw = archive.read('assets/app.zip')
    with zipfile.ZipFile(io.BytesIO(raw)) as app:
        names = app.namelist()
        if 'main.pyc' not in names or len(names) != len(set(names)):
            raise ValueError('Missing or malformed application entry')
        if any(Path(n).stem in ('app_under_test', 'android_fixture_entry', 'android_image_checks') for n in names):
            raise ValueError('Synthetic fixture APK cannot be released')
    return hashlib.sha256(raw).hexdigest()


def certificate_fingerprint(signature):
    # Recent SDK tools include SDK-range labels before the signer number.
    values=re.findall(r'^(?:V[1-4] )?Signer[^\r\n]* certificate SHA-256 digest:\s*([a-f0-9:]+)\s*$',signature,re.IGNORECASE|re.MULTILINE)
    fingerprints={value.replace(':','').lower() for value in values}
    if len(fingerprints)!=1 or any(not re.fullmatch('[a-f0-9]{64}',value) for value in fingerprints):
        raise ValueError('One verifiable APK signing certificate is required: '+signature)
    return fingerprints.pop()


def verify_release_schemes(apksigner, apk, signature, expected, names):
    # Normal API 24+ verification can skip JAR verification entirely. Request a
    # separate JAR-only probe without changing the APK's supported SDK range.
    jar = subprocess.check_output([
        apksigner, 'verify', '--verbose', '--print-certs',
        '--min-sdk-version', '23', '--max-sdk-version', '23', apk], text=True)
    for report, schemes in ((signature, ('v2', 'v3')), (jar, ('v1',))):
        if certificate_fingerprint(report) != expected or 'Number of signers: 1' not in report.splitlines():
            raise ValueError('Expected one matching release signer across APK signature schemes')
        for scheme in schemes:
            if not re.search(rf'^Verified using {scheme} scheme \([^)]+\): true\r?$', report, re.MULTILINE):
                raise ValueError('Missing verified Android signature scheme: ' + scheme)
    signer_files = {name for name in names if re.fullmatch(
        r'META-INF/[^/]+\.(?:RSA|DSA|EC|SF)', name, re.IGNORECASE)}
    if signer_files != {'META-INF/CERT.RSA', 'META-INF/CERT.SF'} or 'META-INF/MANIFEST.MF' not in names:
        raise ValueError('Expected the canonical Android JAR signer entries')
    return {'signatureSchemes': ['v1', 'v2', 'v3'], 'jarCertificateEntry': 'META-INF/CERT.RSA'}


def reject_imagemath(archive):
    # The upstream typing stub has no implementation. Accept only its pinned bytes.
    for entry in archive.infolist():
        if '_imagingmath' in entry.filename.lower():
            if (entry.filename != 'PIL/_imagingmath.pyi' or entry.file_size > 65536 or
                    hashlib.sha256(archive.read(entry)).hexdigest() !=
                    'ddf071712a6926be84384714a23bdf946dc47a083b96fd90a7474d41020bacfe'):
                raise ValueError('Unexpected ImageMath module')


def verify_decoder_scope(archive):
    names = archive.namelist()
    if any('_imagingmath' in name.lower() for name in names):
        raise ValueError('Unexpected ImageMath native module')
    for abi in ('arm64-v8a', 'x86_64'):
        for module in ('_imaging', '_webp'):
            if f'lib/{abi}/libPIL-{module}.so' not in names:
                raise ValueError('Missing Pillow decoder for ' + abi)
    with zipfile.ZipFile(io.BytesIO(archive.read('assets/sitepackages.zip'))) as packages:
        reject_imagemath(packages)


def verify_native_libraries(archive):
    counts = {}
    for abi, machine in (('arm64-v8a', 183), ('x86_64', 62)):
        prefix = 'lib/' + abi + '/'
        libraries = [name for name in archive.namelist() if name.startswith(prefix) and name.endswith('.so')]
        if not all(prefix + name in libraries for name in ('libflutter.so', 'libapp.so')):
            raise ValueError('Missing native engine or app')
        for name in libraries:
            with archive.open(name) as stream:
                header = stream.read(20)
            if header[:6] != b'\x7fELF\x02\x01' or int.from_bytes(header[18:20], 'little') != machine:
                raise ValueError('Unexpected ELF architecture for ' + abi)
        counts[abi] = len(libraries)
    return counts


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apk',required=True)
    parser.add_argument('--expected-certificate')
    parser.add_argument('--allow-debug-for-testing',action='store_true')
    parser.add_argument('--output',required=True)
    parser.add_argument('--source-commit')
    args=parser.parse_args()
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools'/'36.0.0'
    suffix='.bat' if os.name=='nt' else ''
    apksigner = str(tools/('apksigner'+suffix))
    signature=subprocess.check_output([apksigner,'verify','--verbose','--print-certs',args.apk],text=True)
    fingerprint=certificate_fingerprint(signature)
    if args.expected_certificate:
        if fingerprint!=args.expected_certificate.lower().replace(':',''):raise ValueError('Unexpected signing identity')
    elif not args.allow_debug_for_testing:raise ValueError('A pinned release signing fingerprint is required')
    if not args.allow_debug_for_testing and not args.source_commit:raise ValueError('Release source commit is required')
    if 'CN=Android Debug' in signature and not args.allow_debug_for_testing:raise ValueError('Debug signature cannot be published')
    aapt=tools/('aapt.exe' if os.name=='nt' else 'aapt')
    info=subprocess.check_output([str(aapt),'dump','badging',args.apk],text=True)
    validate_badging(info)
    with zipfile.ZipFile(args.apk) as archive:
        names=archive.namelist()
        if len(names)!=len(set(names)) or any('..' in Path(n).parts for n in names):raise ValueError('Malformed APK archive')
        abis=sorted({name.split('/')[1] for name in names if name.startswith('lib/')})
        if abis!=['arm64-v8a','x86_64']:raise ValueError('Unexpected APK architectures: '+str(abis))
        if archive.testzip():raise ValueError('APK ZIP integrity failure')
        manifest=inventory(archive)
        payload_digest=app_payload(archive)
        verify_decoder_scope(archive)
        counts = verify_native_libraries(archive)
    with open(args.apk,'rb') as source:apk_digest=hashlib.file_digest(source,'sha256').hexdigest()
    version, code = project_identity()
    result={'nativeLibraries':counts,'apk':Path(args.apk).name,'sha256':apk_digest,
            'certificateSha256':fingerprint,'debugTestOnly':args.allow_debug_for_testing,
            'package':'io.github.styayur.lgxt_assistant_mobile','version':version,'versionCode':code,'abis':abis,
            'signatureVerified':True,'fixture':False,'appPayloadSha256':payload_digest,
            'sdk':[line for line in info.splitlines() if line.startswith(('sdkVersion:','targetSdkVersion:'))]}
    if not args.allow_debug_for_testing:
        result.update(verify_release_schemes(apksigner, args.apk, signature, fingerprint, names))
    if args.source_commit:
        if not re.fullmatch('[a-fA-F0-9]{40}',args.source_commit):raise ValueError('Invalid source commit')
        result['sourceCommit']=args.source_commit.lower()
    sys.stdout.write(json.dumps(result)+'\n')
    result['inventory'] = manifest
    Path(args.output).write_text(json.dumps(result,indent=2),encoding='utf-8')


if __name__=='__main__':main()
