#!/usr/bin/env python3
"""判分器的回归测试。用法：python3 tools/test_quiz.py

每加一个新题型或修一次判分 bug，就往这里加一条用例。
曾经判错过的真实输入必须留在用例表里，不许删。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quiz import BANK_DIR, expr_equal, grade, load_bank, render_choice  # noqa: E402

# (你的输入, 标准答案, 应该判成什么)
EXPR_CASES = [
    ("4", "4", True),
    ("sqrt(4)", "2", True),
    ("(-1)²-3*(-1)= 4", "4", True),  # 2026-11-27 真实输入，曾被误判为错
    ("(-1)²-3*(-1)= 5", "4", False),
    ("(-1)**2-3*(-1)", "4", True),
    ("2x+1", "2*x+1", True),
    ("(2x+1)cos(x)", "cos(x)*(2*x+1)", True),
    ("x²", "x**2", True),
    ("1/2", "0.5", True),
    ("2", "sqrt(4)", True),
    ("x^2", "x**2", True),
    ("3x^2+1", "3*x^2+1", True),
    ("(x+1)^2", "x^2+2x+1", True),
    ("y=(x-3)/2", "(x-3)/2", True),  # 「左边只是个变量」的写法
    ("x=5", "5", True),
    ("", "4", False),
    ("abc", "4", False),
]

SET_CASES = [
    # (你的输入, 题库里的 accept 列表, 应该判成什么)
    ("R\\{2}", ["R\\{2}", "(-inf,2)U(2,inf)", "x!=2"], True),
    ("(-inf,2)U(2,inf)", ["R\\{2}", "(-inf,2)U(2,inf)", "x!=2"], True),
    ("x != 2", ["R\\{2}", "(-inf,2)U(2,inf)", "x!=2"], True),
    ("ℝ\\{2}", ["R\\{2}"], True),
    ("R", ["R\\{2}", "(-inf,2)U(2,inf)", "x!=2"], False),
    ("y≠0", ["R\\{0}", "y!=0"], True),
    ("（-inf，0）U（0，inf）", ["(-inf,0)U(0,inf)"], True),
]


def check_banks() -> tuple[int, int]:
    """每份题库的标准答案（含 accept 里的等价写法），必须能判自己为对。"""
    from quiz import grade as g  # 局部别名，避免和模块级重名混淆

    total = failed = 0
    for path in sorted(BANK_DIR.glob("*.toml")):
        bank = load_bank(path.stem)
        for q in bank["q"]:
            total += 1
            kind = q["type"]
            if kind == "expr":
                ok = g(q, str(q["answer"]), None)
                for alt in q.get("accept", []):
                    total += 1
                    if not g(q, alt, None):
                        failed += 1
                        print(f"✗ 题库 {path.name} 的 {q['id']} 等价写法 {alt!r} 判不过")
            elif kind == "set":
                ok = g(q, q["accept"][0], None)
            elif kind == "choice":
                _, letter = render_choice(q)
                ok = g(q, letter, letter)
            else:
                continue
            if not ok:
                failed += 1
                print(f"✗ 题库 {path.name} 的 {q['id']} 标准答案判不过")
    return total, failed


def main() -> int:
    failed = 0
    for given, ref, want in EXPR_CASES:
        got = expr_equal(given, ref)
        if got != want:
            failed += 1
            print(f"✗ expr {given!r} vs {ref!r} → {got}，期望 {want}")
    for given, accept, want in SET_CASES:
        got = grade({"type": "set", "accept": accept}, given, None)
        if got != want:
            failed += 1
            print(f"✗ set  {given!r} vs {accept} → {got}，期望 {want}")

    bank_total, bank_failed = check_banks()
    failed += bank_failed

    total = len(EXPR_CASES) + len(SET_CASES) + bank_total
    print(f"{total - failed}/{total} 通过" if not failed else f"{failed}/{total} 失败")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
