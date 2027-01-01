"""Build only the local 《大智度論》 sample. Run with Python 3."""

import argparse
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SOURCE_URL = "https://cbetaonline.dila.edu.tw/zh/T1509_001"
GUIDE_URL = "https://ruyi99.org/study-group/perfection-of-wisdom/juan001/"


def import_originals(xml_path, lessons):
    xml = re.sub(r"<!--.*?-->", "", xml_path.read_text(encoding="utf-8"), flags=re.S)
    originals = []
    for lesson in lessons:
        if "transcript" in lesson:
            originals.append("\n".join(lesson["transcript"]))
            continue
        ranges = lesson["excerpts"] if "excerpts" in lesson else [[lesson["range"]]]
        paragraphs = []
        for paragraph in ranges:
            parts = []
            for start, end, first, last in paragraph:
                pattern = rf'<lb n="{start}" ed="T"/>'
                if start != end:
                    pattern += rf'.*?<lb n="{end}" ed="T"/>'
                excerpt = re.search(pattern + r".*?(?=<lb )", xml, flags=re.S).group(0)
                excerpt = re.sub(r"<[^>]+>|\s+", "", excerpt)
                left = excerpt.index(first)
                right = excerpt.rindex(last, left) + len(last)
                parts.append(excerpt[left:right])
            paragraphs.append("……".join(parts))
        originals.append("\n".join(paragraphs))
    (DATA / "originals.json").write_text(
        json.dumps(originals, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def page(title, base, content, current="", score_key=""):
    markup = f"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#6d3026">
  <title>{escape(title)}｜《大智度論》每日一課</title>
  <link rel="icon" href="/assets/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="/assets/favicon-32.png" sizes="32x32">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <link rel="stylesheet" href="{base}lesson.css">
  <script src="{base}lesson.js" defer></script>
</head>
<body data-lesson="{current}" data-score-key="{score_key}">
  <header class="top"><div class="wrap bar">
    <a href="{base}">如意精舍 · 《大智度論》每日一課</a>
  </div></header>
  <div class="reading-tools"><div class="wrap sizes" role="group" aria-label="調整字級">
    <button id="smaller" type="button" aria-label="縮小文字">A −</button>
    <button id="larger" type="button" aria-label="放大文字">A +</button>
  </div></div>
  <main class="wrap">
    {content}
  </main>
  <footer class="wrap"><a href="{GUIDE_URL}">《大智度論》卷一導讀</a></footer>
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in markup.splitlines()) + "\n"


def lesson_page(lessons, lesson, no, original):
    item = f"{no:03}"
    section = "".join(
        f"<h3>{escape(heading)}</h3><p>{escape(body)}</p>"
        for heading, body in lesson["sections"]
    )
    paragraphs = "".join(f"<p>{escape(part)}</p>" for part in original.splitlines())
    plain = "".join(f"<p>{escape(part)}</p>" for part in lesson["plain"])
    lesson_sections = f"""
    <section class="panel original" id="original">
      <h2>原文</h2>
      <p class="source"><a href="{SOURCE_URL}">《大智度論》卷一 · {escape(lesson["source"])}</a></p>
      {('<p class="hint">原文依課程主題節錄，「……」表示中間有省略。</p>' if "excerpts" in lesson else "")}
      <blockquote>{paragraphs}</blockquote>
    </section>
    <section class="panel" id="plain"><h2>白話</h2>{plain}</section>
    <section class="panel" id="guide"><h2>導讀</h2>{section}</section>
    """
    jumps = '<a href="#original">原文</a><a href="#plain">白話</a><a href="#guide">導讀</a>'
    if "topics" in lesson:
        lesson_sections = ""
        jumps = ""
        for index, topic in enumerate(lesson["topics"], 1):
            anchor = f"topic-{index}"
            heading = escape(topic["title"])
            start, end = topic["paragraphs"]
            excerpt = "".join(f"<p>{escape(part)}</p>" for part in original.splitlines()[start:end])
            translation = "".join(f"<p>{escape(part)}</p>" for part in lesson["plain"][start:end])
            notes = "".join(f"<p>{escape(part)}</p>" for part in topic["guide"])
            if "time_examples" in topic:
                rows = "".join(
                    f'<tr><th scope="row">{escape(period)}</th><td>{escape(example)}</td></tr>'
                    for period, example in topic["time_examples"]
                )
                notes = (
                    '<table class="reading-table"><caption>原文的三世對照</caption>'
                    '<thead><tr><th scope="col">時間</th><th scope="col">譬喻</th></tr></thead>'
                    f'<tbody>{rows}</tbody></table>{notes}'
                )
            jumps += f'<a href="#{anchor}">{heading}</a>'
            lesson_sections += f"""
    <section class="panel" id="{anchor}">
      <h2>{heading}</h2>
      <h3>原文</h3>
      <p class="source"><a href="{SOURCE_URL}">《大智度論》卷一 · {escape(topic["source"])}</a></p>
      <blockquote>{excerpt}</blockquote>
      <h3>白話</h3>
      {translation}
      <h3>導讀</h3>
      {notes}
    </section>
    """
    glossary = "".join(
        f"<dt>{escape(term)}</dt><dd>{escape(definition)}</dd>"
        for term, definition in lesson["glossary"]
    )
    questions = []
    for qno, (prompt, options, answer, why) in enumerate(lesson["quiz"], 1):
        buttons = "".join(
            f'<button type="button"><span>{letter}.</span> {escape(option)}</button>'
            for letter, option in zip("ABCD", options)
        )
        questions.append(f"""
        <fieldset data-answer="{answer}">
          <legend>{qno}. {escape(prompt)}</legend>
          <div class="options">{buttons}</div>
          <p class="feedback" aria-live="polite" hidden><strong></strong> {escape(why)}</p>
        </fieldset>""")
    prev = f'<a href="../day{no - 1:03}/">← 上一課</a>' if no > 1 else ""
    follow = f'<a href="../day{no + 1:03}/">下一課 →</a>' if no < len(lessons) else ""
    return page(lesson["title"], "../", f"""
    <p class="eyebrow">{escape(lesson.get("unit", "卷一"))} · 第 {no} 課</p>
    <h1>{escape(lesson["title"])}</h1>
    <p class="lead">{escape(lesson["summary"])}</p>
    {f'<p class="hint">{escape(lesson["intro"])}</p>' if "intro" in lesson else ""}
    <nav class="jumps" aria-label="本課段落">
      {jumps}<a href="#glossary">名相</a><a href="#quiz">五題小考</a>
    </nav>
    {lesson_sections}
    <section class="panel" id="glossary" aria-labelledby="glossary-title">
      <h2 id="glossary-title">名相</h2>
      <dl>{glossary}</dl>
    </section>
    <aside class="panel"><h2>想一想</h2><p>{escape(lesson["reflect"])}</p></aside>
    <section class="panel" id="quiz">
      <h2>五題小考</h2>
      <p>每題選一個答案。作答後會顯示對錯與解析。</p>
      {"".join(questions)}
      <p id="result" class="result" role="status" tabindex="-1" hidden></p>
      <button type="button" id="retry" hidden>再做一次</button>
    </section>
    <nav class="lesson-nav" aria-label="課程導覽">{prev}<a href="../">回目錄</a>{follow}</nav>
    """, item, lesson.get("score_key", item))


def contents(lessons):
    entries = "".join(
        f'<li><a data-day="{no:03}" data-score-key="{lesson.get("score_key", f"{no:03}")}" '
        f'href="day{no:03}/"><span class="day">第 {no} 課</span>'
        f'<strong>{escape(lesson["title"])}</strong><span>{escape(lesson["summary"])}</span>'
        '<span class="done" hidden>已完成</span></a></li>'
        for no, lesson in enumerate(lessons, 1)
    )
    return page("課程目錄", "./", f"""
    <p class="eyebrow">卷一 · 中文試讀</p>
    <h1>《大智度論》每日一課</h1>
    <p class="lead">每課選讀卷一原文，搭配白話、導讀與五題小考。</p>
    <section class="progress" aria-labelledby="progress-title">
      <h2 id="progress-title">我的進度</h2>
      <p id="progress-text">已完成 0／{len(lessons)} 課 · 累計答對 0 題</p>
      <a class="primary" id="continue" href="day001/">開始第 1 課</a>
      <p class="hint">進度與各課最高答對題數記在這個瀏覽器，不用登入。</p>
    </section>
    <h2>課程目錄</h2>
    <ol class="catalog">{entries}</ol>
    """)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-xml", type=Path)
    args = parser.parse_args()
    lessons = json.loads((DATA / "lessons.json").read_text(encoding="utf-8"))
    if args.source_xml:
        import_originals(args.source_xml, lessons)
    originals = json.loads((DATA / "originals.json").read_text(encoding="utf-8"))
    if len(originals) != len(lessons):
        raise ValueError("課數與原文段數不同")
    for no, (lesson, original) in enumerate(zip(lessons, originals), 1):
        if "transcript" in lesson:
            if original.splitlines() != lesson["transcript"]:
                raise ValueError(f"第 {no} 課原文與選文不符")
            first, last = lesson["transcript"][0], lesson["transcript"][-1]
        elif "excerpts" in lesson:
            first = lesson["excerpts"][0][0][2]
            last = lesson["excerpts"][-1][-1][3]
        else:
            _, _, first, last = lesson["range"]
        quiz = lesson["quiz"]
        if not original.startswith(first) or not original.endswith(last):
            raise ValueError(f"第 {no} 課原文範圍不符")
        plain = lesson.get("plain")
        if not isinstance(plain, list) or len(plain) != len(original.splitlines()) or not all(
            isinstance(part, str) and part.strip() for part in plain
        ):
            raise ValueError(f"第 {no} 課須依原文段落逐段提供白話")
        if len(quiz) != 5 or any(len(opts) != 4 or not 0 <= ans < 4 for _, opts, ans, _ in quiz):
            raise ValueError(f"第 {no} 課小考格式有誤")
        directory = ROOT / f"day{no:03}"
        directory.mkdir(exist_ok=True)
        (directory / "index.html").write_text(
            lesson_page(lessons, lesson, no, original), encoding="utf-8"
        )
    (ROOT / "index.html").write_text(contents(lessons), encoding="utf-8")


if __name__ == "__main__":
    main()
