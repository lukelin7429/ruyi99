#!/usr/bin/env python3
"""產生《梵網經菩薩戒》每日一課 App：study-group/precepts/lessons/

資料：data/precepts_lessons/pNN.json（原文由 precepts_lessons_segment.py 從 CBETA T1484 切出；
白話、講解、名相、小考由人工／Claude 撰寫）。只有內容齊全的課才會產生頁面，其餘在目錄顯示「準備中」。

用法：python3 scripts/build_precepts_lessons.py [--check]
"""
import html, json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data/precepts_lessons"
OUT = ROOT / "study-group/precepts/lessons"
TPL = ROOT / "scripts/precepts_lessons_tpl"
BASE = "/study-group/precepts/lessons/"
P = "fw"  # localStorage 前綴

e = html.escape

def rich(s):
    """白話／講解用：［］包起來的補充變灰；**粗體**；其他跳脫。"""
    s = e(s)
    s = re.sub(r"［(.*?)］", r'<span class="wl-add">［\1］</span>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s

def load():
    L = []
    for f in sorted(DATA.glob("p*.json")):
        L.append(json.loads(f.read_text(encoding="utf-8")))
    return L

def complete(d):
    return all(d.get(k) for k in ("segs", "sections", "terms", "quiz", "lead"))

def validate(d):
    errs = []
    joined = "".join(s["y"] for s in d["segs"])
    norm = lambda x: re.sub(r"\s+", "", x)
    if norm(joined) != norm(d["src"]):
        errs.append("segs 接起來不等於 src（原文被改動或漏段）")
    if len(d["quiz"]) != 5:
        errs.append(f"小考應為 5 題，現有 {len(d['quiz'])}")
    for i, q in enumerate(d["quiz"], 1):
        if len(q["opts"]) != 4 or not 0 <= q["ans"] <= 3:
            errs.append(f"第 {i} 題選項或答案格式錯")
    return errs

def minutes(d):
    n = len(d["src"]) * 2  # 原文讀得慢
    n += sum(len(s["b"]) for s in d["segs"])
    n += len(d["lead"])
    for sec in d["sections"]:
        for b in sec["body"]:
            n += len(b.get("p", "") + b.get("q", "") + "".join(b.get("li", [])))
    n += sum(len(t["t"] + t["pl"] + t["df"]) for t in d["terms"])
    n += sum(len(q["q"] + "".join(q["opts"]) + q["why"]) for q in d["quiz"])
    return max(8, round(n / 260 + 3))  # 約每分鐘 260 字，加上作答時間

KIND_LABEL = {"序": "戒序", "重": "十重戒", "輕": "四十八輕戒", "流通": "流通分"}

def head(title, desc, canon):
    return f'''<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" type="image/png" sizes="32x32" href="{BASE}icons/fanwang-32.png">
  <link rel="icon" type="image/svg+xml" href="{BASE}icons/fanwang.svg">
  <link rel="apple-touch-icon" href="{BASE}icons/fanwang-180.png">
  <link rel="manifest" href="{BASE}manifest.webmanifest">
  <meta name="apple-mobile-web-app-title" content="梵網經菩薩戒">
  <meta name="theme-color" content="#7a3b2e">
  <link rel="canonical" href="https://ruyi99.org{canon}">
  <link rel="stylesheet" href="/assets/css/site.css">
  <link rel="stylesheet" href="/assets/css/search.css">
  <title>{e(title)} · 如意精舍</title>
  <meta name="description" content="{e(desc)}">
'''

TOPBAR = '''  <header class="topbar"><div class="topbar-inner"><a class="brand" href="/"><img class="brand-logo" src="/assets/img/ruyi-logo.png" alt="如意精舍" width="42" height="42"><span>如意精舍<small>RU-YI MEDITATION</small></span></a><nav class="nav"><a href="/">首頁</a><a href="/bhikkhuni/">法師簡介</a><a href="/study-group/" class="active">讀書會</a><a href="/news/">法會資訊</a><a href="/videos/">影音</a><a href="/column/">專欄</a><a href="/learn/">學習園地</a></nav><div class="topbar-actions"><button type="button" class="nav-search-btn" id="siteSearchBtn" aria-label="搜尋本站" title="搜尋（按 /）">搜尋</button></div></div></header>
'''

TAIL = '''  <script>window.RS_INDEX="/search.json"</script><script src="/assets/js/site.js"></script><script src="/assets/js/search.js"></script>
</body>
</html>
'''

COMMON_JS = '''
    var root=document.documentElement,KEY='lr-fs',v=1,P='%s';
    try{v=parseFloat(localStorage.getItem(KEY))||1}catch(e){}
    function set(x){v=Math.min(1.5,Math.max(.85,Math.round(x*100)/100));root.style.setProperty('--lr-fs',v);
      try{localStorage.setItem(KEY,v)}catch(e){}}
    set(v);
    var tb=document.querySelector('.topbar'),tl=document.querySelector('.lr-tools');
    function pin(){if(tb&&tl&&getComputedStyle(tb).position!=='static')tl.style.top=tb.getBoundingClientRect().height+'px'}
    pin();window.addEventListener('resize',pin);
    document.getElementById('fsDown').onclick=function(){set(v-.1)};
    document.getElementById('fsUp').onclick=function(){set(v+.1)};
    function g(k){try{return localStorage.getItem(P+'-'+k)}catch(e){return null}}
    function s(k,x){try{localStorage.setItem(P+'-'+k,x)}catch(e){}}
''' % P

LESSON_JS = '''  <script>
  (function(){''' + COMMON_JS + '''
    var day=document.body.dataset.day;s('last',day);
    var mk=document.getElementById('fwMark');
    function paint(){var on=g('read-'+day)==='1';mk.classList.toggle('on',on);mk.textContent=on?'✓ 今天這課讀完了':'讀完了，打個勾'}
    mk.onclick=function(){s('read-'+day,g('read-'+day)==='1'?'0':'1');paint()};paint();
    var qz=document.getElementById('lrQuiz');
    if(qz){var qs=qz.querySelectorAll('.qz'),out=qz.querySelector('.qz-result'),done=0,good=0;
      qs.forEach(function(f){var ans=+f.dataset.ans,bs=f.querySelectorAll('button');
        bs.forEach(function(b,i){b.onclick=function(){bs.forEach(function(x){x.disabled=true});
          bs[ans].classList.add('ok');if(i!==ans)b.classList.add('ng');else good++;
          f.querySelector('.qz-why').hidden=false;done++;
          if(done===qs.length){out.hidden=false;out.querySelector('.qz-score').textContent='答對 '+good+'／'+qs.length;
            var best=+(g('quiz-'+day)||-1);if(good>best)s('quiz-'+day,good);
            if(g('read-'+day)!=='1'){s('read-'+day,'1');paint()}}}})});
      qz.querySelector('.qz-reset').onclick=function(){qs.forEach(function(f){f.querySelectorAll('button').forEach(function(b){b.disabled=false;b.classList.remove('ok','ng')});
        f.querySelector('.qz-why').hidden=true});done=0;good=0;out.hidden=true;qs[0].scrollIntoView({behavior:'smooth',block:'center'})}}
  })();
  </script>
'''

INDEX_JS = '''  <script>
  (function(){''' + COMMON_JS + '''
    var links=document.querySelectorAll('.lr-days a'),read=0,pts=0,total=links.length;
    links.forEach(function(a){var k=a.dataset.day,r=g('read-'+k)==='1',q=g('quiz-'+k);
      if(r)read++;if(q!==null&&+q>=0)pts+=+q;
      if(r||q!==null){var t=document.createElement('span');t.className='qz-done';
        t.textContent=(r?'✓ 讀完':'')+(q!==null?'　小考 '+q+'／5':'');a.appendChild(t)}});
    document.getElementById('fwRead').textContent=read;
    document.getElementById('fwPts').textContent=pts;
    var last=g('last'),go=document.getElementById('lrResume');
    if(last){var a=document.querySelector('.lr-days a[data-day="'+last+'"]');
      if(a){var i=[].indexOf.call(links,a);
        var nx=(g('read-'+last)==='1'&&links[i+1])?links[i+1]:a;
        go.href=nx.getAttribute('href');go.querySelector('b').textContent=nx.querySelector('.t').textContent;
        go.firstChild.textContent=(nx===a?'接著讀':'下一課')+'　';go.hidden=false}}
  })();
  </script>
'''

def lesson_page(d, prev, nxt, num):
    day = d["id"]
    css = (TPL / "lesson.css").read_text(encoding="utf-8")
    kind = KIND_LABEL[d["kind"]]
    verse = "\n" in d["src"]
    mins = minutes(d)
    out = [head(f"《梵網經菩薩戒》{d['title'].replace('　', ' ')}．每日一課", d["lead"][:110], f"{BASE}{day}/")]
    out.append("  <style>\n" + css + "  </style>\n</head>\n")
    out.append(f'<body data-day="{day}">\n' + TOPBAR)
    out.append(f'''  <section class="lr-hero"><div class="lr-wrap">
    <div class="lr-crumb"><a href="/">首頁</a><span>›</span><a href="/study-group/">讀書會</a><span>›</span><a href="/study-group/precepts/">梵網經菩薩戒</a><span>›</span><a href="../">每日一課</a></div>
    <p class="lr-kicker">梵網經菩薩戒．第 {num} 課／共 62 課</p>
    <h1>{e(d["short"])}</h1>
    <div class="wl-info"><span>位置<b>{e(d["title"].split("　")[0])}</b></span><span>經文<b>約 {len(re.sub(r"[，。、；：！？「」『』　\\s]", "", d["src"]))} 字</b></span><span>閱讀<b>約 {mins} 分鐘</b></span></div>
    <p class="lr-lead">{rich(d["lead"])}</p>
  </div></section>
  <div class="lr-tools"><div class="lr-wrap"><a href="../">☰ 目錄</a><div class="lr-fsbtns"><button type="button" id="fsDown" aria-label="字縮小">A－</button><button type="button" id="fsUp" aria-label="字放大">A＋</button></div></div></div>
  <main class="lr-main"><div class="lr-wrap">
''')
    # 原文
    out.append(f'    <section class="wl-sec" aria-labelledby="h-src"><h2 id="h-src">原文 <small>鳩摩羅什譯．依 CBETA 大正藏</small></h2><div class="wl-src{" fw-verse" if verse else ""}">\n')
    for i, s in enumerate(d["segs"], 1):
        out.append(f'      <div class="seg" id="y{i}"><a class="wl-no" href="#b{i}" title="看白話">{i}</a><p>{e(s["y"].strip())}</p></div>\n')
    out.append("    </div></section>\n")
    # 白話
    out.append('    <section class="wl-sec" aria-labelledby="h-bh"><h2 id="h-bh">白話 <small>逐段對應原文</small></h2>\n      <p class="wl-legend">點段號可跳回原文。<span class="wl-add">［灰色括號］</span>內是白話補充，經文沒有明說。</p><div class="wl-bh">\n')
    for i, s in enumerate(d["segs"], 1):
        out.append(f'      <div class="seg" id="b{i}"><a class="wl-no" href="#y{i}" title="看原文">{i}</a><p>{rich(s["b"])}</p></div>\n')
    out.append("    </div></section>\n")
    # 講解
    out.append('    <section class="wl-sec" aria-labelledby="h-exp"><h2 id="h-exp">講解 <small>依古德註疏整理</small></h2><div class="fw-exp">\n')
    for sec in d["sections"]:
        out.append(f'      <h3>{e(sec["h"])}</h3>\n')
        for b in sec["body"]:
            if "p" in b:
                out.append(f'      <p>{rich(b["p"])}</p>\n')
            elif "q" in b:
                out.append(f'      <blockquote class="fw-q"><p>{e(b["q"])}</p><cite>── {e(b["cite"])}</cite></blockquote>\n')
            elif "li" in b:
                out.append("      <ul>" + "".join(f"<li>{rich(x)}</li>" for x in b["li"]) + "</ul>\n")
    out.append("    </div></section>\n")
    # 名相
    out.append('    <section class="wl-sec" aria-labelledby="h-t"><h2 id="h-t">名相 <small>一句白話＋精確定義</small></h2><div class="wl-terms">\n')
    for t in d["terms"]:
        rf = f' <span class="rf">（{e(t["rf"])}）</span>' if t.get("rf") else ""
        out.append(f'      <div class="wl-term"><h3>{e(t["t"])}</h3><p class="pl">{rich(t["pl"])}</p><p class="df">{rich(t["df"])}{rf}</p></div>\n')
    out.append("    </div></section>\n")
    if d.get("reflect"):
        out.append(f'    <div class="fw-think"><b>想一想</b>{rich(d["reflect"])}</div>\n')
    # 小考
    out.append(f'    <section class="lr-quiz" id="lrQuiz"><h2>小考</h2><p class="qz-sub">5 題單選，點選答案立刻顯示對錯與解析；成績只記在這支手機上，不會送出。</p>')
    for i, q in enumerate(d["quiz"], 1):
        opts = "".join(f'<button type="button">{"ABCD"[j]}．{e(o)}</button>' for j, o in enumerate(q["opts"]))
        out.append(f'<fieldset class="qz" data-ans="{q["ans"]}"><legend>{i}．{e(q["q"])}</legend><div class="qz-opts">{opts}</div><p class="qz-why" hidden><b>答案：{"ABCD"[q["ans"]]}</b>　{rich(q["why"])}</p></fieldset>')
    out.append('<p class="qz-result" hidden><span class="qz-score"></span>　<button type="button" class="qz-reset">重新作答</button></p></section>\n')
    out.append('    <div class="fw-mark"><button type="button" id="fwMark">讀完了，打個勾</button></div>\n')
    # 上下課
    pv = f'<a href="../{prev["id"]}/"><small>← 上一課</small>{e(prev["short"])}</a>' if prev else "<span></span>"
    nx = f'<a class="nx" href="../{nxt["id"]}/"><small>下一課 →</small>{e(nxt["short"])}</a>' if nxt else "<span></span>"
    out.append(f'    <nav class="lr-daynav" aria-label="上一課、下一課">{pv}{nx}</nav>\n')
    srcs = "；".join(e(x) for x in d.get("sources", []))
    out.append(f'''    <p class="lr-license">原文：姚秦鳩摩羅什譯《梵網經盧舍那佛說菩薩心地戒品第十卷下》，依 CBETA 電子佛典《大正藏》第 24 冊 No. 1484 錄出，不更動經文用字（與通行誦戒本偶有一二字出入），段號是本站為了對照而加的。白話、講解、名相與小考是如意精舍讀書會的研讀整理，一切以經文為準。{("本課講解參考：" + srcs + "。") if srcs else ""}
      延伸閱讀：<a href="/study-group/precepts/precept-text/">梵網經菩薩戒戒本全文</a>．<a href="/study-group/precepts/">如意精舍梵網經菩薩戒讀書會</a></p>
  </div></main>
''')
    out.append(LESSON_JS + TAIL)
    return "".join(out)

GROUPS = [
    ("序", "戒序", "第 1～3 課．佛陀為什麼說這部戒、誰可以受戒"),
    ("重", "十重戒", "第 4～13 課．菩薩戒的十條根本大戒"),
    ("輕1", "四十八輕戒（一）", "第一～十輕戒．敬師、飲食、聽法、看病"),
    ("輕2", "四十八輕戒（二）", "第十一～二十輕戒．不害、不謗、放生救護"),
    ("輕3", "四十八輕戒（三）", "第二十一～三十輕戒．不報讎、求法、利養與僧事"),
    ("輕4", "四十八輕戒（四）", "第三十一～三十九輕戒．救護、發願、修福慧"),
    ("輕5", "四十八輕戒（五）", "第四十～四十八輕戒．授戒、說法、護法"),
    ("流通", "流通分", "第 62 課．受持的功德與結偈"),
]

def group_of(d):
    if d["kind"] != "輕":
        return d["kind"]
    n = d["no"]
    return "輕1" if n <= 10 else "輕2" if n <= 20 else "輕3" if n <= 30 else "輕4" if n <= 39 else "輕5"

def index_page(L, ready):
    css = (TPL / "index.css").read_text(encoding="utf-8")
    out = [head("《梵網經菩薩戒》每日一課", "梵網經菩薩戒十重四十八輕，每天一課十幾分鐘：原文、白話、古德講解、名相，最後五題小考。會記得讀到哪裡、答對幾題。", BASE)]
    out.append("  <style>\n" + css + "  </style>\n</head>\n<body>\n" + TOPBAR)
    out.append(f'''  <section class="lr-hero"><div class="lr-wrap">
    <div class="lr-crumb"><a href="/">首頁</a><span>›</span><a href="/study-group/">讀書會</a><span>›</span><a href="/study-group/precepts/">梵網經菩薩戒</a><span>›</span><span>每日一課</span></div>
    <p class="lr-kicker">梵網經菩薩戒．每日一課</p>
    <h1>梵網經菩薩戒本</h1>
    <p class="lr-meta">姚秦鳩摩羅什譯．十重四十八輕．共 62 課</p>
    <p class="lr-lead">每天讀一課，大約十幾分鐘：先讀原文，再讀逐段白話；接著是依古德註疏整理的講解，說明這條戒為什麼制、怎樣算犯、什麼情況不犯；最後五題小考，點選答案立刻看到對錯和解析。這支手機會記得您讀到哪一課。</p>
    <div class="fw-stats"><div><b id="fwRead">0</b><span>已讀完（課）</span></div><div><b id="fwPts">0</b><span>小考累計答對（題）</span></div></div>
    <a id="lrResume" class="lr-resume" href="#" hidden>接著讀　<b></b>　→</a>
  </div></section>
  <div class="lr-tools"><div class="lr-wrap"><span>已上線 {len(ready)}／62 課</span><div class="lr-fsbtns"><button type="button" id="fsDown" aria-label="字縮小">A－</button><button type="button" id="fsUp" aria-label="字放大">A＋</button></div></div></div>
  <main class="lr-main"><div class="lr-wrap">
''')
    for key, name, sub in GROUPS:
        items = [(i, d) for i, d in enumerate(L, 1) if group_of(d) == key]
        out.append(f'    <section class="wl-part"><h2>{e(name)}<small>{e(sub)}</small></h2><ol class="lr-days">\n')
        for i, d in items:
            label = d["title"].split("　")[0].replace("十重戒．", "十重．").replace("四十八輕戒．", "輕戒．")
            if d["id"] in ready:
                out.append(f'      <li><a href="{d["id"]}/" data-day="{d["id"]}"><span class="d">第 {i} 課．{e(label)}</span><span class="t">{e(d["short"])}</span><span class="r">約 {minutes(d)} 分鐘．小考 5 題</span></a></li>\n')
            else:
                out.append(f'      <li><span class="off"><span class="d">第 {i} 課．{e(label)}</span><span class="t">{e(d["short"])}</span><span class="r">準備中</span></span></li>\n')
        out.append("    </ol></section>\n")
    out.append('''    <p class="lr-license">讀書紀錄（讀到哪一課、小考答對幾題）只存在這支手機的瀏覽器裡，不會上傳，也不必登入；換手機或清除瀏覽資料會重新開始。想加到手機桌面：iPhone 用 Safari 開本頁，按「分享」→「加入主畫面」；Android 用 Chrome 開本頁，按右上角「⋮」→「加到主畫面」。</p>
  </div></main>
''')
    out.append(INDEX_JS + TAIL)
    return "".join(out)

def main():
    check = "--check" in sys.argv
    L = load()
    assert len(L) == 62, len(L)
    ready, bad = [], 0
    for d in L:
        if complete(d):
            errs = validate(d)
            if errs:
                bad += 1
                print(d["id"], "；".join(errs))
            else:
                ready.append(d["id"])
    if check:
        print(f"完整 {len(ready)} 課，有問題 {bad} 課")
        return
    pub = [d for d in L if d["id"] in ready]
    OUT.mkdir(parents=True, exist_ok=True)
    for k, d in enumerate(L):
        if d["id"] not in ready:
            continue
        j = pub.index(d)
        prev = pub[j - 1] if j > 0 else None
        nxt = pub[j + 1] if j + 1 < len(pub) else None
        (OUT / d["id"]).mkdir(exist_ok=True)
        (OUT / d["id"] / "index.html").write_text(lesson_page(d, prev, nxt, k + 1), encoding="utf-8")
    (OUT / "index.html").write_text(index_page(L, set(ready)), encoding="utf-8")
    print(f"產生 {len(ready)} 課＋目錄；有問題 {bad} 課")

if __name__ == "__main__":
    main()
