"""Signing gates reject absent credentials, wrong identities and synthetic payloads."""
import base64
import io
import zipfile
import pytest
from scripts.sign_android_apk import signing_configuration
from scripts.check_android_metadata import validate_badging, app_payload


def test_signing_credentials_fail_closed():
    identity={'certificateSha256':'a'*64}
    env={'ANDROID_CERTIFICATE_SHA256':'a'*64,'ANDROID_KEYSTORE_PASSWORD':'synthetic fixture only',
         'ANDROID_KEYSTORE_BASE64':base64.b64encode(b'fixture'*300).decode()}
    assert signing_configuration(env,identity)[0]=='a'*64
    for key in env:
        incomplete=dict(env);incomplete.pop(key)
        with pytest.raises(ValueError):signing_configuration(incomplete,identity)
    with pytest.raises(ValueError):signing_configuration(dict(env,ANDROID_CERTIFICATE_SHA256='b'*64),identity)
    with pytest.raises(ValueError):signing_configuration(dict(env,ANDROID_KEYSTORE_BASE64='invalid!'),identity)
    with pytest.raises(ValueError):signing_configuration(dict(env,GITHUB_ACTIONS='true',GITHUB_REF='refs/heads/unreviewed'),identity)


def test_manifest_and_fixture_boundary():
    info="package: name='io.github.styayur.lgxt_assistant_mobile' versionCode='11' versionName='3.6.0'\nsdkVersion:'24'\ntargetSdkVersion:'36'"
    validate_badging(info)
    stale="package: name='io.github.styayur.lgxt_assistant_mobile' versionCode='6' versionName='3.3.2'\nsdkVersion:'24'\ntargetSdkVersion:'36'"
    previous=info.replace("versionCode='11' versionName='3.6.0'","versionCode='9' versionName='3.4.1'")
    last=info.replace("versionCode='11' versionName='3.6.0'","versionCode='8' versionName='3.4.0'")
    for bad in [last,previous,info.replace("versionCode='11' versionName='3.6.0'", "versionCode='10' versionName='3.5.0'"),info.replace("sdkVersion:'24'","sdkVersion:'23'"),info.replace("versionCode='11'","versionCode='3'"),stale,info+'\napplication-debuggable']:
        with pytest.raises(ValueError):validate_badging(bad)
    for fixture in [False,True]:
        payload=io.BytesIO()
        with zipfile.ZipFile(payload,'w') as app:
            app.writestr('main.pyc',b'synthetic compiled entry')
            if fixture:app.writestr('app_under_test.pyc',b'synthetic fixture')
        apk=io.BytesIO()
        with zipfile.ZipFile(apk,'w') as archive:archive.writestr('assets/app.zip',payload.getvalue())
        with zipfile.ZipFile(apk) as archive:
            if fixture:
                with pytest.raises(ValueError):app_payload(archive)
            else:assert len(app_payload(archive))==64


@pytest.mark.parametrize('case', ['valid', 'wrong-key', 'two-signers', 'missing-v1', 'missing-v2',
                                  'missing-v3', 'missing-rsa', 'extra-signer', 'legacy-name'])
def test_release_requires_consistent_certificate_and_all_schemes(monkeypatch, case):
    from scripts.check_android_metadata import verify_release_schemes

    pin = 'ab' * 32
    names = ['META-INF/MANIFEST.MF', 'META-INF/CERT.SF', 'META-INF/CERT.RSA']
    if case == 'missing-rsa':
        names.pop()
    if case == 'legacy-name':
        names = [n.replace('CERT.', 'LGXT-AND.') for n in names]
    if case == 'extra-signer':
        names.append('META-INF/OTHER.RSA')

    def report(schemes, digest):
        count = 2 if case == 'two-signers' else 1
        lines = [f'Number of signers: {count}', f'Signer #1 certificate SHA-256 digest: {digest}']
        for scheme in ('v1', 'v2', 'v3', 'v3.1'):
            ok = scheme in schemes and case != 'missing-' + scheme
            lines.append(f'Verified using {scheme} scheme (test): {str(ok).lower()}')
        return '\n'.join(lines)

    def jar_probe(command, text):
        assert command == ['apksigner', 'verify', '--verbose', '--print-certs',
                           '--min-sdk-version', '23', '--max-sdk-version', '23', 'candidate.apk']
        return report(['v1'], 'cd' * 32 if case == 'wrong-key' else pin)

    monkeypatch.setattr('subprocess.check_output', jar_probe)
    modern = report(['v2', 'v3', 'v3.1'], pin)
    args = ('apksigner', 'candidate.apk', modern, pin, names)
    if case == 'valid':
        assert verify_release_schemes(*args) == {
            'signatureSchemes': ['v1', 'v2', 'v3'], 'jarCertificateEntry': 'META-INF/CERT.RSA'}
    else:
        with pytest.raises(ValueError):
            verify_release_schemes(*args)
