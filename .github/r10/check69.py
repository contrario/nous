import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

base = Path(__file__).resolve().parent
result = {}
for group, filename, count in (("uds", "cases.txt", 17), ("rsync", "rsync.txt", 5)):
    expected = (base / filename).read_text().splitlines()
    report = ET.parse(Path(sys.argv[1]) / (group + ".xml"))
    actual = [t.attrib["classname"].replace(".", "/") + ".py::" + t.attrib["name"]
              for t in report.iter("testcase")]
    if len(set(expected)) != count or len(expected) != count or sorted(actual) != sorted(expected):
        raise SystemExit(f"{group} identity mismatch")
    if any(report.find(".//" + tag) is not None for tag in ("error", "failure", "skipped")):
        raise SystemExit(f"{group} contains unsuccessful cases")
    result[group] = actual
    print(f"{group}: {count}/{count} passed")
(Path(sys.argv[1]) / "verified.json").write_text(json.dumps(result, indent=2))
