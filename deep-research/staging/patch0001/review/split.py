import sys, re, os, hashlib
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
data = open(src, 'rb').read()
lines = data.split(b'\n')
secs = []; cur = None
for i, l in enumerate(lines):
    if l.startswith(b'--- ') and i + 1 < len(lines) and lines[i+1].startswith(b'+++ '):
        cur = [l]; secs.append(cur)
    elif cur is not None:
        cur.append(l)
    else:
        print("PRELUDE:", l)
for n, s in enumerate(secs):
    name = s[1].split(b'/')[-1].decode()
    body = b'\n'.join(s)
    open(f"{out}/{n:02d}-{name}", 'wb').write(body)
    print(n, name, len(s), hashlib.sha256(body).hexdigest()[:12], s[0].decode(), '|', s[1].decode())
print("ends with newline:", data.endswith(b'\n'), "CR count:", data.count(b'\r'), "nonewline markers:", data.count(b'\\ No newline'))
