"""Fetch the latest ISRAMAR buoy readings and keep a rolling history in web/buoy.json."""
import json, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

SRC = {
    'hadera': 'https://isramar.ocean.org.il/isramar2009/station/data/Hadera_Hs_Per.json',
    'shikmona': 'https://isramar.ocean.org.il/isramar2009/station/data/ShikBuoy_HS_Per.json',
}
OUT = 'web/buoy.json'
KEEP_H = 96

def parse_time(s):
    s = re.sub(r'\s*(UTC|GMT|Z)\s*$', '', str(s).strip()).replace('T', ' ')
    for f in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M', '%d/%m/%Y %H:%M:%S', '%Y/%m/%d %H:%M'):
        try:
            return datetime.strptime(s, f).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    raise ValueError('unknown time format: %r' % s)

def last(v):
    if isinstance(v, list):
        v = [x for x in v if x is not None]
        return v[-1] if v else None
    return v

def num(v):
    try:
        x = float(last(v))
        return None if x != x or x < 0 or x > 20 else round(x, 3)
    except (TypeError, ValueError):
        return None

def read(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'matzav-hayam/1.0 (dive sea-state app)'})
    raw = urllib.request.urlopen(req, timeout=30).read().decode('utf-8-sig')
    print(url, '->', raw[:400])
    j = json.loads(raw)
    if isinstance(j, list):
        j = j[-1]
    t = parse_time(last(j.get('datetime') or j.get('DateTime') or j.get('time')))
    hs = hmax = tp = None
    for p in j.get('parameters', []):
        n = str(p.get('name', '')).lower()
        v = num(p.get('values', p.get('value')))
        if 'signif' in n: hs = v
        elif 'max' in n: hmax = v
        elif 'period' in n: tp = v
    return t, hs, hmax, tp

try:
    data = json.load(open(OUT))
except Exception:
    data = {'stations': {}}
now = datetime.now(timezone.utc)
for sid, url in SRC.items():
    st = data['stations'].setdefault(sid, {'obs': []})
    try:
        t, hs, hmax, tp = read(url)
    except Exception as e:
        print('WARN', sid, e, file=sys.stderr)
        continue
    if hs is None:
        continue
    key = t.strftime('%Y-%m-%dT%H:%M:00Z')
    obs = {o[0]: o for o in st['obs']}
    obs[key] = [key, hs, hmax, tp]
    st['obs'] = sorted(obs.values())
    # keep the last KEEP_H hours relative to the newest reading (a stuck buoy keeps its last day)
    newest = parse_time(st['obs'][-1][0])
    st['obs'] = [o for o in st['obs'] if parse_time(o[0]) >= newest - timedelta(hours=KEEP_H)]
data['updated'] = now.strftime('%Y-%m-%dT%H:%M:%SZ')
data['source'] = 'ISRAMAR – Israel Oceanographic and Limnological Research'
json.dump(data, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print('stations:', {k: len(v['obs']) for k, v in data['stations'].items()})
