"""LGXT transport: finite read retries, no automatic write replay."""
import io
from collections import OrderedDict
from contextlib import suppress
import ipaddress
import os
import secrets
import socket
import threading
import time
import warnings
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter

# The official HTTP endpoint responds; HTTPS could not be verified. Fail closed.
# Never rewrite that HTTP base to HTTPS, and never disable certificate validation.
BASE_URL = os.environ.get('LGXT_API_BASE', 'http://lgxt.wutp.com.cn/api')
TIMEOUT = (5, 10)
DASHBOARD_DEADLINE_SECONDS = 20
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
INSECURE_WARNING = 'HTTP 明文兼容：账号、密码、令牌和成绩可能被窃取或篡改。'
READ_ENDPOINTS = frozenset(('userInfo', 'myCourses', 'myCourseWorks', 'showQuestions'))
TRANSIENT = frozenset((429, 500, 502, 503, 504))
HTTP_BLOCKED = '已阻止明文 HTTP。平台 HTTPS 尚未验证；请阅读风险并明确启用不安全兼容模式。'
HTTPS_UPGRADE_BLOCKED = '已拒绝将 HTTP 升级为 HTTPS：平台安全传输未验证，未发起该请求。'
TIMEOUT_MESSAGE = '网络错误：操作已超过时间上限，请重试'
CANCELLED_MESSAGE = '已取消网络请求'
SESSION_ENDPOINTS = frozenset(('login', 'userInfo', 'myCourses'))


class Outcome(tuple):
    """(ok, payload) plus a failure class that does not change existing unpacking."""

    def __new__(cls, ok, payload, *, kind='ok', retryable=False, auth_invalid=False, code=None):
        value = tuple.__new__(cls, (ok, payload))
        value.kind = kind
        value.retryable = retryable
        value.auth_invalid = auth_invalid
        value.code = code if type(code) in (int, str) else None
        return value


class Deadline:
    """Monotonic budget for one user operation, including retries and backoff."""

    def __init__(self, seconds):
        self.seconds = float(seconds)
        self.started = time.monotonic()
        self.end = self.started + max(0.0, self.seconds)

    def remaining(self):
        return self.end - time.monotonic()

    def expired(self):
        return self.remaining() <= 0


def platform_message(result, fail_msg, secret=None):
    """Surface the platform msg from v3.2.1 without echoing secrets or URLs."""
    message = result.get('msg') if isinstance(result, dict) else None
    if not isinstance(message, str):
        return fail_msg + '：平台拒绝请求，请检查账号或作业状态'
    text = ' '.join(message.split())
    if secret:
        text = text.replace(secret, '***')
    if not text:
        return fail_msg + '：平台拒绝请求，请检查账号或作业状态'
    return f'{fail_msg}：{text[:180]}'


def network_failure(insecure):
    if insecure:
        return '网络错误：连接失败或超时，请检查网络'
    return '网络错误：连接失败或超时，请检查网络与 TLS 证书'


def _json_object(response):
    try:
        value = response.json()
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, dict) else None


def validate_image(data):
    from PIL import Image
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError('图片为空或超过 8 MB')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=('PNG', 'JPEG', 'WEBP')) as image:
                if image.format not in ('PNG', 'JPEG', 'WEBP'):
                    raise ValueError('仅支持 PNG、JPEG、WebP 图片')
                if image.width * image.height > MAX_IMAGE_PIXELS or getattr(image, 'n_frames', 1) != 1:
                    raise ValueError('图片像素或帧数超过限制')
                mime = Image.MIME[image.format]
                image.verify()
            # JPEG verify() does not decode its scanlines. Reopen after verify
            # and actually decode within the already checked size/frame limits.
            with Image.open(io.BytesIO(data), formats=('PNG', 'JPEG', 'WEBP')) as image:
                image.load()
        return mime
    except Exception as exc:
        raise ValueError('图片格式无效或超过解码限制') from exc


class APIClient:
    def __init__(self, base_url=BASE_URL, *, allow_insecure=False, retries=2):
        parsed = urlsplit(base_url)
        if (parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment):
            raise ValueError('无效的平台 API 地址')
        default_port = 80 if parsed.scheme == 'http' else 443
        if parsed.port is not None:
            if parsed.port != default_port:
                raise ValueError('不支持的平台端口')
        self.base_url = base_url.rstrip('/')
        self.allow_insecure = bool(allow_insecure)
        self.insecure = parsed.scheme == 'http'
        self.retries = max(0, min(3, int(retries)))
        # Match the v3.2.1 client. Do not advertise JSON-only acceptance.
        self.headers = {
            'Accept': '*/*',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        self._lock = threading.RLock()
        self._op = 0
        self._open_session()
        self._cache = {}
        self._image_cache = OrderedDict()
        self.authentication_rejected = False
        self.last_outcome = None

    def _open_session(self):
        session = requests.Session()
        session.trust_env = False
        adapter = HTTPAdapter(pool_connections=2, pool_maxsize=2, max_retries=0)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        self.session = session

    def logout(self):
        with self._lock:
            self.headers.pop("Authorization", None)
            self.session.headers.pop("Authorization", None)
            self.session.cookies.clear()
            self._cache.clear()
            self._image_cache.clear()

    def cancel(self):
        self._op += 1
        session = self.session
        # A racing request can already have closed this session. Logout must
        # still replace it; a close failure is not an authentication result.
        with suppress(Exception):
            session.close()
        with self._lock:
            if session is self.session:
                self._open_session()

    def _outcome(self, ok, payload, *, kind="ok", retryable=False, auth_invalid=False, code=None):
        if auth_invalid:
            self.authentication_rejected = True
        outcome = Outcome(ok, payload, kind=kind, retryable=retryable, auth_invalid=auth_invalid, code=code)
        self.last_outcome = outcome
        return outcome

    def _proves_auth_invalid(self, endpoint, status=None, code=None):
        if endpoint not in SESSION_ENDPOINTS:
            return False
        if status in (401, 403):
            return True
        return code in (-1, "-1")

    def _timeout_for(self, deadline):
        if deadline is None:
            return TIMEOUT
        remain = deadline.remaining()
        if remain <= 0.25:
            return None
        connect = min(TIMEOUT[0], remain)
        read = min(TIMEOUT[1], max(0.25, remain - connect))
        return (connect, read)

    def _delay(self, attempt, response=None, deadline=None, op=None):
        from email.utils import parsedate_to_datetime
        from datetime import datetime, timezone
        delay = min(4, 0.25 * 2 ** attempt + secrets.SystemRandom().uniform(0, 0.25))
        if response is not None:
            value = response.headers.get('Retry-After', '')
            try:
                seconds = float(value)
            except (ValueError, TypeError):
                try:
                    seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
                except (ValueError, TypeError, OverflowError):
                    seconds = 0
            if seconds > 10:
                return False  # Never retry earlier than a long Retry-After.
            delay = max(delay, seconds)
        if op is not None and op != self._op:
            return False
        if deadline is not None and deadline.remaining() <= delay:
            return False
        time.sleep(delay)
        return op is None or op == self._op

    def _post(self, endpoint, data=None, fail_msg='请求失败', secret=None, deadline=None):
        self.authentication_rejected = False
        op = self._op
        if self.insecure and not self.allow_insecure:
            return self._outcome(False, HTTP_BLOCKED, kind='policy')
        url = self.base_url + '/' + endpoint
        # An HTTP platform must stay on HTTP. Do not call the unverified HTTPS transport.
        if self.insecure and urlsplit(url).scheme != 'http':
            return self._outcome(False, HTTPS_UPGRADE_BLOCKED, kind='policy')
        readonly = endpoint in READ_ENDPOINTS
        key = (endpoint, repr(data))

        def timed_out(sent=False):
            if endpoint == 'submitAnswer':
                message = ('结果待核实：连接中断或超时，服务器可能已提交；请在平台检查。'
                           if sent else '已停止等待，本次未提交。')
                return self._outcome(False, message, kind='timeout', retryable=False)
            return self._outcome(False, TIMEOUT_MESSAGE, kind='timeout', retryable=True)

        def cancelled(sent=False):
            if endpoint == 'submitAnswer' and sent:
                return self._outcome(False, '结果待核实：连接中断或超时，服务器可能已提交；请在平台检查。',
                                     kind='cancelled', retryable=False)
            return self._outcome(False, CANCELLED_MESSAGE, kind='cancelled', retryable=endpoint != 'submitAnswer')

        with self._lock:
            cached = self._cache.get(key)
            if readonly and endpoint != 'showQuestions' and cached and cached[0] > time.monotonic():
                return cached[1]
            for attempt in range((self.retries if readonly else 0) + 1):
                if op != self._op:
                    return cancelled(sent=attempt > 0)
                if deadline is not None and deadline.expired():
                    return timed_out(sent=attempt > 0)
                timeout = self._timeout_for(deadline)
                if timeout is None:
                    return timed_out(sent=attempt > 0)
                response = None
                sent = False
                try:
                    sent = True
                    response = self.session.post(url, headers=self.headers, data=data, timeout=timeout,
                                                 allow_redirects=False, verify=True)
                    if op != self._op:
                        return cancelled(sent=True)
                    status = response.status_code
                    auth_invalid = self._proves_auth_invalid(endpoint, status=status)
                    if readonly and status in TRANSIENT and attempt < self.retries:
                        if self._delay(attempt, response, deadline, op):
                            continue
                        if deadline is not None and deadline.expired():
                            return timed_out(sent=True)
                    if endpoint == 'submitAnswer' and (status >= 500 or 300 <= status < 400):
                        return self._outcome(False, '结果待核实：服务器未给出可靠确认；请在平台检查，勿直接重试。',
                                             kind='server', retryable=False)
                    if 300 <= status < 400:
                        location = response.headers.get('Location') or ''
                        if urlsplit(location).scheme == 'https':
                            return self._outcome(False, HTTPS_UPGRADE_BLOCKED, kind='policy')
                        return self._outcome(False, '已阻止平台重定向，请检查 API 配置', kind='policy')
                    if status >= 400:
                        detail = ''
                        detail_code = None
                        parsed = _json_object(response)
                        if isinstance(parsed, dict):
                            if type(parsed.get('code')) in (int, str):
                                detail_code = parsed['code']
                            if isinstance(parsed.get('msg'), str):
                                text = ' '.join(parsed['msg'].split())
                                if secret:
                                    text = text.replace(secret, '***')
                                if text:
                                    detail = '：' + text[:180]
                        if 400 <= status < 500:
                            kind = 'auth' if auth_invalid else ('access' if status == 403 else 'client')
                            return self._outcome(
                                False, f'{fail_msg}：HTTP {status}{detail}（未自动重试）',
                                kind=kind, retryable=status in (408, 429) or (status == 403 and not auth_invalid),
                                auth_invalid=auth_invalid, code=detail_code)
                        if readonly and attempt < self.retries and self._delay(attempt, response, deadline, op):
                            continue
                        if endpoint == 'submitAnswer':
                            return self._outcome(False, '结果待核实：连接中断或超时，服务器可能已提交；请在平台检查。',
                                                 kind='server', retryable=False)
                        return self._outcome(False, network_failure(self.insecure) + detail,
                                             kind='server', retryable=True)
                    result = response.json()
                except requests.exceptions.RequestException:
                    if op != self._op:
                        return cancelled(sent=sent)
                    if readonly and attempt < self.retries and self._delay(attempt, deadline=deadline, op=op):
                        continue
                    if deadline is not None and deadline.expired():
                        return timed_out(sent=sent)
                    if endpoint == 'submitAnswer':
                        return self._outcome(False, '结果待核实：连接中断或超时，服务器可能已提交；请在平台检查。',
                                             kind='network', retryable=False)
                    return self._outcome(False, network_failure(self.insecure), kind='network', retryable=True)
                except ValueError:
                    return self._outcome(
                        False,
                        '结果待核实：服务器返回非 JSON 响应' if endpoint == 'submitAnswer'
                        else fail_msg + '：服务器返回了非 JSON 响应',
                        kind='server', retryable=endpoint != 'submitAnswer')
                finally:
                    if response is not None:
                        response.close()
                if not isinstance(result, dict) or 'code' not in result:
                    return self._outcome(
                        False,
                        '结果待核实：响应缺少必要字段' if endpoint == 'submitAnswer'
                        else fail_msg + '：响应缺少必要字段',
                        kind='server', retryable=endpoint != 'submitAnswer')
                # The public portal normalizes numeric/string response codes.
                # Keep this narrow: JSON false/0.0 and structured codes must not
                # become success through Python's equality/coercion rules.
                code = result['code']
                if type(code) not in (int, str):
                    return self._outcome(
                        False,
                        '结果待核实：响应状态码无效' if endpoint == 'submitAnswer'
                        else fail_msg + '：响应状态码无效',
                        kind='server', retryable=endpoint != 'submitAnswer')
                if code in (0, '0') and 'data' in result:
                    answer = self._outcome(True, result['data'], kind='ok')
                    if readonly and endpoint != 'showQuestions':
                        self._cache[key] = (time.monotonic() + 10, answer)
                    return answer
                auth_invalid = self._proves_auth_invalid(endpoint, code=code)
                return self._outcome(False, platform_message(result, fail_msg, secret),
                                     kind='auth' if auth_invalid else 'client',
                                     retryable=False, auth_invalid=auth_invalid, code=code)

    def login(self, username, password):
        self.logout()
        ok, data = self._post('login', {'loginName': username, 'password': password}, '登录失败', secret=password or '')
        if ok and isinstance(data, str) and data:
            # Token stays on the explicit request headers, not the ambient session,
            # so image downloads cannot inherit it. Cookies from this response stay.
            self.headers['Authorization'] = data
            self.session.headers.pop('Authorization', None)
            return True, '欢迎回来！'
        return False, data if not ok else '登录失败：无效的登录响应'

    def get_user_info(self, deadline=None):
        return self._post('userInfo', fail_msg='获取用户信息失败', deadline=deadline)

    def invalidate_lists(self):
        # An explicit background revalidation must reach the server.
        with self._lock:
            self._cache.clear()

    def get_my_courses(self, deadline=None):
        return self._post('myCourses', fail_msg='获取课程列表失败', deadline=deadline)

    def get_course_works(self, course_id, deadline=None):
        return self._post('myCourseWorks', {'courseId': course_id}, '获取课程作业失败', deadline=deadline)

    def get_questions(self, work_id, deadline=None):
        return self._post('showQuestions', {'workId': work_id}, '获取题目失败', deadline=deadline)

    def submit_answer(self, work_id, grade):
        if not str(grade).isdigit() or not 0 <= int(grade) <= 100:
            return False, '成绩必须是 0–100 的整数'
        with self._lock:
            self._cache.clear()
            ok, data = self._post('submitAnswer', {'grade': grade, 'workId': work_id}, '答案提交失败')
        if ok:
            return True, f'平台已确认提交，成绩：{grade}；未独立核验最终成绩。'
        return False, data

    def _image_url(self, url):
        try:
            parsed, origin = urlsplit(url), urlsplit(self.base_url)
            if (parsed.scheme not in ('http', 'https') or parsed.hostname != origin.hostname
                    or parsed.username or parsed.password or parsed.fragment
                    or (parsed.port is not None and parsed.port not in (80, 443))
                    or (parsed.scheme == 'http' and not self.allow_insecure)):
                raise ValueError()
            default_port = 443 if parsed.scheme == 'https' else 80
            if parsed.port is not None:
                if parsed.port != default_port:
                    raise ValueError()
            addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == 'https' else 80), type=socket.SOCK_STREAM)
            if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
                raise ValueError()
        except (ValueError, OSError):
            raise ValueError('已阻止不受信任的图片地址（仅允许平台同源公共地址）') from None

    def fetch_image(self, url):
        # Four verified images, max 32 MB, shared by simultaneous UI consumers.
        with self._lock:
            cached = self._image_cache.get(url)
            if cached and cached[0] > time.monotonic():
                self._image_cache.move_to_end(url)
                return cached[1]
            raw = self._fetch_image(url)
            self._image_cache[url] = (time.monotonic() + 60, raw)
            self._image_cache.move_to_end(url)
            while len(self._image_cache) > 4:
                self._image_cache.popitem(last=False)
            return raw

    def _fetch_image(self, url):
        self._image_url(url)
        # Isolated session: no Authorization, cookies, netrc or ambient proxy.
        with requests.Session() as images:
            images.trust_env = False
            for attempt in range(self.retries + 1):
                try:
                    with images.get(url, timeout=TIMEOUT, stream=True, allow_redirects=False, verify=True) as response:
                        if response.status_code in TRANSIENT and attempt < self.retries and self._delay(attempt, response):
                            continue
                        if 300 <= response.status_code < 400:
                            raise ValueError('已阻止图片重定向')
                        response.raise_for_status()
                        if response.headers.get('Content-Type', '').split(';')[0].lower() not in ('image/png', 'image/jpeg', 'image/webp'):
                            raise ValueError('响应不是支持的图片')
                        if int(response.headers.get('Content-Length', '0')) > MAX_IMAGE_BYTES:
                            raise ValueError('图片超过 8 MB')
                        data = bytearray()
                        for block in response.iter_content(64 * 1024):
                            data.extend(block)
                            if len(data) > MAX_IMAGE_BYTES:
                                raise ValueError('图片超过 8 MB')
                        if validate_image(data) != response.headers.get('Content-Type', '').split(';')[0].lower():
                            raise ValueError('图片 MIME 与实际内容不一致')
                        return bytes(data)
                except requests.exceptions.RequestException:
                    if attempt == self.retries:
                        raise ValueError('图片下载失败，请检查网络与证书') from None
                    self._delay(attempt)


client = APIClient()
