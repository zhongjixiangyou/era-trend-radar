import json, subprocess, sys, os

def stage(n, path):
    r = subprocess.run(['git','show',f':{n}:{path}'], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None

def key(txt):
    try:
        d = json.loads(txt)
    except Exception:
        return None
    return (d.get('collectedAt') or '', len(d.get('sources') or []), len(txt))

files = subprocess.run(['git','diff','--name-only','--diff-filter=U'], capture_output=True, text=True).stdout.split()
json_files = [f for f in files if f.startswith('content/events/') and f.endswith('.json')]
other = [f for f in files if f not in json_files]
picked = {'ours':0,'theirs':0,'noparse':[]}

for f in json_files:
    a, b = stage(2, f), stage(3, f)
    ka, kb = (key(a) if a else None), (key(b) if b else None)
    if ka and kb:
        chosen, side = (a,'ours') if ka >= kb else (b,'theirs')
    elif ka:
        chosen, side = a, 'ours'
    elif kb:
        chosen, side = b, 'theirs'
    else:
        picked['noparse'].append(f); continue
    open(f,'w').write(chosen)
    subprocess.run(['git','add',f], check=True)
    picked[side]+=1

print(json.dumps({'jsonResolved':len(json_files)-len(picked['noparse']),'picked':picked,'nonJsonConflicts':other[:20],'nonJsonCount':len(other)}, ensure_ascii=False, indent=1))
