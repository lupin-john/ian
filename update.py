#!/usr/bin/env python3
"""새 소식을 data.json 에 넣고 한 번에 올리는 도구.
  python3 update.py status            지금 들어 있는 제목만 짧게 보기
  echo '{"weverse":[...]}' | python3 update.py apply    새 것만 넣기, 지난 것 지우기, 확인 시각 바꾸기, 올리기
  (시험) echo '{}' | python3 update.py apply --dry
"""
import datetime as D, json, re, subprocess, sys
from pathlib import Path
F = Path(__file__).with_name('data.json')
MAX = {'weverse': 3, 'tmi': 15, 'said': 6, 'ianVideos': 3, 'tickets': 20, 'events': 20}
NEED = {'weverse': ('date', 'title', 'url'), 'tmi': ('text', 'source', 'url'), 'said': ('text', 'source', 'url'),
        'ianVideos': ('id', 'title'), 'tickets': ('kind', 'title', 'date'), 'events': ('date', 'title')}
KST = D.timezone(D.timedelta(hours=9))
def key(k, x):
    if k == 'ianVideos': return x['id']
    if k in ('tmi', 'said'): return x['text']
    if k == 'weverse':
        m = re.search(r'/(\d-\d+)', x['url']); return m[1] if m else x['date'] + x['title']
    return x['date'] + x['title']
def git(*a): return subprocess.run(('git', '-C', str(F.parent), *a), capture_output=True, text=True, check=True).stdout.strip()
def main():
    dry = '--dry' in sys.argv
    if not dry: git('pull', '-q', '--rebase')
    d = json.loads(F.read_text()); now = D.datetime.now(KST); today = now.strftime('%Y-%m-%d')
    if 'status' in sys.argv:
        print('마지막 확인', d['checkedAt'])
        for k in ('tickets', 'events', 'weverse', 'ianVideos'): print(k, '|', ' / '.join(f"{x.get('date','')} {x['title']}".strip() for x in d[k]) or '없음')
        print('tmi+said |', ' / '.join(x['text'][:16] for x in d['tmi'] + d['said'])); return
    new = json.loads(sys.stdin.read() or '{}'); added = []
    for k, xs in new.items():
        if k not in MAX: raise SystemExit(f'모르는 칸: {k}')
        for x in reversed(xs):
            miss = [n for n in NEED[k] if not x.get(n)]
            if miss: raise SystemExit(f'{k}: {miss} 가 비었음')
            if x.get('date') and not re.fullmatch(r'\d{4}-\d\d-\d\d', x['date']): raise SystemExit(f"{k}: 날짜 모양이 틀림 {x['date']}")
            if x.get('url') and not x['url'].startswith('https://'): raise SystemExit(f"{k}: 주소가 https 가 아님")
            if x.get('deadline') and not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d', x['deadline']): raise SystemExit(f"{k}: 마감 모양이 틀림")
            old = [y for y in d[k] if key(k, y) == key(k, x)]
            if not old: added.append(f"{k}: {x.get('title') or x['text']}")
            d[k] = [x] + [y for y in d[k] if y not in old]
    for k in ('events', 'tickets'): d[k] = sorted((x for x in d[k] if x['date'] >= today), key=lambda x: x['date'])
    d['weverse'].sort(key=lambda x: x['date'], reverse=True)
    for k, n in MAX.items(): d[k] = d[k][:n]
    d['checkedAt'] = now.astimezone(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    soon = [f"{x['title']} {x['deadline']}" for x in d['tickets'] if x.get('deadline') and 0 <= (D.datetime.fromisoformat(x['deadline']).replace(tzinfo=KST) - now).total_seconds() <= 86400]
    if not dry:
        F.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
        git('add', 'data.json'); git('commit', '-qm', f"{now.month}월 {now.day}일 {now:%H:%M} 확인"); git('push', '-q')
        ok = git('ls-remote', 'origin', 'main').split()[0] == git('rev-parse', 'HEAD'); print('올림' if ok else '올리기 실패')
    print('새로 넣음:', ' / '.join(added) or '없음'); print('24시간 안 마감:', ' / '.join(soon) or '없음')
if __name__ == '__main__': main()
