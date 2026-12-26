"""Editor write ordering and library queries, independent of Flet widgets."""
import threading

if __package__:
    from .question_documents import validate_document, document_key
else:
    from question_documents import validate_document, document_key


def key_for(doc):
    return 'question.' + document_key(doc['courseId'], doc['workId'], doc['questionId'])


def markdown(doc):
    body = [doc['title'], doc['courseName'], doc['workName'],
            doc['correctedMarkdown'] or doc['sourceText'], doc['solutionMarkdown']]
    return ('# ' + '\n\n'.join(body) + '\n').encode('utf-8')


def query(items, store, term='', mode='最近编辑'):
    def order(item):
        key, doc = item
        if mode == '最近学习':
            return store.get('read.' + key) or 0
        if mode == '按课程':
            return doc['courseName'], doc['courseId']
        return doc.get('updatedAt', '')

    result = []
    for key, doc in items.items():
        if bool(store.get('trash.' + key)) != (mode == '回收站'):
            continue
        if mode in ('收藏', '错题') and not store.get(mode + '.' + key):
            continue
        if term and not any(term.casefold() in doc.get(field, '').casefold() for field in
                            ('courseName', 'workName', 'title', 'sourceText', 'correctedMarkdown',
                             'recognizedText', 'latex', 'solutionMarkdown')):
            continue
        result.append((key, doc))
    return sorted(result, key=order, reverse=mode != '按课程')


class Editor:
    """One serialized writer per open editor. Invalidate old timers before every change."""
    def __init__(self, store, document, read, report, delay=1.2):
        self.store, self.document = store, document
        self.key = key_for(document)
        self.drafts = store.drafts() if hasattr(store, 'drafts') else None
        self.delay, self.read, self.report = delay, read, report
        self.lock = threading.RLock()
        self.generation, self.timer, self.closed = 0, None, False
        self.dirty = False
        if self.drafts:
            draft = self.drafts.get(self.key)
            if draft is not None:
                restored = validate_document(draft)
                if key_for(restored) != self.key:
                    raise ValueError('草稿编号不匹配')
                self.dirty = True
                self.document.update(restored)

    def invalidate(self):
        self.generation += 1
        if self.timer:
            self.timer.cancel()

    def change(self):
        with self.lock:
            if self.closed:
                return
            self.invalidate()
            self.dirty = True
            try:
                value = self.document | self.read()
                if self.drafts:
                    self.drafts.set(self.key, value)
                self.report('有未保存的修改', 'dirty')
            except (ValueError, OSError):
                self.report('草稿写入失败，请勿退出，检查空间后手动保存', 'error')
            self.timer = threading.Timer(self.delay, self.save, args=(self.generation,))
            self.timer.daemon = True
            self.timer.start()

    def save(self, generation=None):
        with self.lock:
            if self.closed or generation is not None and generation != self.generation:
                return False
            self.invalidate()
            self.report('保存中…', 'pending')
            try:
                value = validate_document(self.document | self.read())
                prior = self.store.get(self.key)
                if isinstance(prior, dict) and prior != value and prior | {'updatedAt': value['updatedAt']} == value:
                    value = prior
                if hasattr(self.store, 'save_document'):
                    self.store.save_document(self.key, value)
                else:
                    self.store.set(self.key, value)
                self.document.update(value)
                if self.drafts:
                    self.drafts.remove(self.key)
            except (ValueError, TypeError, OSError):
                self.dirty = True
                self.report('保存失败；编辑内容仍在此页，请检查空间与权限并重试', 'error')
                return False
            self.dirty = False
            self.report('已保存到本机 · ' + value['updatedAt'], 'saved')
            return True

    def flush(self, close=False):
        with self.lock:
            if self.closed:
                return True
            if (self.dirty or any(self.document.get(k) != v for k, v in self.read().items())) and not self.save():
                return False
            if close:
                self.closed = True
                self.invalidate()
            return True
