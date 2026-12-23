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
    new=set(map(tuple,json.loads((root/'added48.json').read_text())))
    listener={k for k in rows if k[0].startswith('tests.listener_delivery.')}
    totals=collections.Counter(rows.values())
    result=dict(total=len(rows),outcomes=totals,required=sum(names.get(i)=='passed' for i in ids),
                added=sum(rows.get(k)=='passed' for k in new),listeners=sum(rows[k]=='passed' for k in listener),
                original_ids=digest(rows.keys()-new),skipped_ids=digest(k for k in rows if rows[k]=='skipped'))
    ok=(len(new)==61 and len(ids)==len(set(ids))==17 and result['required']==17 and result['added']==61
        and len(listener)==result['listeners']==91 and totals=={'passed':5974,'skipped':13}
        and result['original_ids']=='996dce8153165031477275dedd1fa752925a0b0aff519042f3c3c65798da718b' and result['skipped_ids']=='6946092f9356a08a5ce1ad2bdecc7e7d5489e17570edad11c2c47f6cc8b08f24')
    print(json.dumps(dict(result,accepted=ok),sort_keys=True))
    sys.exit(0 if ok else 1)
