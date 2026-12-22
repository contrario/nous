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


def evaluate(path):
    ids=Path(__file__).with_name("cases.txt").read_text().splitlines()
    if len(set(ids))!=17 or len(ids)!=17:
        raise ValueError("Expected 17 unique case IDs")
    rows=outcomes(path)
    names={f"{m.replace('.', '/')}.py::{t}":v for (m,t),v in rows.items()}
    focused={name:names.get(name,"absent") for name in ids}
    totals=collections.Counter(rows.values())
    result=dict(total=len(rows),outcomes=totals,required=collections.Counter(focused.values()),
                floor=5725,missing_to_floor=max(0,5725-totals["passed"]))
    result["pass"]=totals["passed"]>=5725 and not totals["failure"] and not totals["error"] and all(v=="passed" for v in focused.values())
    return result


if __name__=="__main__":
    result=evaluate(sys.argv[1])
    print(json.dumps(result,indent=2))
    sys.exit(0 if result["pass"] else 1)
