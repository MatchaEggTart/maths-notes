#!/usr/bin/env python3
"""列出「到期该重做」的题。用法：python3 tools/due.py [--days 3]

判定规则很简单：某道题距**上次作答**已经 >= N 天，就算到期。
一旦重做，tools/runs/ 里会多一条记录，它就自动不再到期了。
"""

import json
import sys
import tomllib
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK_DIR = ROOT / "tools" / "bank"
RUNS_DIR = ROOT / "tools" / "runs"


def main() -> int:
    argv = sys.argv[1:]
    days = 3.0
    if "--days" in argv:
        days = float(argv[argv.index("--days") + 1])

    now = datetime.now()
    last: dict[tuple[str, str], tuple[datetime, bool]] = {}

    for path in sorted(RUNS_DIR.glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        section = rec["section"]
        ts = datetime.fromisoformat(rec["started_at"])
        for item in rec["items"]:
            key = (section, item["id"])
            if key not in last or ts > last[key][0]:
                last[key] = (ts, item["correct"])

    due = []
    for path in sorted(BANK_DIR.glob("*.toml")):
        bank = tomllib.loads(path.read_text(encoding="utf-8"))
        section = bank["section"]
        for qid in bank.get("retest", []):
            key = (section, qid)
            if key not in last:
                continue
            ts, ok = last[key]
            age = (now - ts).total_seconds() / 86400
            if age >= days:
                due.append((section, qid, age, ok))

    if not due:
        total = len(list(RUNS_DIR.glob("*.json")))
        print(f"没有到期的重做题（判定：距上次作答 >= {days:g} 天；已读 {total} 份成绩）")
        return 0

    print(f"到期重做（距上次作答 >= {days:g} 天）：")
    for section, qid, age, ok in due:
        print(f"  {qid:8} 上次 {age:4.1f} 天前   {'当时对' if ok else '当时错'}")

    print()
    for section in sorted({s for s, _, _, _ in due}):
        ids = ",".join(q for s, q, _, _ in due if s == section)
        print(f"  python3 tools/quiz.py {section} --only {ids}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
