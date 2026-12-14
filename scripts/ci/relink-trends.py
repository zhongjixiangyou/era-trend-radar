#!/usr/bin/env python3
"""按当前规则重算 content/events/*.json 的 trendLinks（默认 dry-run，不写盘）。

用途：2026-12-14 修掉「关键词小写子串匹配」的 bug 后（AI 命中 jail/Ukrainian、EV 命中 every/event、
war 命中 warning/award），存量事件里留着一大批假关联。本脚本按修好后的规则重算，
只改 trendLinks 一个字段，不动判断、评分、路径、状态。

用法：
  python3 scripts/ci/relink-trends.py            # 只看会改多少
  python3 scripts/ci/relink-trends.py --write    # 真写（会打印 --json 摘要）
  python3 scripts/ci/relink-trends.py --write --json
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("pc", ROOT / "scripts" / "promote_candidates.py")
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="真写盘（默认只统计）")
    ap.add_argument("--json", action="store_true", help="输出 JSON 摘要")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个文件（调试用）")
    args = ap.parse_args()

    files = sorted((ROOT / "content" / "events").glob("*.json"))
    if args.limit:
        files = files[: args.limit]

    before, after = collections.Counter(), collections.Counter()
    changed = 0
    changed_files: list[str] = []
    for f in files:
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        old = d.get("trendLinks") or []
        for l in old:
            before[l.get("trendId")] += 1
        new = pc.trend_links(d)
        for l in new:
            after[l["trendId"]] += 1
        if [l.get("trendId") for l in old] != [l["trendId"] for l in new]:
            changed += 1
            changed_files.append(f.name)
            if args.write:
                if new:
                    d["trendLinks"] = new
                else:
                    d.pop("trendLinks", None)
                f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")

    summary = {
        "files": len(files),
        "changed": changed,
        "written": args.write,
        "before": dict(sorted(before.items())),
        "after": dict(sorted(after.items())),
        "sampleChanged": changed_files[:10],
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    else:
        print(f"文件 {len(files)}，会变 {changed}（{'已写盘' if args.write else 'dry-run 未写'}）")
        for tid in sorted(set(before) | set(after)):
            b, a = before[tid], after[tid]
            if b != a:
                print(f"  {tid:38s} {b:5d} → {a:5d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
