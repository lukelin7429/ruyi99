/* 攝類學入門 App — 純前端、進度存本機（localStorage，鍵 ct-zh-v1） */
(function () {
  "use strict";
  var UNITS = CT.UNITS, REPLIES = CT.REPLIES, GLOSS = CT.GLOSSARY;
  var KEY = "ct-zh-v1";
  var app = document.getElementById("app");
  var tabbar = document.getElementById("tabbar");

  /* ---------- 儲存 ---------- */
  function load() {
    try { var s = JSON.parse(localStorage.getItem(KEY)); if (s && s.units) return s; } catch (e) {}
    return { units: {}, mode: "formal", last: null };
  }
  var S = load();
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }
  function us(id) {
    if (!S.units[id]) S.units[id] = { seen: {}, ex: 0, ans: {}, q: 0, done: false };
    return S.units[id];
  }

  /* ---------- 小工具 ---------- */
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function reply(id) { for (var i = 0; i < REPLIES.length; i++) if (REPLIES[i].id === id) return REPLIES[i]; }
  var ICON = {
    back: '<svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg>',
    next: '<svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg>',
    check: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    x: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    lock: '<svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
  };
  function toast(msg) {
    var t = $(".toast") || document.body.appendChild(Object.assign(document.createElement("div"), { className: "toast" }));
    t.textContent = msg; t.classList.add("on");
    clearTimeout(toast.h); toast.h = setTimeout(function () { t.classList.remove("on"); }, 1800);
  }
  function ring(pct, size) {
    var r = (size - 6) / 2, c = 2 * Math.PI * r;
    return '<svg class="ring" width="' + size + '" height="' + size + '" viewBox="0 0 ' + size + " " + size + '" aria-hidden="true">' +
      '<circle class="bgc" cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '"/>' +
      '<circle class="fg" cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '" stroke-dasharray="' + c + '" stroke-dashoffset="' + c * (1 - pct / 100) + '" transform="rotate(-90 ' + size / 2 + " " + size / 2 + ')"/>' +
      '<text x="50%" y="50%" text-anchor="middle" dominant-baseline="central">' + Math.round(pct) + "%</text></svg>";
  }

  /* ---------- 進度計算 ---------- */
  function unitPct(u) {
    if (!u.ready) return 0;
    var st = us(u.id);
    var secs = u.sections.length, seen = 0;
    u.sections.forEach(function (s) { if (st.seen[s.id]) seen++; });
    var qn = u.practice.length, qa = Object.keys(st.ans).length;
    return Math.min(100, (seen / secs) * 50 + (qa / qn) * 50);
  }
  function unitScore(u) {
    var st = us(u.id), right = 0, done = 0;
    u.practice.forEach(function (q, i) {
      if (st.ans[i] === undefined) return;
      done++; if (isRight(q, st.ans[i])) right++;
    });
    return { right: right, done: done, total: u.practice.length };
  }
  // 選擇題：正解依「單元號＋題號」輪流放在不同位置，其餘選項保持原順序；作答仍以原始索引判斷
  function optOrder(u, qi, q) {
    var n = q.options.length, k = (u.no * 2 + qi) % n, rest = [], i;
    for (i = 0; i < n; i++) if (i !== q.answer) rest.push(i);
    rest.splice(k, 0, q.answer);
    return rest;
  }
  function isRight(q, a) { return q.type === "reply" ? a === q.answer : Number(a) === q.answer; }
  function readyUnits() { return UNITS.filter(function (u) { return u.ready; }); }

  /* ---------- 路由 ---------- */
  function route() {
    var h = location.hash.replace(/^#\/?/, "");
    var parts = h.split("/");
    $$("a", tabbar).forEach(function (a) { a.classList.remove("on"); });
    if (observer) { observer.disconnect(); observer = null; }
    if (parts[0] === "glossary") { tab("glossary"); renderGlossary(); }
    else if (parts[0] === "progress") { tab("progress"); renderProgress(); }
    else if (/^u\d$/.test(parts[0])) {
      var u = UNITS.filter(function (x) { return x.id === parts[0]; })[0];
      if (u && u.ready) { tabbar.classList.add("hide"); renderUnit(u, parts[1]); return; }
      location.hash = "#/"; return;
    } else { tab("home"); renderHome(); }
    tabbar.classList.remove("hide");
    window.scrollTo(0, 0);
  }
  function tab(name) { var a = $('[data-tab="' + name + '"]', tabbar); if (a) a.classList.add("on"); }
  window.addEventListener("hashchange", route);

  /* ---------- 首頁 ---------- */
  function renderHome() {
    var ready = readyUnits();
    var total = UNITS.length, overall = 0;
    UNITS.forEach(function (u) { overall += unitPct(u); });
    overall = overall / total;
    var cur = (S.last && S.last.unit) ? UNITS.filter(function (u) { return u.id === S.last.unit; })[0] : ready[0];
    var curSec = (S.last && S.last.section) || "intro";
    var curLabel = cur.sections.filter(function (s) { return s.id === curSec; })[0];
    var started = !!S.last;
    var h = '<header class="hero"><div class="eyebrow">如意精舍 因明入門</div><h1>攝類學入門</h1>' +
      "<p>從顏色與形狀學起，練習藏傳辯經的推理方法。六個單元，每單元約二十五分鐘。</p></header>";
    h += '<a class="resume" href="#/' + cur.id + "/" + curSec + '">' + ring(unitPct(cur), 52) +
      "<div><small>" + (started ? "繼續學習" : "從這裡開始") + "</small><b>第" + cur.no + "單元・" + esc(cur.title) + "</b>" +
      "<small>" + (started && curLabel ? "上次讀到：" + curLabel.label : esc(cur.sub)) + "</small></div>" +
      '<span class="go">' + ICON.next + "</span></a>";
    h += '<div class="h2">全部單元</div><ul class="units">';
    UNITS.forEach(function (u) {
      var pct = unitPct(u), st = us(u.id);
      if (u.ready) {
        h += '<li><a class="unit" href="#/' + u.id + '"><span class="no">' + u.no + '</span><span class="meta"><b>' + esc(u.title) + "</b>" +
          '<span class="sub">' + esc(u.sub) + "・約 " + u.minutes + " 分鐘</span>" +
          '<span class="bar"><i style="width:' + pct + '%"></i></span></span>' +
          (st.done ? '<span class="tag done">已完成</span>' : "") + "</a></li>";
      } else {
        h += '<li><div class="unit locked" aria-disabled="true"><span class="no">' + u.no + '</span><span class="meta"><b>' + esc(u.title) + "</b>" +
          '<span class="sub">' + esc(u.sub) + '</span></span><span class="tag">製作中</span></div></li>';
      }
    });
    h += "</ul>";
    h += '<div class="about">這套課程依藏傳寺院攝類學的傳統順序編排：顏色形狀、一與異、定義、因果、遮遣，最後到現量與比量，是讀《釋量論》之前的入門。內容是如意精舍自編，不是任何課本的翻譯。整體進度 ' + Math.round(overall) + '%。<br><a href="/study-group/" style="color:var(--accent)">回如意精舍讀書會</a></div>';
    app.innerHTML = h;
  }

  /* ---------- 單元 ---------- */
  var observer = null;
  function line(formal, plain) {
    var m = S.mode;
    return '<div class="formal">' + esc(m === "plain" ? plain : formal) + '</div><div class="plainline">' + esc(m === "plain" ? formal : plain) + "</div>";
  }
  function badge(id) { return '<span class="badge b-' + id + '">' + reply(id).label + "</span>"; }

  function renderUnit(u, secId) {
    var st = us(u.id);
    var h = '<header class="uhead"><div class="row"><a class="iconbtn" href="#/" aria-label="回課程">' + ICON.back + "</a>" +
      '<div class="t"><small>第' + u.no + "單元</small>" + esc(u.title) + "</div>" +
      '<div class="seg" role="group" aria-label="論式顯示方式"><button data-mode="formal">論式</button><button data-mode="plain">白話</button></div></div>' +
      '<nav class="jump" aria-label="跳到段落">';
    u.sections.forEach(function (s) {
      h += '<a href="#/' + u.id + "/" + s.id + '" data-sec="' + s.id + '"' + (st.seen[s.id] ? ' class="seen"' : "") + ">" + s.label + "</a>";
    });
    h += '</nav><div class="uprog"><i></i></div></header><main>';

    var n = 0;
    function sk(title) { n++; return '<div class="sk"><span class="n">' + String(n).padStart(2, "0") + "</span><h2>" + title + "</h2></div>"; }

    // 引子
    var I = u.intro;
    h += '<section class="s" id="s-intro">' + sk("先想一個問題") + '<p class="lead">' + esc(I.lead) + "</p>";
    I.body.forEach(function (p) { h += "<p>" + esc(p) + "</p>"; });
    if (I.big) h += '<div class="bigq">' + esc(I.big) + "</div>";
    if (I.why) {
      h += '<div class="stack why">';
      I.why.forEach(function (w) { h += '<div class="card"><h3>' + esc(w.h) + "</h3><p>" + esc(w.p) + "</p></div>"; });
      h += "</div>";
    }
    h += "</section>";

    // 論式
    var F = u.form;
    if (F) h += '<section class="s" id="s-form">' + sk("論式的三個成分") + "<p>" + esc(F.lead) + '</p><div class="pattern">';
    if (F) F.pattern.forEach(function (p) { h += '<span class="chip r-' + p.role + '">' + esc(p.text) + "</span>"; });
    if (F) { h += '</div><div class="parts">';
    F.parts.forEach(function (p) { h += '<div class="part r-' + p.role + '"><b>' + p.name + "</b><span>" + esc(p.gloss) + "</span><em>" + esc(p.ex) + "</em></div>"; });
    h += '</div><div class="card">' + line(F.example, F.plain) + '</div><p class="note">' + esc(F.note) + "</p></section>"; }

    // 回應
    var R = u.replies;
    if (R) { h += '<section class="s" id="s-replies">' + sk("答方的三種回應") + "<p>" + esc(R.lead) + '</p><div class="stack">';
    R.items.forEach(function (r) {
      h += '<div class="card reply">' + badge(r.id) + "<div><b>" + esc(r.plain) + "</b><p>" + esc(r.when) + "</p></div></div>";
    });
    h += '</div><p class="note">' + esc(R.key) + '</p><h3 style="font-size:16px;margin:18px 0 0">每一題都問兩步</h3><div class="flow">';
    R.steps.forEach(function (s, i) {
      h += '<div class="q"><div class="qbox"><b>' + esc(s.q) + "</b><span>" + esc(s.d) + '</span></div><div class="no">否 ' + badge(s.no === "因不成" ? "unest" : "nopv") + "</div></div>";
      h += '<div class="yes">是' + (i === R.steps.length - 1 ? "，兩關都過" : "，往下問") + "</div>";
    });
    h += '<div class="end">' + badge("accept") + "</div></div></section>"; }

    // 回顧（第二單元起）
    if (u.recap) {
      var R1 = UNITS[0].replies;
      h += '<section class="s" id="s-recap">' + sk("回顧：三種回應") + "<p>" + esc(u.recap) + '</p><div class="stack">';
      R1.items.forEach(function (r) {
        h += '<div class="card reply">' + badge(r.id) + "<div><b>" + esc(r.plain) + "</b><p>" + esc(r.when) + "</p></div></div>";
      });
      h += '</div><p class="note">先問因成不成立，再問周遍不周遍。順序不變。</p></section>';
    }

    // 顏色
    var C = u.content;
    if (C) {
    var SW = { "青": "#2f6db3", "黃": "#e2b621", "赤": "#c4372b", "白": "#f4f1ea" };
    h += '<section class="s" id="s-content">' + sk("今天的題材：顏色與形狀") + "<p>" + esc(C.lead) + "</p>";
    C.groups.forEach(function (g) {
      h += '<div class="grp"><h3>' + esc(g.name) + '</h3><div class="gn">' + esc(g.note) + '</div><div class="tiles">';
      g.items.forEach(function (it) {
        h += SW[it] ? '<span class="tile sw" style="--c:' + SW[it] + '">' + it + "</span>" : '<span class="tile">' + it + "</span>";
      });
      h += "</div></div>";
    });
    h += "<blockquote>" + esc(C.quote) + "<cite>" + esc(C.quoteSrc) + '</cite></blockquote><p class="note">' + esc(C.plainNote) + "</p></section>";
    }

    // 新概念（第二單元起）
    var K = u.concept;
    if (K) {
      h += '<section class="s" id="s-concept">' + sk(esc(K.title)) + "<p>" + esc(K.lead) + '</p><div class="stack">';
      K.cards.forEach(function (c) {
        h += '<div class="card concept"><div class="ch"><b>' + esc(c.name) + "</b>" + (c.term ? '<span class="term">' + esc(c.term) + "</span>" : "") + "</div><p>" + esc(c.desc) + "</p>" + (c.ex ? '<div class="cex">' + esc(c.ex) + "</div>" : "") + "</div>";
      });
      h += "</div>";
      (K.paras || []).forEach(function (p) { h += '<p style="margin-top:14px">' + esc(p) + "</p>"; });
      if (K.rules) {
        h += '<div class="stack why" style="margin-top:14px">';
        K.rules.forEach(function (w) { h += '<div class="card"><h3>' + esc(w.h) + "</h3><p>" + esc(w.p) + "</p></div>"; });
        h += "</div>";
      }
      if (K.quote) h += "<blockquote>" + esc(K.quote) + "<cite>" + esc(K.quoteSrc) + "</cite></blockquote>";
      if (K.note) h += '<p class="note">' + esc(K.note) + "</p>";
      if (K.preview) h += '<div class="nextcard"><div class="eyebrow">' + esc(K.preview.h) + '</div><p style="margin:4px 0 0;font-size:14.5px;color:var(--ink-2)">' + esc(K.preview.p) + "</p></div>";
      h += "</section>";
    }

    // 例題
    var E = u.example;
    h += '<section class="s" id="s-example">' + sk("例題：看陷阱怎麼被抓到") + "<p>" + esc(E.lead) + '</p><div class="dlg" id="dlg"></div></section>';

    // 練習
    h += '<section class="s" id="s-practice">' + sk("練習：換你回答") + "<p>每題選一個回應，答完看解說。第一次的答案會記錄下來。</p>" + '<div id="pr"></div></section>';

    // 小結
    var M = u.summary;
    h += '<section class="s" id="s-summary">' + sk("小結") + '<ul class="pts">';
    M.points.forEach(function (p) { h += "<li>" + esc(p) + "</li>"; });
    h += "</ul>" + (M.next ? '<a class="nextcard" style="display:block;text-decoration:none" href="#/u' + M.next.no + '"><div class="eyebrow">下一單元・第' + M.next.no + "單元</div><b>" + esc(M.next.title) + '</b><p style="margin:4px 0 0;font-size:14.5px;color:var(--ink-2)">' + esc(M.next.teaser) + '</p><span class="btn pri" style="margin-top:12px;min-height:40px;padding:8px 16px">開始第' + M.next.no + "單元</span></a>" :
      '<div class="nextcard"><div class="eyebrow">' + esc(M.end.h) + "</div><b>" + esc(M.end.title) + '</b><p style="margin:4px 0 0;font-size:14.5px;color:var(--ink-2)">' + esc(M.end.p) + "</p></div>") +
      '<div class="donebar" id="donebar"></div></section></main>';

    app.innerHTML = h;
    setMode(S.mode, u);
    $$(".seg button").forEach(function (b) { b.onclick = function () { setMode(b.dataset.mode, u); }; });
    renderDialogue(u);
    renderPractice(u);
    renderDone(u);
    bindScroll(u);
    $$(".jump a").forEach(function (a) {
      a.onclick = function (ev) {
        ev.preventDefault();
        var el = document.getElementById("s-" + a.dataset.sec);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
        history.replaceState(null, "", a.getAttribute("href"));
      };
    });
    if (secId && document.getElementById("s-" + secId) && secId !== "intro") {
      document.getElementById("s-" + secId).scrollIntoView();
    } else window.scrollTo(0, 0);
  }

  function setMode(m, u) {
    S.mode = m; save();
    $$(".seg button").forEach(function (b) { b.classList.toggle("on", b.dataset.mode === m); });
    // 只重繪受影響的部分
    var F = u.form, card = $("#s-form .card");
    if (F && card) card.innerHTML = line(F.example, F.plain);
    if ($("#dlg")) renderDialogue(u);
    if ($("#pr")) renderPractice(u);
  }

  function renderDialogue(u) {
    var E = u.example, st = us(u.id), box = $("#dlg"), h = "";
    var shown = Math.min(st.ex, E.turns.length);
    E.turns.forEach(function (t, i) {
      if (i > shown) return;
      h += '<div class="turn"><div class="bubble ask"><div class="who">問方</div>' + line(t.formal, t.plain) + '<div class="aside">' + esc(t.aside) + "</div></div>";
      if (i < shown) {
        h += '<div class="bubble ans"><div class="who">答方</div><div class="big">' + reply(t.reply).label + '</div><div class="why">' + esc(t.why) + "</div></div>";
      } else {
        h += '<button class="btn reveal" id="reveal">先想一想，再看答方回應</button>';
      }
      h += "</div>";
    });
    if (shown >= E.turns.length) {
      h += '<p class="note">' + esc(E.takeaway) + "</p>" +
        '<button class="btn ghost" id="exreset" style="justify-self:start">從頭再看一次</button>';
    }
    box.innerHTML = h;
    var b = $("#reveal");
    if (b) b.onclick = function () {
      st.ex = shown + 1; save(); renderDialogue(u);
      var turns = $$(".turn", box); var last = turns[turns.length - 1];
      if (last) last.scrollIntoView({ behavior: "smooth", block: "nearest" });
    };
    var r = $("#exreset");
    if (r) r.onclick = function () { st.ex = 0; save(); renderDialogue(u); };
  }

  /* 練習 */
  var retry = null; // 重做錯題時的題號清單
  function renderPractice(u) {
    var st = us(u.id), Q = u.practice, box = $("#pr");
    var order = retry || Q.map(function (_, i) { return i; });
    var pos = Math.min(st.q, order.length);
    if (pos >= order.length) return renderScore(u, box);
    var qi = order[pos], q = Q[qi];
    var prev = retry ? st.retryAns && st.retryAns[qi] : st.ans[qi];
    var h = '<div class="qmeta"><span>' + (retry ? "重做錯題 " : "第 ") + (pos + 1) + " / " + order.length + (retry ? "" : " 題") + '</span><span class="dots">';
    order.forEach(function (k, i) {
      var a = retry ? (st.retryAns || {})[k] : st.ans[k];
      var cls = a === undefined ? "" : (isRight(Q[k], a) ? "ok" : "bad");
      if (i === pos) cls += " cur";
      h += '<i class="' + cls + '"></i>';
    });
    h += '</span></div><div class="card qcard">';
    if (q.type === "reply") {
      h += '<div class="kind">這個論式，答方該怎麼回？</div>' + line(q.formal, q.plain) + '<div class="opts">';
      REPLIES.forEach(function (r) {
        var cls = "";
        if (prev !== undefined) { if (r.id === q.answer) cls = "right"; else if (r.id === prev) cls = "wrong"; }
        h += '<button class="opt ' + cls + '" data-a="' + r.id + '"' + (prev !== undefined ? " disabled" : "") + "><b>" + r.label + "</b><span>" + r.gloss + "</span>" +
          (cls === "right" ? '<span class="mk" style="color:var(--ok)">' + ICON.check + "</span>" : cls === "wrong" ? '<span class="mk" style="color:var(--bad)">' + ICON.x + "</span>" : "") + "</button>";
      });
    } else {
      h += '<div class="kind">' + esc(q.kind || "認識論式成分") + '</div><div class="formal">' + esc(q.prompt) + '</div><div class="opts">';
      optOrder(u, qi, q).forEach(function (i) {
        var o = q.options[i], cls = "";
        if (prev !== undefined) { if (i === q.answer) cls = "right"; else if (i === Number(prev)) cls = "wrong"; }
        h += '<button class="opt ' + cls + '" data-a="' + i + '"' + (prev !== undefined ? " disabled" : "") + "><b>" + esc(o) + "</b>" +
          (cls === "right" ? '<span class="mk" style="color:var(--ok)">' + ICON.check + "</span>" : cls === "wrong" ? '<span class="mk" style="color:var(--bad)">' + ICON.x + "</span>" : "") + "</button>";
      });
    }
    h += "</div>";
    if (prev !== undefined) h += feedback(q, prev);
    h += "</div>";
    h += '<div class="qnav"><button class="btn sec" id="qprev"' + (pos === 0 ? " disabled" : "") + ">上一題</button>" +
      '<button class="btn pri" id="qnext"' + (prev === undefined ? " disabled" : "") + ">" + (pos === order.length - 1 ? "看成績" : "下一題") + "</button></div>";
    box.innerHTML = h;
    $$(".opt", box).forEach(function (b) {
      b.onclick = function () {
        var a = q.type === "reply" ? b.dataset.a : Number(b.dataset.a);
        if (retry) { st.retryAns = st.retryAns || {}; st.retryAns[qi] = a; }
        else st.ans[qi] = a;
        save(); renderPractice(u); markSeen(u, "practice");
        var fb = $(".fb", box); if (fb) fb.scrollIntoView({ behavior: "smooth", block: "nearest" });
      };
    });
    $("#qprev").onclick = function () { if (st.q > 0) { st.q--; save(); renderPractice(u); } };
    $("#qnext").onclick = function () { st.q++; save(); renderPractice(u); renderDone(u); $("#s-practice").scrollIntoView({ behavior: "smooth" }); };
  }

  function feedback(q, a) {
    var ok = isRight(q, a);
    var h = '<div class="fb"><div class="verdict ' + (ok ? "ok" : "bad") + '">' + (ok ? ICON.check + "答對了" : ICON.x + "再想想") + "</div>";
    if (q.type === "reply") {
      h += '<div style="font-size:14px">正確回應：<b>' + reply(q.answer).label + '</b></div><div class="check">';
      h += '<div><span class="k">因</span><span class="v ' + (q.reason.ok ? "ok" : "bad") + '">' + (q.reason.ok ? "成立" : "不成立") + "</span><span>" + esc(q.reason.text) + "</span></div>";
      var skip = !q.reason.ok;
      h += '<div><span class="k">周遍</span><span class="v ' + (skip ? "skip" : (q.pervasion.ok ? "ok" : "bad")) + '">' + (skip ? "不必問" : (q.pervasion.ok ? "周遍" : "不周遍")) + "</span><span>" + esc(q.pervasion.text) + "</span></div></div>";
    }
    h += '<p class="tip">' + esc(q.note) + "</p></div>";
    return h;
  }

  function renderScore(u, box) {
    var st = us(u.id), sc = unitScore(u);
    var wrong = u.practice.map(function (q, i) { return i; }).filter(function (i) { return !isRight(u.practice[i], st.ans[i]); });
    var h = '<div class="card score"><div class="eyebrow">' + (retry ? "錯題重做完畢" : "練習完成") + '</div><div class="big">' + sc.right + " / " + sc.total + "</div>" +
      '<p style="color:var(--muted);font-size:14px;margin:6px 0 16px">' + (sc.right === sc.total ? "全部答對。三種回應已經分得很清楚了。" : "第一次作答的成績。錯的題目可以再做一次，看解說時特別留意「因」和「周遍」哪一關沒過。") + "</p>" +
      '<div class="stack">' + (wrong.length ? '<button class="btn pri block" id="rwrong">重做錯題（' + wrong.length + " 題）</button>" : "") +
      '<button class="btn sec block" id="rall">全部重新作答</button></div></div>';
    box.innerHTML = h;
    var w = $("#rwrong");
    if (w) w.onclick = function () { retry = wrong; st.q = 0; st.retryAns = {}; save(); renderPractice(u); };
    $("#rall").onclick = function () {
      if (!confirm("清除這個單元的練習紀錄，重新作答？")) return;
      retry = null; st.ans = {}; st.q = 0; st.retryAns = {}; st.done = false; save(); renderPractice(u); renderDone(u);
    };
    if (retry) { retry = null; st.q = u.practice.length; save(); }
  }

  function renderDone(u) {
    var st = us(u.id), box = $("#donebar"); if (!box) return;
    var allQ = Object.keys(st.ans).length >= u.practice.length;
    if (st.done) box.innerHTML = '<button class="btn sec block" disabled>' + ICON.check + "本單元已完成</button>";
    else if (allQ) {
      box.innerHTML = '<button class="btn pri block" id="finish">完成本單元</button>';
      $("#finish").onclick = function () {
        u.sections.forEach(function (s) { st.seen[s.id] = true; });
        st.done = true; save(); renderDone(u); refreshJump(u); toast("第" + u.no + "單元完成");
      };
    } else box.innerHTML = '<button class="btn ghost block" id="gopr">還有練習沒做完</button>';
    var g = $("#gopr"); if (g) g.onclick = function () { $("#s-practice").scrollIntoView({ behavior: "smooth" }); };
  }

  /* 捲動：更新跳轉列、記錄看過的段落與上次位置 */
  function markSeen(u, id) {
    var st = us(u.id);
    if (!st.seen[id]) { st.seen[id] = true; save(); }
    refreshJump(u);
  }
  function refreshJump(u) {
    var st = us(u.id);
    $$(".jump a").forEach(function (a) { a.classList.toggle("seen", !!st.seen[a.dataset.sec]); });
  }
  function bindScroll(u) {
    var secs = u.sections.map(function (s) { return document.getElementById("s-" + s.id); });
    var bar = $(".uprog i"), jump = $(".jump"), current = null;
    function onScroll() {
      var y = window.scrollY + 130, act = secs[0];
      secs.forEach(function (el) { if (el && el.offsetTop <= y) act = el; });
      if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4) act = secs[secs.length - 1];
      var id = act.id.slice(2);
      if (id !== current) {
        current = id;
        $$(".jump a").forEach(function (a) { a.classList.toggle("on", a.dataset.sec === id); });
        var on = $(".jump a.on");
        if (on) jump.scrollTo({ left: on.offsetLeft - 12, behavior: "smooth" });
        S.last = { unit: u.id, section: id }; save();
      }
      var max = document.body.scrollHeight - window.innerHeight;
      bar.style.width = (max > 0 ? Math.min(100, window.scrollY / max * 100) : 100) + "%";
    }
    window.onscroll = onScroll; onScroll();
    // 段落看過：段落底部進入畫面才算
    observer = new IntersectionObserver(function (ents) {
      ents.forEach(function (e) {
        var t = e.target, id = t.dataset.end;
        if (id === "practice") return;
        clearTimeout(t._h);
        // 段落結尾停在畫面上 0.8 秒才算看過（跳轉時一閃而過的不算）
        if (e.isIntersecting) t._h = setTimeout(function () { markSeen(u, id); }, 800);
      });
    }, { rootMargin: "0px" });
    secs.forEach(function (el, i) {
      var m = document.createElement("div"); m.dataset.end = u.sections[i].id; m.style.height = "1px";
      el.appendChild(m); observer.observe(m);
    });
  }

  /* ---------- 詞典 ---------- */
  function renderGlossary() {
    app.innerHTML = '<header class="hero" style="padding-bottom:0"><div class="eyebrow">小詞典</div><h1>攝類學名詞</h1><p>本 App 用到的因明用語，依學習順序排列。</p></header>' +
      '<div class="search"><input type="search" id="q" placeholder="搜尋名詞或解釋" aria-label="搜尋名詞"></div><ul class="gl" id="gl"></ul>';
    function draw(k) {
      var list = GLOSS.filter(function (g) { return !k || g.t.indexOf(k) >= 0 || g.d.indexOf(k) >= 0 || (g.w && g.w.indexOf(k) >= 0); });
      $("#gl").innerHTML = list.length ? list.map(function (g) {
        return "<li><b>" + esc(g.t) + "</b>" + (g.w ? '<span class="w">' + esc(g.w) + "</span>" : "") + "<p>" + esc(g.d) + "</p></li>";
      }).join("") : '<li class="empty">找不到「' + esc(k) + "」</li>";
    }
    draw("");
    $("#q").oninput = function (e) { draw(e.target.value.trim()); };
  }

  /* ---------- 進度頁 ---------- */
  function renderProgress() {
    var done = 0, right = 0, ans = 0;
    UNITS.forEach(function (u) {
      if (!u.ready) return;
      var st = us(u.id), sc = unitScore(u);
      if (st.done) done++; right += sc.right; ans += sc.done;
    });
    var h = '<header class="hero"><div class="eyebrow">我的進度</div><h1>學習紀錄</h1><p>進度只存在這台裝置的瀏覽器裡，不會上傳。</p></header>' +
      '<div class="stat"><div><b>' + done + "</b><span>完成單元</span></div><div><b>" + ans + "</b><span>作答題數</span></div><div><b>" + (ans ? Math.round(right / ans * 100) : 0) + "%</b><span>答對率</span></div></div>" +
      '<div class="h2">各單元</div><div class="prow">';
    UNITS.forEach(function (u) {
      var sc = u.ready ? unitScore(u) : null;
      h += '<div class="card">' + ring(unitPct(u), 44) + '<div class="f"><b>第' + u.no + "單元・" + esc(u.title) + "</b><br><small>" +
        (u.ready ? "練習 " + sc.done + "/" + sc.total + "，答對 " + sc.right : "製作中") + "</small></div></div>";
    });
    h += '</div><div class="danger"><button class="btn ghost block" id="wipe">清除所有學習紀錄</button></div>';
    app.innerHTML = h;
    $("#wipe").onclick = function () {
      if (!confirm("確定清除所有單元的閱讀與作答紀錄？清除後無法復原。")) return;
      S = { units: {}, mode: S.mode, last: null }; save(); renderProgress(); toast("紀錄已清除");
    };
  }

  route();
})();
