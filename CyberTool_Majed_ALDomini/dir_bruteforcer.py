#!/usr/bin/env python3
import argparse
import concurrent.futures
import os
import time
from datetime import datetime
from urllib.parse import urljoin, urlparse
import requests

class DirectoryBruteforcer:
    def __init__(self, target, wordlist_path, threads=20, timeout=6,
                 delay=0.0, extensions=None, follow_redirects=False,
                 status_allow=None, status_deny=None, proxy=None,
                 output_path='found.txt', user_agent=None):
        self.target = self._normalize_target(target)
        self.wordlist_path = wordlist_path
        self.threads = max(1, int(threads))
        self.timeout = float(timeout)
        self.delay = float(delay)
        self.extensions = extensions or []
        self.follow_redirects = follow_redirects
        self.status_allow = set(int(s) for s in status_allow) if status_allow else None
        self.status_deny = set(int(s) for s in status_deny) if status_deny else None
        self.proxy = {"http": proxy, "https": proxy} if proxy else None
        self.output_path = output_path
        self.user_agent = user_agent or f"DirBrute/1.0"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self.found = []

    def _normalize_target(self, t: str) -> str:
        if not t.startswith(("http://", "https://")):
            t = "http://" + t
        parsed = urlparse(t)
        base = f"{parsed.scheme}://{parsed.netloc}"
        if parsed.path and parsed.path != '/':
            base = base.rstrip('/') + parsed.path
            if not base.endswith('/'):
                base += '/'
        else:
            base += '/'
        return base

    def _build_paths(self, word: str):
        paths = [word]
        for ext in self.extensions:
            if not word.endswith(ext):
                paths.append(word + ext)
        return paths

    def _check_path(self, path: str):
        url = urljoin(self.target, path)
        try:
            resp = self.session.get(url, timeout=self.timeout,
                                    allow_redirects=self.follow_redirects,
                                    proxies=self.proxy)
        except requests.RequestException:
            return None
        return (url, resp.status_code, len(resp.content))

    def run(self):
        if not os.path.isfile(self.wordlist_path):
            raise FileNotFoundError(f"Wordlist not found: {self.wordlist_path}")

        with open(self.wordlist_path, 'r', encoding='utf-8', errors='ignore') as f:
            words = [w.strip() for w in f if w.strip() and not w.strip().startswith('#')]

        to_test = []
        for w in words:
            for p in self._build_paths(w):
                to_test.append(p.lstrip('/'))

        start = datetime.utcnow()
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.threads) as ex:
            futures = {ex.submit(self._check_path, p): p for p in to_test}
            for fut in concurrent.futures.as_completed(futures):
                res = fut.result()
                if res:
                    url, code, size = res
                    allowed = True
                    if self.status_allow and code not in self.status_allow:
                        allowed = False
                    if self.status_deny and code in self.status_deny:
                        allowed = False
                    if allowed and code >= 200 and code < 400:
                        entry = {'url': url, 'status': code, 'size': size}
                        self.found.append(entry)
                if self.delay:
                    time.sleep(self.delay)

        duration = (datetime.utcnow() - start).total_seconds()
        self._save_results()
        return {'found': self.found, 'duration': duration}

    def _save_results(self):
        try:
            with open(self.output_path, 'w', encoding='utf-8') as out:
                for item in self.found:
                    out.write(f"{item['status']} {item['url']} {item['size']}\n")
        except Exception:
            pass

def parse_args():
    p = argparse.ArgumentParser(description='Directory brute-forcer')
    p.add_argument('-u', '--url', required=True, help='Target base URL')
    p.add_argument('-w', '--wordlist', required=True, help='Path to wordlist file')
    p.add_argument('-t', '--threads', type=int, default=20)
    p.add_argument('--timeout', type=float, default=6.0)
    p.add_argument('--delay', type=float, default=0.0, help='Delay between requests')
    p.add_argument('-e', '--ext', help='Comma-separated extensions, e.g. .php,.html')
    p.add_argument('--follow', action='store_true', help='Follow redirects')
    p.add_argument('--allow', help='Comma-separated status codes to allow, e.g. 200,302')
    p.add_argument('--deny', help='Comma-separated status codes to deny, e.g. 404')
    p.add_argument('--proxy', help='Proxy URL, e.g. http://127.0.0.1:8080')
    p.add_argument('-o', '--output', default='found.txt')
    p.add_argument('--user-agent', help='Custom User-Agent string')
    return p.parse_args()

def main():
    args = parse_args()
    exts = args.ext.split(',') if args.ext else []
    allow = args.allow.split(',') if args.allow else None
    deny = args.deny.split(',') if args.deny else None

    try:
        brute = DirectoryBruteforcer(target=args.url,
                                     wordlist_path=args.wordlist,
                                     threads=args.threads,
                                     timeout=args.timeout,
                                     delay=args.delay,
                                     extensions=exts,
                                     follow_redirects=args.follow,
                                     status_allow=allow,
                                     status_deny=deny,
                                     proxy=args.proxy,
                                     output_path=args.output,
                                     user_agent=args.user_agent)
        result = brute.run()
        print(f"Scan completed in {result['duration']:.2f}s. Found: {len(result['found'])} entries.")
        for it in result['found']:
            print(f"{it['status']} {it['url']} ({it['size']} bytes)")
    except KeyboardInterrupt:
        print('\nInterrupted by user')
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    main()
