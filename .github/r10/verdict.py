import collections
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def outcomes(path):
    rows={}
    for c in ET.parse(path).iter("testcase"):
        k=(c.get("classname"),c.get("name"))
        if k in rows:
            raise ValueError(k)
        rows[k]=next((tag for tag in ("failure","error","skipped") if c.find(tag) is not None),"passed")
    return rows


def evaluate(path,version):
    ids=Path(__file__).with_name("cases.txt").read_text().splitlines()
    if len(set(ids))!=17 or len(ids)!=17:
        raise ValueError("Expected 17 unique case IDs")
    rows=outcomes(path)
    names={f"{m.replace('.', '/')}.py::{t}":v for (m,t),v in rows.items()}
    focused={name:names.get(name,"absent") for name in ids}
    if version not in ("base","candidate"):
        raise ValueError(version)
    expected={tuple(k) for k in json.loads(Path(__file__).with_name("listeners.json").read_text())}
    if len(expected)!=71:
        raise ValueError("Expected 71 listener test IDs")
    actual={k for k in rows if k[0].startswith("tests.listener_delivery.")}
    target=expected if version=="candidate" else set()
    listener_ok=actual==target and all(rows[k]=="passed" for k in actual)
    totals=collections.Counter(rows.values())
    original=collections.Counter(v for k,v in rows.items() if k not in actual)
    result=dict(total=len(rows),outcomes=totals,required=collections.Counter(focused.values()),
                floor=5725,missing_to_floor=max(0,5725-original["passed"]),
                listener_count=len(actual),listener_ok=listener_ok,original=original)
    result["pass"]=listener_ok and sum(original.values())==5739 and original["passed"]>=5725 and not totals["failure"] and not totals["error"] and all(v=="passed" for v in focused.values())
    return result


if __name__=="__main__":
    result=evaluate(sys.argv[1],sys.argv[2])
    print(json.dumps(result,indent=2))
    sys.exit(0 if result["pass"] else 1)
