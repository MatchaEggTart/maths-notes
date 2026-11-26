# 本工作区落盘约定

本工作区只覆盖一个主题：单变量微积分。以后要学别的（线性代数、概率），另开一个工作区，
不要往 `MISSION.md` 里塞第二个主题。

## 新会话从这里开始

**这条给「没有任何上下文的新 agent」看。** 按顺序做，不要跳过：

1. 读 `MISSION.md` —— 为什么学，成功长什么样。
2. 读 `learning-records/` 里编号最大的 2-3 份 —— 上次学到哪、哪里有缺口。
3. 跑 `python3 tools/due.py` —— 有到期该重做的题就先让用户做掉，别急着开新课。
4. 看 `docs/lessons/` 最大编号，下一课是它 +1；对应题库在 `tools/bank/<节号>.toml`。
5. 用户跑完测试后，读 `tools/runs/` 里最新那份 JSON，写一条 `learning-records/`。
6. 改判分器或题库，跑 `python3 tools/test_quiz.py`，必须全绿。

用户说「继续」就够了，不需要他复述背景——背景都在这几个文件里。

## 测试怎么跑

```bash
python3 tools/quiz.py 1.5             全部题目
python3 tools/quiz.py 1.5 --only 1.5-3,1.5-6   只跑指定题
python3 tools/quiz.py 1.5 --retest    只跑到期的
python3 tools/due.py                  哪些题已经到期
python3 tools/test_quiz.py            判分器自检（改完必须全绿）
```

## 公式怎么写字

**不写 LaTeX。** 所有文件里的公式一律用纯文本，保证在编辑器里直接看也读得懂。

```
x^2            幂
(x-3)/2        分式（分子整个括号，别写 x-3/2）
sqrt(x+3)      根号
+inf / -inf    无穷
R              实数集
R\{2}          去掉 2 的实数集
[0, +inf)      区间
f^-1(x)        反函数
f(g(x))        复合（不用 f∘g 这种记号，除非真的需要强调「复合」这个操作本身）
```

Unicode 只用于单个符号：`≠`、`⊆`、`→`、`∘`。不用 `\frac`、`\sqrt`、`$...$`。

## 文件分工

- `calculus/*.org` — 手写原始材料，只由人写。agent 只读，不改、不转换格式。
- `docs/lessons/*.md` — 课的产出，只由 agent 写。
- 两者不互相复制。内容冲突时以 Banner 书为准。

## 引用

- 引书只到「章.节」，不给页码。
- 引 ss587 也只给节号（集标题里那个），不写第几集。

## 题目

- 验收题的正本只能来自：书后习题 / Paul's Online Math Notes / OpenStax。
- agent 可以做的：把书后题改排成不看答案的测试、出变式（改参数/改条件）、诊断错因并给出处。
- agent 不可以做的：凭印象编一道题当验收题。
- 题库里每道题必须有 `origin`（这题从哪变来的）。
- 改判分器必须跑 `python3 tools/test_quiz.py`，且必须全绿才能算改完。

## tools/runs/

`tools/runs/` 里是用户的真实作答记录，**只许增，不许删**。

- 不许 `rm`、不许 `rm -rf`、不许用通配符批量清理（已经因此误删过两次）。
- 要试跑就写到 /tmp：`python3 tools/quiz.py 1.3 --only 1.3-7` 跑完手动确认文件名再删单条。
- 实在要清，只许删自己刚生成的那一个完整路径，且删之前先 `ls` 确认不是用户的成绩。
