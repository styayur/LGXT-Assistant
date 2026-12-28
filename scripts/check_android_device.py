"""Install and exercise the actual candidate APK with adb/UIAutomator.

No real credentials, grades or model requests. Screenshots contain dummy inputs.
"""
import argparse
import secrets

if __package__:
    from .check_android_metadata import certificate_fingerprint
else:
    from check_android_metadata import certificate_fingerprint
import hashlib
import json
import os
import re
import subprocess
import time
import tempfile
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def editor_protection_snapshot(dump, package):
    """Read only AOSP API35 IME state; never retain raw dump/hints/text."""
    dump = dump.replace('\r\n', '\n')
    services = re.split(r'^Input method service state for [^\n]+:[ \t]*$', dump, flags=re.MULTILINE)
    if len(services) != 2:
        raise ValueError('Expected one current input method service state')
    body = services[1]
    editors = re.findall(r'^  mInputEditorInfo:\n((?:    [^\n]*\n)+)', body, re.MULTILINE)
    if len(editors) != 1:
        raise ValueError('Missing unique current IME EditorInfo')
    options = re.findall(r'inputType=0x([0-9a-fA-F]+) imeOptions=0x([0-9a-fA-F]+)', editors[0])
    packages = re.findall(r'packageName=([^\s]+)', editors[0])
    if len(options) != 1 or packages != [package]:
        raise ValueError('Password EditorInfo does not belong to this application')
    input_type, ime_options = (int(v, 16) for v in options[0])
    ready = all(re.search(r'(?:^|\s)'+key+r'=true(?=\s|$)', body) for key in
                ('mInputStarted','mInputViewStarted','mShowInputRequested','mIsInputViewShown'))
    if not ready or not input_type & 0x80 or not input_type & 0x80000 or input_type & 0x8000:
        raise ValueError('Password native input/suggestion protection not ready')
    if not ime_options & 0x1000000:
        raise ValueError('Password native no-personalized-learning bit absent')
    return {'package':package, 'inputType':input_type, 'imeOptions':ime_options,
            'verified':True, 'nativeInputViewReady':True, 'beforeProtectedFieldInjection':True}


def editor_protection_attestation(snapshot, apk_sha256, masked, empty_fields):
    """Serialize only fixed, typed protection metadata; never the raw probe."""
    package = 'io.github.styayur.lgxt_assistant_mobile'
    input_type, ime_options = snapshot.get('inputType'), snapshot.get('imeOptions')
    if (snapshot.get('package') != package or snapshot.get('verified') is not True
            or snapshot.get('nativeInputViewReady') is not True or masked is not True or empty_fields is not True
            or type(input_type) is not int or type(ime_options) is not int
            or not input_type & 0x80 or not input_type & 0x80000 or input_type & 0x8000
            or not ime_options & 0x1000000 or not re.fullmatch('[a-f0-9]{64}', apk_sha256)):
        raise ValueError('Invalid native editor protection attestation')
    return {'package':package, 'inputType':input_type, 'imeOptions':ime_options,
            'verified':True, 'nativeInputViewReady':True, 'masked':True,
            'beforeProtectedFieldInjection':True, 'emptyFieldsAtProbe':True, 'apkSha256':apk_sha256}


def inspect_input(path, historical=False):
    with Path(path).open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    records = json.loads((Path(__file__).resolve().parents[1] /
                          'packaging/android/quarantine.json').read_text())
    if historical:
        record = next(item for item in records if item['tag'] == 'v3.2.1')
        if digest != record['apkDigest']:
            raise ValueError('Historical APK differs from the frozen asset')
        return record
    if any(item['apkDigest'] == digest for item in records):
        raise ValueError('Quarantined APK must never be installed')
    return digest


def rejection_fixture(candidate, history, work):
    # A different, disposable key exercises Android's rejection without
    # installing historical bytes. No access to the durable signing identity.
    record = inspect_input(history, historical=True)
    tools = Path(os.environ['ANDROID_HOME'])/'build-tools'/'36.0.0'
    signer = str(tools/'apksigner')

    def cert(apk):
        return certificate_fingerprint(subprocess.check_output(
            [signer, 'verify', '--print-certs', apk], text=True, timeout=60))

    if cert(history) != record['certificateSHA256'] or cert(candidate) == record['certificateSHA256']:
        raise ValueError('Unexpected historical or candidate certificate')
    key = work/'test-only.p12'
    apk = work/'rejection-only.apk'
    env = dict(os.environ, LGXT_TEST_KEY=secrets.token_hex(24))
    subprocess.run(['keytool', '-genkeypair', '-alias', 'test-only', '-keystore', str(key),
                    '-keyalg', 'RSA', '-keysize', '2048', '-storetype', 'PKCS12',
                    '-validity', '2', '-dname', 'CN=Ephemeral CI',
                    '-storepass:env', 'LGXT_TEST_KEY'], env=env, timeout=60, check=True)
    subprocess.run([signer, 'sign', '--ks', str(key), '--ks-pass', 'env:LGXT_TEST_KEY',
                    '--out', str(apk), candidate], env=env, timeout=60, check=True)
    if cert(apk) in {record['certificateSHA256'], cert(candidate)}:
        raise ValueError('Expected a distinct test signer')
    return apk, record


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apk',required=True)
    parser.add_argument('--output',default='build/android/device')
    parser.add_argument('--fixture',action='store_true')
    parser.add_argument('--historical-read-only')
    parser.add_argument('--previous-beta-apk')
    parser.add_argument('--backup-roundtrip',action='store_true',help='Import synthetic notes through the ordinary release APK picker')
    parser.add_argument('--password-privacy',action='store_true')
    args=parser.parse_args()
    inspect_input(args.apk)
    if args.previous_beta_apk:
        inspect_input(args.previous_beta_apk)
    if args.historical_read_only and not args.password_privacy:
        raise ValueError('Signer rejection requires the disposable CI emulator')
    selector=[]
    if args.password_privacy:
        if os.environ.get('GITHUB_ACTIONS')!='true':
            raise ValueError('Privacy probe requires the remote disposable CI emulator')
        devices=subprocess.check_output(['adb','devices'],text=True).splitlines()
        serials=[line.split()[0] for line in devices if len(line.split())==2 and line.split()[1]=='device']
        if len(serials)!=1 or not re.fullmatch(r'emulator-\d+',serials[0]):
            raise ValueError('Privacy probe requires exactly one disposable emulator')
        selector=['-s',serials[0]]
    expected_note='native-fixture-note' if args.fixture else 'native-fixture-note-saved'
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    def adb(*args):
        return subprocess.check_output(['adb',*selector,*args],timeout=90)
    def shell(*args):return adb('shell',*args).decode('utf-8',errors='replace')
    if args.password_privacy and (shell('getprop','ro.kernel.qemu').strip()!='1' or shell('getprop','ro.build.version.sdk').strip()!='35'):
        raise ValueError('Password privacy probe requires disposable API35')
    def screen(name): (out/(name+'.png')).write_bytes(adb('exec-out','screencap','-p'))
    def tree():
        shell('uiautomator','dump','/sdcard/lgxt-acceptance.xml')
        raw=shell('cat','/sdcard/lgxt-acceptance.xml')
        (out/'latest-ui.xml').write_text(raw,encoding='utf-8')
        return ET.fromstring(raw)
    def nodes_containing(root,text):
        return [node for node in root.iter('node') if text.casefold() in (node.get('text','')+' '+node.get('content-desc','')).casefold()]
    def wait_text(text):
        deadline=time.monotonic()+75
        while time.monotonic()<deadline:
            root=tree()
            if nodes_containing(root,text):return root
            time.sleep(1)
        screen('failure')
        raise AssertionError('Android UI not ready: '+text)
    def tap_node(node):
        x1,y1,x2,y2=map(int,re.findall(r'\d+',node.get('bounds')))
        # UIAutomator teardown can briefly retain input focus after its dump.
        time.sleep(.5)
        shell('input','tap',str((x1+x2)//2),str((y1+y2)//2))
    def tap_text(text):
        # File-picker return and Flutter dialogs can expose semantics while the
        # entrance animation still moves the touch target. Use settled bounds.
        wait_text(text)
        time.sleep(.6)
        node=nodes_containing(wait_text(text),text)[-1]
        with (out/'actions.txt').open('a',encoding='utf-8') as actions:
            actions.write(f"tap {text}: {node.get('bounds')}\n")
        tap_node(node)
    def confirm_import():
        # Retry only while the same explicit confirmation is still open. This
        # neither retries a network write nor accepts a failed restore: the
        # document's exact exported content is asserted after the dialog closes.
        for attempt in range(3):
            tap_text('确认导入')
            time.sleep(1)
            if not nodes_containing(tree(),'导入本地备份'):return
            with (out/'actions.txt').open('a',encoding='utf-8') as actions:
                actions.write(f'Import confirmation still open after tap {attempt+1}\n')
        screen('confirmation-failure')
        raise AssertionError('Import confirmation did not activate')

    def confirm_backup_save():
        # Do not seed or re-open Downloads while a Save picker still has focus.
        # Retry only the same picker action and require the offline UI to return.
        for _ in range(3):
            tap_text('SAVE')
            time.sleep(1)
            root = tree()
            if nodes_containing(root, '导入备份 / 恢复'):
                return
            if not nodes_containing(root, 'SAVE'):
                wait_text('导入备份 / 恢复')
                return
        screen('backup-save-failure')
        raise AssertionError('The synthetic backup Save picker did not return to the app')

    def cancel_http_consent():
        # Flutter can retain the modal input barrier briefly after semantics
        # appear. Retry only this negative action while the same dialog exists;
        # never accept consent or retry login/submission requests.
        # The login checkbox also contains the dialog title. Only the unique
        # approval action establishes that the consent modal is still present.
        wait_text('允许并登录')
        for attempt in range(3):
            tap_text('取消')
            time.sleep(1)
            if not nodes_containing(tree(),'允许并登录'):
                return
            with (out/'actions.txt').open('a',encoding='utf-8') as actions:
                actions.write(f'HTTP consent remains open after cancel tap {attempt+1}\n')
        screen('http-cancel-failure')
        raise AssertionError('HTTP consent cancellation did not activate')

    def scroll_to(text):
        for _ in range(20):
            root=tree()
            nodes=nodes_containing(root,text)
            if nodes:return nodes[-1]
            shell('input','swipe','500','1500','500','1000','1000')
        screen('scroll-failure');raise AssertionError('Cannot find '+text)
    package='io.github.styayur.lgxt_assistant_mobile'
    if (args.backup_roundtrip or args.previous_beta_apk) and shell('getprop','ro.kernel.qemu').strip()!='1':
        raise ValueError('Synthetic backup injection requires a disposable Android emulator')
    upgrade_incompatible=None
    migration_probe = None
    if args.historical_read_only:
        with tempfile.TemporaryDirectory() as temp:
            fixture, record = rejection_fixture(args.apk, args.historical_read_only, Path(temp))
            migration_probe = {'readOnlyHistory': record, 'ephemeralApkSha256': inspect_input(fixture)}
            if 'Success' not in adb('install',str(fixture)).decode():
                raise ValueError('Test-only rejection fixture install failed')
        upgrade=subprocess.run(['adb',*selector,'install','-r',args.apk],capture_output=True,timeout=90)
        if upgrade.returncode==0 or b'INSTALL_FAILED_UPDATE_INCOMPATIBLE' not in upgrade.stdout+upgrade.stderr:
            raise AssertionError('Android did not reject a foreign signing key')
        upgrade_incompatible=True
        adb('uninstall',package)
    metrics = {}
    def launch():
        return shell('am','start','-W','-n',package+'/.MainActivity')

    def profile(label, apk):
        start = time.monotonic()
        am = launch()
        root = wait_text('登录理工学堂')
        ready = time.monotonic()
        info = shell('dumpsys','meminfo',package)
        match = re.search(r'TOTAL PSS:\s*(\d+)', info)
        code = shell('pm','path',package).splitlines()[0].split(':',1)[1]
        # Android randomizes /data/app/~~.../package-.../base.apk. Never pass
        # that device-supplied path to a shell. Verify the installed file itself.
        if (not re.fullmatch(r'/data/app/(?:[A-Za-z0-9_~+=.-]+/)+base\.apk',code)
                or '..' in code.split('/') or not code.split('/')[-2].startswith(package+'-')):
            raise AssertionError('Unexpected package code path')
        with tempfile.TemporaryDirectory() as tmp:
            installed_apk = Path(tmp)/'base.apk'
            adb('pull',code,str(installed_apk))
            installed = installed_apk.stat().st_size
            if hashlib.sha256(installed_apk.read_bytes()).digest() != hashlib.sha256(Path(apk).read_bytes()).digest():
                raise AssertionError('Installed APK differs from input')
        metrics[label] = {'activityMs': int(re.search(r'TotalTime:\s*(\d+)',am)[1]),
                          'loginVisibleMs': round(1000*(ready-start)), 'pssKiB': int(match[1]),
                          'apkBytes': Path(apk).stat().st_size, 'installedBaseApkBytes': installed, 'installedHashMatched': True}
        return root

    def open_library(label):
        node = scroll_to('离线打开本地资料')
        started = time.monotonic()
        tap_node(node)
        wait_text('导入备份 / 恢复')
        metrics[label]['libraryNavigationMs'] = round(1000*(time.monotonic()-started))
    if args.previous_beta_apk:
        if 'Success' not in adb('install',args.previous_beta_apk).decode():raise ValueError('Previous beta installation failed')
        profile('previous',args.previous_beta_apk)
        open_library('previous')
        tap_text('导出备份');confirm_backup_save()
        key='question.'+hashlib.sha256(json.dumps(['native-test','backup-test','1']).encode()).hexdigest()
        document={'schemaVersion':1,'courseId':'native-test','workId':'backup-test','questionId':'1',
                  'title':'Beta migration — synthetic','courseName':'Synthetic migration test',
                  'workName':'Synthetic backup test','sourceText':'No real platform data',
                  'correctedMarkdown':'','solutionMarkdown':'migration-fixture-note','originalImage':'','sources':[]}
        seed=out/'migration-seed.json'
        seed.write_text(json.dumps({'schemaVersion':1,'documents':{key:document}}),encoding='utf-8')
        adb('push',str(seed),'/sdcard/Download/LGXT-study-notes.json')
        tap_text('导入备份 / 恢复');tap_text('LGXT-study-notes.json');confirm_import()
        tap_text('打开本地笔记');scroll_to('migration-fixture-note')
        shell('am','force-stop',package)
        shell('rm','-f','/sdcard/Download/LGXT-study-notes.json')
    if 'Success' not in adb('install','-r',args.apk).decode():raise ValueError('APK installation failed')
    shell('logcat','-c')
    root=profile('current',args.apk);screen('login-native')
    edits=[node for node in root.iter('node') if node.get('class')=='android.widget.EditText']
    if len(edits)!=2:raise AssertionError('Expected two native editable login fields')
    editor_protection=None
    if args.password_privacy:
        empty_fields=all(not node.get('text','') for node in edits)
        if not empty_fields:
            raise AssertionError('Editor privacy readback requires an empty login form')
        tap_node(edits[1])
        deadline=time.monotonic()+40
        while True:
            try:
                snapshot=editor_protection_snapshot(shell('dumpsys','input_method'),package)
                break
            except ValueError:
                if time.monotonic()>=deadline:raise
                time.sleep(.3)
        editor_protection=editor_protection_attestation(snapshot,
            hashlib.sha256(Path(args.apk).read_bytes()).hexdigest(),
            edits[1].get('password')=='true', empty_fields)
        # The readback requires a visible current IME before dismissing it.
        # No account/password text has been injected for this measurement.
        shell('input','keyevent','4')
        time.sleep(.3)
    for index,value in enumerate(['fixture-user','fixture-password']):
        # The Android keyboard changes the scroll viewport. Re-query bounds
        # for each field instead of reusing positions from before it opened.
        current=[node for node in tree().iter('node') if node.get('class')=='android.widget.EditText']
        tap_node(current[index])
        shell('input','text',value)
        time.sleep(.5)
        shell('input','keyevent','4')
        time.sleep(.3)
    tap_text('登录理工学堂')
    passed=['install','first launch']
    if args.fixture:
        wait_text('允许明文 HTTP');tap_text('允许并登录')
        wait_text('刷新作业状态');tap_text('课程');tap_text('Fixture physics')
        tap_text('查看题目');screen('question-native-fixture')
        tap_text('提交成绩');wait_text('确认提交成绩');tap_text('取消')
        tap_text('提交成绩');tap_text('确认提交');wait_text('Fixture accepted')
        tap_node(scroll_to('查看原图 / 识别公式 / AI 分析'))
        wait_text('题目与解答');screen('document-native-fixture')
        # UIAutomator omits Flutter TextField hint/label text. Locate the note
        # field immediately before the visible model-settings section instead.
        anchor=scroll_to('模型设置')
        anchor_top=int(re.findall(r'\d+',anchor.get('bounds'))[1])
        fields=[node for node in tree().iter('node') if node.get('class')=='android.widget.EditText'
                and int(re.findall(r'\d+',node.get('bounds'))[3])<=anchor_top]
        if not fields:raise AssertionError('Solution note field not visible before model settings')
        tap_node(fields[-1])
        time.sleep(.3);screen('keyboard-native-fixture')
        shell('input','text','native-fixture-note');shell('input','keyevent','4')
        wait_text('已保存到本机')
        passed.append('automatic note save after keyboard edit')
        tap_node(scroll_to('保存学习材料'));wait_text('已保存到本机')
        screen('saved-native-fixture')
        tap_node(scroll_to('使用 AI 分析此题'));wait_text('视觉')
        screen('vision-rejected-native-fixture')
        passed+=['fixture-only explicit HTTP approval completes without a server login request',
                 'fixture course/assignment/question','submission cancel and confirm (no server)',
                 'note edit and save','unconfirmed vision rejected before provider request']
    else:
        cancel_http_consent()
        wait_text('已阻止明文 HTTP');screen('http-blocked-native')
        open_library('current');wait_text('本地资料');screen('library-native')
        passed+=['HTTP blocked with dummy credentials','offline library']
        if args.previous_beta_apk:
            tap_text('打开本地笔记');scroll_to('migration-fixture-note');screen('previous-beta-note-preserved')
            shell('input','keyevent','4');wait_text('本地资料')
            passed.append('previous signed beta upgrades in place and preserves its schema-1 note')
        if args.backup_roundtrip:
            # Export through Android first so the picker indexes a real document.
            # Replace only that disposable emulator test file with synthetic notes.
            tap_text('导出备份');confirm_backup_save();wait_text('本地资料')
            key='question.'+hashlib.sha256(json.dumps(['native-test','backup-test','1']).encode()).hexdigest()
            document={'schemaVersion':1,'courseId':'native-test','workId':'backup-test','questionId':'1',
                      'title':'Native acceptance — synthetic','courseName':'Synthetic offline test',
                      'workName':'Synthetic backup test','sourceText':'No real platform data',
                      'correctedMarkdown':'','solutionMarkdown':'native-fixture-note','originalImage':'','sources':[]}
            seed=out/'synthetic-note-backup.json'
            seed.write_text(json.dumps({'schemaVersion':1,'documents':{key:document}}),encoding='utf-8')
            device_backup='/sdcard/Download/LGXT-study-notes.json'
            adb('push',str(seed),device_backup)
            tap_text('导入备份 / 恢复');tap_text('LGXT-study-notes.json');confirm_import()
            tap_text('打开本地笔记');tap_node(scroll_to('native-fixture-note'))
            shell('input','text','-saved');shell('input','keyevent','4')
            tap_node(scroll_to('保存学习材料'));wait_text('已保存到本机')
            shell('rm',device_backup)
            passed.append('ordinary release APK imports a synthetic document through native picker')
    shell('input','keyevent','3');launch()
    wait_text('题目与解答' if args.fixture or args.backup_roundtrip else '本地资料')
    if args.backup_roundtrip:
        if 'Success' not in adb('install','-r',args.apk).decode():
            raise AssertionError('Same-certificate reinstall failed')
        passed.append('same-certificate reinstall (notes checked after restart)')
    shell('am','force-stop',package)
    if args.fixture:
        shell('svc','wifi','disable')
        shell('svc','data','disable')
    started = time.monotonic()
    launch()
    if args.fixture:
        wait_text('历史缓存')
        metrics['cacheVisibleMs'] = round(1000*(time.monotonic()-started))
        wait_text('Fixture assignment')
        wait_text('重试刷新')
        screen('offline-cached-home')
        shell('svc','data','enable')
        tap_text('重试刷新')
        started = time.monotonic()
        wait_text('刷新作业状态')
        metrics['syntheticRevalidateVisibleMs'] = round(1000*(time.monotonic()-started))
        shell('svc','wifi','enable')
        wait_text('平台数据')
        screen('encrypted-session-restored-native-fixture')
        passed.append('offline snapshot after process kill and synthetic revalidation on reconnect')
        passed.append('device encrypted synthetic token session restores after process termination and validates')
        tap_text('本地资料')
        wait_text('当前账号')
    else:
        wait_text('登录理工学堂');screen('restart-native')
    if args.fixture or args.backup_roundtrip:
        if not args.fixture:
            tap_node(scroll_to('离线打开本地资料'))
        tap_text('打开本地笔记')
        scroll_to('native-fixture-note');screen('restored-native-fixture')
        passed.append('note survives process termination')
        shell('input','keyevent','4');wait_text('本地资料')
        screen('back-native-fixture')
        tap_text('导出备份');confirm_backup_save();wait_text('本地资料')
        # Change the saved value after exporting, so import must actually
        # restore content rather than merely reopen an unchanged document.
        tap_text('打开本地笔记')
        tap_node(scroll_to('native-fixture-note'))
        shell('input','text','-after-export');shell('input','keyevent','4')
        tap_node(scroll_to('保存学习材料'));wait_text('已保存到本机')
        shell('input','keyevent','4');wait_text('本地资料')
        tap_text('导入备份 / 恢复');tap_text('LGXT-study-notes.json')
        wait_text('导入本地备份');confirm_import()
        wait_text('打开本地笔记');tap_text('打开本地笔记')
        restored=scroll_to('native-fixture-note')
        if restored.get('text')!=expected_note:
            raise AssertionError('Native backup import did not restore exported note: '+str(restored.attrib))
        screen('backup-restored-native-fixture')
        passed+=['system back navigation','native file-picker backup export/import']
    if args.fixture:
        shell('input','keyevent','4');wait_text('本地资料')
        tap_text('设置');tap_node(scroll_to('退出登录并清除设备会话'));wait_text('登录理工学堂')
        shell('am','force-stop',package);launch()
        wait_text('登录理工学堂');screen('restart-native')
        tap_node(scroll_to('离线打开本地资料'))
        wait_text('尚无保存的资料')
        passed.append('logout clears device session across process termination')
        passed.append('account notes hidden from unassigned offline library after logout')
    log=shell('logcat','-d');(out/'logcat.txt').write_text(log,encoding='utf-8')
    network_probe = None
    for line in log.splitlines():
        if 'LGXT_NETWORK_PROBE=' in line:
            network_probe = json.loads(line.split('LGXT_NETWORK_PROBE=',1)[1])
    if 'FATAL EXCEPTION' in log or 'Traceback (most recent call last)' in log:
        raise AssertionError('Native/Python crash in logcat')
    if args.fixture and 'LGXT_NATIVE_CHECKS=' not in log:raise AssertionError('Native decoder checks not reported')
    report={'measurements':metrics,'package':package,'apkSha256':hashlib.sha256(Path(args.apk).read_bytes()).hexdigest(),
            'abi':shell('getprop','ro.product.cpu.abi').strip(),
            'android':shell('getprop','ro.build.version.release').strip(),
            'fixture':args.fixture,'syntheticDocuments':args.fixture or args.backup_roundtrip,'passed':passed+['background resume','force-stop restart'],
            'historicalUpgradeIncompatible':upgrade_incompatible,
            'migrationProbe':migration_probe,
            'previousBetaInPlaceUpgrade':bool(args.previous_beta_apk),
            'previousBetaApk':Path(args.previous_beta_apk).name if args.previous_beta_apk else None,
            'previousBetaApkSha256':hashlib.sha256(Path(args.previous_beta_apk).read_bytes()).hexdigest() if args.previous_beta_apk else None,
            'credentialFreeNetworkProbe':network_probe,'editorProtection':editor_protection,
            'not_covered':['real platform','paid provider','physical ARM64 device','vendor-specific behaviour']}
    (out/'acceptance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    sys.stdout.write(json.dumps(report,ensure_ascii=False)+'\n')


if __name__=='__main__':
    try:main()
    except Exception:
        output=Path(sys.argv[sys.argv.index('--output')+1] if '--output' in sys.argv else 'build/android/device')
        output.mkdir(parents=True,exist_ok=True)
        with (output/'failure-logcat.txt').open('wb') as target:
            subprocess.run(['adb','logcat','-d'],stdout=target,timeout=30,check=False)
        raise
