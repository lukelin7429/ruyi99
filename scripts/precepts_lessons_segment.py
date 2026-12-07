#!/usr/bin/env python3
"""把 CBETA T1484《梵網經》卷下的戒本部分切成 62 課的原文，寫進 data/precepts_lessons/pNN.json 的 "src" 欄。
已存在的 json 只更新 src／title 等基本欄位，不動白話、講解、小考。"""
import json, re, sys, pathlib
VAULT = pathlib.Path.home()/"Library/Mobile Documents/iCloud~md~obsidian/Documents/第二大腦/知識庫/佛法/大正藏/11_律部/T1484_梵網經.md"
OUT = pathlib.Path(__file__).resolve().parent.parent/"data/precepts_lessons"
lines = VAULT.read_text(encoding="utf-8").split("\n")
start = next(i for i,l in enumerate(lines) if l.startswith("爾時釋迦牟尼佛，從初現蓮花藏世界"))
end = next(i for i,l in enumerate(lines) if l.startswith("### 梵網經盧舍那佛說菩薩心地戒品第十之下"))
body = lines[start:end]
# 偈頌行保留換行，散文行接起來
paras, cur = [], []
for l in body:
    if not l.strip():
        if cur: paras.append(cur); cur=[]
        continue
    cur.append(l.rstrip())
if cur: paras.append(cur)
def join(p):
    if any("　" in x and "，" in x and len(x)<20 for x in p):  # verse lines
        return "\n".join(x.strip() for x in p)
    return "".join(x.strip() for x in p)
text = "\n\n".join(join(p) for p in paras)

NUM = "一二三四五六七八九十"
def cn(n):
    if n<=10: return NUM[n-1] if n<10 else "十"
    t,o = divmod(n,10)
    return (("" if t==1 else NUM[t-1])+"十"+(NUM[o-1] if o else ""))
HEAVY = ["殺戒","盜戒","婬戒","妄語戒","酤酒戒","說四眾過戒","自讚譭他戒","慳惜加譭戒","瞋心不受悔戒","謗三寶戒"]
LIGHT = ["不敬師友戒","飲酒戒","食肉戒","食五辛戒","不教悔罪戒","不供給請法戒","不往聽法戒","心背大乘戒","不看病戒","畜殺具戒",
 "國使戒","販賣戒","謗譭戒","放火焚燒戒","僻教戒","為利倒說戒","恃勢乞求戒","無解作師戒","兩舌戒","不行放救戒",
 "瞋打報讎戒","憍慢不請法戒","憍慢僻說戒","不習學佛戒","不善知眾戒","獨受利養戒","受別請戒","別請僧戒","邪命戒","經理白衣戒",
 "不行救贖戒","損害眾生戒","邪業覺觀戒","暫離菩提心戒","不發願戒","不發誓戒","冒難遊行戒","乖尊卑次第戒","不修福慧戒","揀擇受戒戒",
 "為利作師戒","為惡人說戒戒","故起犯戒心戒","不供養經典戒","不化眾生戒","說法不如法戒","非法制限戒","破法戒"]

# 切點
m_heavy0 = text.index("佛言：「佛子！若自殺")
m_light0 = text.index("佛告諸菩薩言：「已說十波羅提木叉竟")
m_tail = text.index("「諸佛子！是四十八輕戒！汝等受持")
m_verse = text.index("「我今盧舍那")
m_xiao = text.index("爾時釋迦牟尼佛，初坐菩提樹下成無上覺")
pre1, pre2, pre3 = text[:m_verse], text[m_verse:m_xiao], text[m_xiao:m_heavy0]
heavy_txt = text[m_heavy0:m_light0]
light_txt = text[m_light0:m_tail]
tail = text[m_tail:]
def split_precepts(t, first_marker):
    idx = sorted([m.start() for m in re.finditer(r"「若佛子！", t)] + [m.start()+1 for m in re.finditer(r"」佛言：「佛子！", t)])
    parts, prev = [], 0
    for i in idx:
        if i==0 or not re.search(r"(輕垢|波羅夷)罪", t[prev:i]): continue
        parts.append(t[prev:i]); prev=i
    parts.append(t[prev:])
    return [p.strip() for p in parts]
heavy = split_precepts(heavy_txt, "")
light = split_precepts(light_txt, "")
assert len(heavy)==10, len(heavy)
assert len(light)==48, len(light)

lessons = []
lessons.append(dict(kind="序",title="戒序一　光明金剛寶戒",short="光明金剛寶戒",src=pre1.strip()))
lessons.append(dict(kind="序",title="戒序二　盧舍那佛誦戒偈",short="盧舍那佛誦戒偈",src=pre2.strip()))
lessons.append(dict(kind="序",title="戒序三　孝名為戒",short="孝名為戒",src=pre3.strip()))
for i,(n,s) in enumerate(zip(HEAVY,heavy),1):
    lessons.append(dict(kind="重",no=i,title=f"十重戒．第{cn(i)}　{n}",short=n,src=s))
for i,(n,s) in enumerate(zip(LIGHT,light),1):
    lessons.append(dict(kind="輕",no=i,title=f"四十八輕戒．第{cn(i)}　{n}",short=n,src=s))
lessons.append(dict(kind="流通",title="流通分　受持功德與結偈",short="受持功德與結偈",src=tail.strip()))
assert len(lessons)==62
for k,L in enumerate(lessons,1):
    f = OUT/f"p{k:02d}.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    d.update(id=f"p{k:02d}", **L)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok", len(lessons))
for k,L in enumerate(lessons,1):
    print(f"p{k:02d}", L["title"], len(L["src"]))
