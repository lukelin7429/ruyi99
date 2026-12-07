#!/usr/bin/env python3
"""驗收《梵網經菩薩戒》每日一課的內容（不改檔，只報告）。

檢查：
1. 講解裡的古德引句（q）逐字出自 vault 的 T1484／T1811–T1815 原文（不計標點）
2. 小考正解位置符合 ans_key
3. 簡體字（需 opencc；沒有就略過）、日文假名、現代法師著作名
4. 選項結構洩題：正解特別長、唯一帶括號
用法：python3 scripts/precepts_lessons_verify.py [p01 p02 ...]
"""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data/precepts_lessons"
V = pathlib.Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/第二大腦/知識庫/佛法/大正藏"
FILES = [V / "11_律部/T1484_梵網經.md"] + sorted((V / "17_律疏部").glob("T181[1-5]_*.md"))
PUNCT = re.compile(r"[\s，。、；：！？「」『』（）《》〈〉．…—─　\-,.;:!?()\"'\[\]0-9a-zA-Z]")
norm = lambda s: PUNCT.sub("", s)
corpus = norm("".join(f.read_text(encoding="utf-8") for f in FILES))

try:
    import opencc
    T2S = opencc.OpenCC("t2s")
    S2T = opencc.OpenCC("s2t")
except Exception:
    T2S = None

# 繁簡同形、或 opencc 會誤報的字
OK_SAME = set("乾後里麵著於台云余吃群才只志系")

def texts(d):
    yield "lead", d.get("lead", "")
    for s in d.get("segs", []):
        yield "白話", s["b"]
    for sec in d.get("sections", []):
        yield "小標", sec["h"]
        for b in sec["body"]:
            for k in ("p", "q", "cite"):
                if k in b:
                    yield k, b[k]
            for x in b.get("li", []):
                yield "li", x
    for t in d.get("terms", []):
        yield "名相", t["t"] + t["pl"] + t["df"]
    yield "reflect", d.get("reflect", "")
    for q in d.get("quiz", []):
        yield "小考", q["q"] + "".join(q["opts"]) + q["why"]

def simp_chars(s):
    if not T2S:
        return []
    bad = []
    for ch in set(s):
        if ch in OK_SAME or not ("一" <= ch <= "鿿"):
            continue
        if S2T.convert(ch) != ch and T2S.convert(ch) == ch:
            bad.append(ch)
    return bad

def check(d):
    out = []
    for sec in d.get("sections", []):
        for b in sec["body"]:
            if "q" in b and norm(b["q"]) not in corpus:
                out.append(f"引句找不到原文：{b['q'][:40]}…（{b.get('cite','')}）")
    key = d.get("ans_key")
    got = "".join("ABCD"[q["ans"]] for q in d.get("quiz", []))
    if key and got != key:
        out.append(f"答案位置 {got} ≠ 指定 {key}")
    allt = "".join(t for _, t in texts(d))
    sc = simp_chars(allt)
    if sc:
        out.append("疑似簡體字：" + "".join(sorted(sc)))
    if re.search(r"[぀-ヿ]", allt):
        out.append("出現日文假名")
    for name in ("演培", "聖一", "印順", "淨空", "弘一"):
        if name in allt:
            out.append(f"提到現代法師：{name}")
    for i, q in enumerate(d.get("quiz", []), 1):
        L = [len(o) for o in q["opts"]]
        a = q["ans"]
        others = [l for j, l in enumerate(L) if j != a]
        if L[a] > max(others) * 1.35 and L[a] - max(others) >= 5:
            out.append(f"第 {i} 題正解特別長")
        par = [("（" in o or "(" in o) for o in q["opts"]]
        if par[a] and sum(par) == 1:
            out.append(f"第 {i} 題只有正解帶括號")
        if any(x in "".join(q["opts"]) for x in ("以上皆", "皆是", "皆非")):
            out.append(f"第 {i} 題有「以上皆是／皆非」類選項")
    return out

def main():
    want = set(sys.argv[1:])
    total = 0
    for f in sorted(DATA.glob("p*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if want and d["id"] not in want:
            continue
        if not d.get("quiz"):
            print(d["id"], "（尚未撰寫）")
            continue
        r = check(d)
        total += len(r)
        for x in r:
            print(d["id"], x)
    print("問題總數：", total, "" if T2S else "（未裝 opencc，簡體字未檢查）")

if __name__ == "__main__":
    main()
