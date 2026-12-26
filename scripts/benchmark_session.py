"""Time a synthetic Flet control tree, never accessing a platform."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time

import requests


def measure():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path('.'))
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path[:0] = [str(root), str(root/'tests')]
    from mobile.src.main import main
    from mobile.src.session_state import encode_session
    from mobile.src.local_store import LocalStore
    from test_android_network import page_texts
    from test_android_session import authenticated, AsyncPage, SecureStore
    from test_mobile import FixtureClient, wait_for

    class Client(FixtureClient):
        base_url = 'https://platform.example/api'

        def __init__(self):
            super().__init__()
            self.session = requests.Session()

        def get_user_info(self):
            time.sleep(.25)
            return True, {}

        def get_my_courses(self):
            time.sleep(.25)
            return super().get_my_courses()

    class TimedPage(AsyncPage):
        def __init__(self):
            super().__init__()
            self.events = {}

        def update(self, *args):
            if self.views and self.views[-1].route == '/dashboard':
                visible = page_texts(self)
                stamp = round(1000 * (time.perf_counter() - self.start), 2)
                if 'Synthetic assignment' in visible:
                    self.events.setdefault('firstAssignmentMs', stamp)
                    if '历史缓存' in visible:
                        self.events.setdefault('cacheMs', stamp)
                    if '刷新作业状态' in visible:
                        self.events.setdefault('validatedHomeMs', stamp)


    with tempfile.TemporaryDirectory() as location:
        runs = []
        secure = SecureStore(encode_session(authenticated(), 'synthetic'))
        for _ in range(6):
            page = TimedPage()
            page.start = time.perf_counter()
            main(page, Client, LocalStore(location), secure)
            wait_for(lambda: 'validatedHomeMs' in page.events)
            runs.append(page.events)
        rows = runs[1:]
        print(json.dumps({'initial':runs[0], 'restarts':rows,
                          'medians':{k:statistics.median(r[k] for r in rows) for k in rows[0]}}, indent=2))


if __name__ == "__main__":
    measure()
