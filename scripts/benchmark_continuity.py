"""Synthetic local benchmark, also runnable against a clean historical checkout."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time
import zipfile

def sample(action, count=5):
    samples = []
    for _ in range(count):
        start = time.perf_counter()
        action()
        samples.append(round((time.perf_counter() - start) * 1000, 2))
    return statistics.median(samples)

def measure(apk):
    from mobile.src.local_store import LocalStore
    from mobile.src.question_documents import document_key, validate_document
    from mobile.src.study_overview import overview
    results = {}
    with zipfile.ZipFile(apk) as archive:
        results['apkBytes'] = apk.stat().st_size
        for prefix in ('lib/arm64-v8a/', 'lib/x86_64/', 'assets/'):
            results[prefix] = sum(i.compress_size for i in archive.infolist() if i.filename.startswith(prefix))
    for count in (1, 500):
        with tempfile.TemporaryDirectory() as path:
            store = LocalStore(path)
            docs = {}
            for i in range(count):
                key = 'question.' + document_key(1, 1, i)
                docs[key] = validate_document(dict(schemaVersion=1, courseId=1, workId=1,
                    questionId=i, solutionMarkdown='合成资料' * 1024))
            store.import_backup(json.dumps(dict(schemaVersion=1, documents=docs)).encode())
            results[str(count)] = dict(
                bytes=store.path.stat().st_size, openMs=sample(lambda: LocalStore(path)),
                listMs=sample(store.documents),
                saveMs=sample(lambda: store.save_document(key, validate_document(docs[key]))))
    courses = [dict(courseId=i) for i in range(20)]
    works = [dict(workId=i, expireTime='2027-01-01 08:00:00') for i in range(10)]
    results['overview200Ms'] = sample(lambda: overview(courses, lambda _: (True, works)))
    return results

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('apk', type=Path)
    parser.add_argument('--root', default='.')
    args = parser.parse_args()
    sys.path.insert(0, str(Path(args.root).resolve()))
    print(json.dumps(measure(args.apk), indent=2))
