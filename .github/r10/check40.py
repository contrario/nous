import collections, hashlib, json, sys
from pathlib import Path
import xml.etree.ElementTree as ET

def outcomes(path):
    rows={}
    for t in ET.parse(path).iter('testcase'):
        key=t.get('classname'),t.get('name')
        if key in rows:
            raise ValueError(key)
        rows[key]=next((v for v in ['failure','error','skipped'] if t.find(v) is not None),'passed')
    return rows

def digest(keys):
    return hashlib.sha256(json.dumps(sorted(keys),ensure_ascii=True).encode()).hexdigest()

if __name__=='__main__':
    root=Path(__file__).parent
    rows=outcomes(sys.argv[1])
    ids=(root/'cases.txt').read_text().splitlines()
    names={f"{m.replace('.', '/')}.py::{t}":v for (m,t),v in rows.items()}
    new=set(map(tuple,json.loads((root/'added40.json').read_text())))
    listener={k for k in rows if k[0].startswith('tests.listener_delivery.')}
    totals=collections.Counter(rows.values())
    result=dict(total=len(rows),outcomes=totals,required=sum(names.get(i)=='passed' for i in ids),
                added=sum(rows.get(k)=='passed' for k in new),listeners=sum(rows[k]=='passed' for k in listener),
                original_ids=digest(rows.keys()-new),skipped_ids=digest(k for k in rows if rows[k]=='skipped'))
    ok=(len(new)==12 and len(ids)==len(set(ids))==17 and result['required']==17 and result['added']==12
        and len(listener)==result['listeners']==91 and totals=={'passed':5913,'skipped':13}
        and result['original_ids']=='bc88a8b262a93dcbfd95c3733c8d0b79b8383a7193568f796a625e3b41655397' and result['skipped_ids']=='6946092f9356a08a5ce1ad2bdecc7e7d5489e17570edad11c2c47f6cc8b08f24')
    print(json.dumps(dict(result,accepted=ok),sort_keys=True))
    sys.exit(0 if ok else 1)
