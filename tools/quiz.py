#!/usr/bin/env python3
"""终端题库跑分器。

用法：
    python3 tools/quiz.py 1.1            全部题目
    python3 tools/quiz.py 1.1 --retest   只跑题库里 retest 列出的那几道

题型：
    choice  多选，选项在运行时打散（正确答案位置固定写死在题库里的是「原始序号」）
    set     集合/区间，按题库给的 accept 列表逐个比对（容忍 ∞、∪、全角括号）
    expr    表达式，用 sympy 判数学等价（不判字面相同）
    self    显示参考答案，自己判（只在 sympy 判不了时用）

跑完写入 tools/runs/<节号>-<时间>.json —— 那是证据，不要删。
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK_DIR = ROOT / "tools" / "bank"
RUNS_DIR = ROOT / "tools" / "runs"


# ---------- 题库 ----------

def load_bank(section: str) -> dict:
    path = BANK_DIR / f"{section}.toml"
    if not path.exists():
        sys.exit(f"找不到题库：{path.relative_to(ROOT)}")
    import tomllib

    with path.open("rb") as f:
        return tomllib.load(f)


# ---------- 判分 ----------

def norm_set(s: str) -> str:
    """把集合/区间的各种写法归一化，只做形状层面的容忍。"""
    s = s.strip().lower()
    s = s.replace("∞", "inf").replace("ℝ", "r").replace("∪", "u")
    s = s.replace("（", "(").replace("）", ")").replace("【", "[").replace("】", "]")
    s = s.replace("，", ",").replace("、", ",").replace("；", ",").replace(";", ",")
    s = s.replace("不等于", "!=").replace("≠", "!=").replace("<>", "!=")
    s = s.replace("的", "").replace(" ", "")
    return s


SUPERSCRIPTS = {"⁰": "**0", "¹": "**1", "²": "**2", "³": "**3", "⁴": "**4"}


def norm_expr(s: str) -> str:
    """把人在终端里爱打的写法翻译成 sympy 语法。"""
    s = s.strip().rstrip("。")
    for sup, rep in SUPERSCRIPTS.items():
        s = s.replace(sup, rep)
    s = s.replace("×", "*").replace("·", "*")
    s = s.replace("−", "-").replace("—", "-").replace("–", "-")
    s = s.replace("（", "(").replace("）", ")")
    s = s.replace("==", "=")
    s = s.replace("^", "**")  # 人写 x^2，Python 里 ^ 是异或
    return s.replace(" ", "")


def _parse(s: str):
    """解析。允许 `2x`、`sin x`、`2(x+1)` 这种省略乘号的写法。"""
    from sympy.parsing.sympy_parser import (
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )

    return parse_expr(
        s, transformations=standard_transformations + (implicit_multiplication_application,)
    )


def expr_equal(given: str, ref: str) -> bool:
    """判数学等价，不判字面。接受三种写法：
    - 单个表达式：`4`、`sqrt(4)`、`(2x+1)cos(x)`
    - 整条等式：`(-1)²-3*(-1)= 4`（两边各自求值后比）
    - `x=...` 形式的解（同上）
    """
    from sympy import simplify

    given = norm_expr(given)

    if "=" in given:
        lhs, rhs = given.split("=", 1)
        # `y=...` / `x=...` 这种「左边只是个变量」的写法：直接拿右边当答案
        if re.fullmatch(r"[A-Za-z]", lhs):
            given = rhs
        else:
            try:
                return simplify(_parse(lhs) - _parse(rhs)) == 0
            except Exception:
                return False

    try:
        u = _parse(given)
        r = _parse(norm_expr(ref))
    except Exception:
        return False
    try:
        if simplify(u - r) == 0:
            return True
    except Exception:
        pass
    try:
        return bool(u.equals(r))
    except Exception:
        return False


def grade(q: dict, given: str, correct_letter: str | None) -> bool:
    kind = q["type"]
    if kind == "choice":
        return given.strip().upper() == correct_letter
    if kind == "set":
        return norm_set(given) in {norm_set(a) for a in q["accept"]}
    if kind == "expr":
        if expr_equal(given, str(q["answer"])):
            return True
        # 有些题允许等价写法（比如交点既可以让填坐标、也可以让填点）
        return any(norm_set(given) == norm_set(a) for a in q.get("accept", []))
    if kind == "self":
        return given.strip().lower() in {"y", "yes", "是", "对", "1"}
    raise SystemExit(f"未知题型：{kind}")


# ---------- 渲染 ----------

LETTERS = "ABCDEF"


def render_choice(q: dict) -> tuple[list[tuple[str, str]], str]:
    """返回 (显示用的选项列表, 正确项字母)。打散顺序按题号固定，可复现。"""
    opts = list(q["options"])
    order = list(range(len(opts)))
    random.Random(q["id"]).shuffle(order)
    shown = [(LETTERS[i], opts[idx]) for i, idx in enumerate(order)]
    correct_letter = LETTERS[order.index(int(q["answer"]))]
    return shown, correct_letter


def expected_text(q: dict, correct_letter: str | None) -> str:
    kind = q["type"]
    if kind == "choice":
        return f"{correct_letter}. {q['options'][int(q['answer'])]}"
    if kind == "set":
        return q["accept"][0]
    return str(q["answer"])


# ---------- 主流程 ----------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("section", help="题库节号，如 1.1")
    ap.add_argument("--retest", action="store_true", help="只跑 retest 列出的题")
    ap.add_argument("--only", help="只跑指定题号，逗号分隔，如 1.3-7,1.3-8")
    ap.add_argument("--no-save", action="store_true", help="不写 tools/runs/，试跑用")
    args = ap.parse_args()

    bank = load_bank(args.section)
    questions = bank["q"]
    if args.retest:
        wanted = set(bank.get("retest", []))
        questions = [q for q in questions if q["id"] in wanted]
        if not questions:
            sys.exit("这个题库没有配置 retest。")
    elif args.only:
        wanted = {s.strip() for s in args.only.split(",") if s.strip()}
        questions = [q for q in questions if q["id"] in wanted]
        missing = wanted - {q["id"] for q in questions}
        if missing:
            sys.exit(f"题库里没有这些题号：{', '.join(sorted(missing))}")

    limit = bank.get("limit_minutes")

    print()
    print(f"{bank['section']}  {bank['title']}")
    print(f"{len(questions)} 题" + (f" · 限时 {limit} 分钟" if limit else "") + " · 全部答完才给答案")
    print("（空行 = 跳过，计为错）")
    print("─" * 46)

    started = datetime.now()
    t0 = time.monotonic()
    items = []

    for i, q in enumerate(questions, 1):
        q_start = time.monotonic()
        print(f"\n[{i}/{len(questions)}] {q['prompt']}")

        correct_letter = None
        if q["type"] == "choice":
            shown, correct_letter = render_choice(q)
            for letter, text in shown:
                print(f"    {letter}. {text}")
            hint = "输入字母"
        elif q["type"] == "set":
            hint = "输入集合或区间，如 R\\{2}、[-3,inf)"
        elif q["type"] == "expr":
            hint = "输入表达式"
        else:
            hint = "输入 y / n"
        print(f"    （{hint}）")

        try:
            given = input("> ").strip()
        except EOFError:
            print("\n已中断，成绩未写入。")
            return

        reason = ""
        if q["type"] == "choice":
            print("    一句话理由（只记录，不判分）")
            try:
                reason = input("  理由> ").strip()
            except EOFError:
                reason = ""

        items.append(
            {
                "id": q["id"],
                "type": q["type"],
                "prompt": q["prompt"],
                "given": given,
                "reason": reason,
                "expected": expected_text(q, correct_letter),
                "correct": grade(q, given, correct_letter),
                "elapsed_sec": round(time.monotonic() - q_start, 1),
                "origin": q.get("origin", ""),
                "why": q.get("why", ""),
            }
        )

    duration = round(time.monotonic() - t0, 1)
    correct_count = sum(1 for it in items if it["correct"])

    print("\n" + "─" * 46)
    for it in items:
        mark = "✓" if it["correct"] else "✗"
        print(f"{mark} [{it['id']}] 你答：{it['given'] or '（空）'}")
        if not it["correct"]:
            print(f"     正确：{it['expected']}")
            if it["why"]:
                print(f"     为什么：{it['why']}")
            if it["origin"]:
                print(f"     出处：{it['origin']}")

    print("─" * 46)
    print(f"{len(items)} 题 · 正确 {correct_count} · 用时 {int(duration // 60)}:{int(duration % 60):02d}")
    if limit and duration > limit * 60:
        print(f"⚠ 超过限时 {limit} 分钟")
    if correct_count < len(items):
        print("注意：错题三天后要重做（python3 tools/quiz.py "
              f"{bank['section']} --retest）")

    if args.no_save:
        print("\n（--no-save：未写入 tools/runs/）")
        return

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = started.strftime("%Y%m%d-%H%M%S")
    out = RUNS_DIR / f"{bank['section']}-{stamp}.json"
    payload = {
        "section": bank["section"],
        "title": bank["title"],
        "retest": args.retest,
        "only": args.only,
        "started_at": started.isoformat(timespec="seconds"),
        "duration_sec": duration,
        "total": len(items),
        "correct": correct_count,
        "items": items,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n已写入 {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
