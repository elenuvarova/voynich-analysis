"""Metadata of the DECODE database of historical ciphers and keys (DECRYPT project, Uppsala; https://de-crypt.org/).
Reads the public, read-only REST API (/decrypt-web/api/list and /api/view; no login), one request per second.
Documents themselves (scans, transcriptions, deciphered texts) need a login and are not fetched.

    python3 -I scripts/fetch_decode_meta.py fetch     # writes data/decode/records_list.jsonl and records_pre1600_decrypted.jsonl (~25 min)
    python3 -I scripts/fetch_decode_meta.py count     # the tables of docs/outsource/decode-scout-report.md
"""
import json
import os
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://de-crypt.org/decrypt-web/api'
LIST = os.path.join(ROOT, 'data/decode/records_list.jsonl')
VIEW = os.path.join(ROOT, 'data/decode/records_pre1600_decrypted.jsonl')
STATUS = {'1': 'расшифрован', '2': 'не расшифрован', '3': 'частично', '4': 'N/A', None: 'не указан'}
DOCS = {'1': 'cleartext', '2': 'cryptanalysis', '3': 'deciphered text', '4': 'key', '5': 'misc',
        '6': 'publication', '7': 'transcription', '8': 'translation', '9': 'cleartext transcription'}


def get(url):
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'research-script'})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception:
            time.sleep(5)
    raise RuntimeError(url)


def year(r):
    m = re.match(r'\s*(\d{3,4})', r.get('c_cates') or '')
    return int(m.group(1)) if m else None


def early_decrypted(R):
    return [r for r in R if r['record_type'] == '1' and r['status'] in ('1', '3') and year(r) and year(r) < 1600]


def fetch():
    os.makedirs(os.path.dirname(LIST), exist_ok=True)
    total = get(f'{API}/list/Records?start=1')['totalRecordCount']
    with open(LIST, 'w') as out:
        for start in range(1, total + 1, 20):
            for r in get(f'{API}/list/Records?start={start}')['records']:
                out.write(json.dumps(r, ensure_ascii=False) + '\n')
            time.sleep(1)
    R = [json.loads(l) for l in open(LIST)]
    with open(VIEW, 'w') as out:
        for r in early_decrypted(R):
            out.write(json.dumps(get(f"{API}/view/Records/{r['id']}")['records'], ensure_ascii=False) + '\n')
            time.sleep(1)


def count():
    R = [json.loads(l) for l in open(LIST)]
    print(f'записей {len(R)}; тип: {dict(Counter(r["record_type"] for r in R))} (1 шифр, 2 ключ, 3 руководство)')
    C = [r for r in R if r['record_type'] == '1']
    tab = defaultdict(Counter)
    for r in C:
        y = year(r)
        tab[(y - 1) // 100 + 1 if y else None][STATUS[r['status']]] += 1
    print('\nшифротексты по векам (по году начала):')
    for c in sorted(tab, key=lambda x: (x is None, x)):
        print(f'  {c or "?"}: {sum(tab[c].values()):5d}  ' + ', '.join(f'{k} {v}' for k, v in tab[c].most_common()))
    V = [json.loads(l) for l in open(VIEW)]
    docs = lambda v: {x.strip() for x in (v.get('document_types') or '').split(',') if x.strip()}
    y15 = lambda v: v.get('start_year') and int(v['start_year']) <= 1500
    print(f'\nрасшифрованные и частично расшифрованные шифротексты до 1600 г.: {len(V)} (из них XV в.: {sum(1 for v in V if y15(v))})')
    for code, name in DOCS.items():
        sel = [v for v in V if code in docs(v)]
        print(f'  прикреплён документ «{name}»: {len(sel)} (XV в.: {sum(1 for v in sel if y15(v))})')
    both = [v for v in V if {'3', '7'} <= docs(v)]
    keyed = [v for v in V if '7' in docs(v) and '4' in docs(v)]
    print(f'  транскрипция и расшифровка: {len(both)} (XV в.: {sum(1 for v in both if y15(v))})')
    print(f'  транскрипция и ключ: {len(keyed)} (XV в.: {sum(1 for v in keyed if y15(v))})')
    print(f"  язык открытого текста у записей с транскрипцией и расшифровкой: {dict(Counter((v.get('plaintext_lang') or '?') for v in both))}")


if __name__ == '__main__':
    {'fetch': fetch, 'count': count}.get(sys.argv[1] if len(sys.argv) > 1 else '', lambda: print(__doc__))()
