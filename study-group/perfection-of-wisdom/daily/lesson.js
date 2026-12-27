"use strict";

const storagePrefix = "dzd-";
const sessionValues = new Map();

function read(key) {
  try {
    return localStorage.getItem(storagePrefix + key) ?? sessionValues.get(key);
  } catch {
    return sessionValues.get(key);
  }
}

function write(key, value) {
  sessionValues.set(key, String(value));
  try {
    localStorage.setItem(storagePrefix + key, String(value));
  } catch {
    // The lesson stays usable if storage is unavailable.
  }
}

function updateTextSize(size) {
  const boundedSize = Math.min(160, Math.max(100, size));
  document.documentElement.style.fontSize = boundedSize + "%";
  write("text-size", boundedSize);
}

function restoreTextSize() {
  updateTextSize(Number(read("text-size")) || 112.5);
}

restoreTextSize();
window.addEventListener("pageshow", restoreTextSize);
document.querySelector("#smaller").addEventListener("click", () => {
  updateTextSize(Number(read("text-size")) - 12.5);
});
document.querySelector("#larger").addEventListener("click", () => {
  updateTextSize(Number(read("text-size")) + 12.5);
});

const current = document.body.dataset.lesson;
const progress = document.querySelector("#progress-text");

function displayProgress() {
  const lessons = Array.from(document.querySelectorAll("[data-day]"));
  let completed = 0;
  let total = 0;
  const unfinished = lessons.filter((entry) => {
    const score = read("score-" + entry.dataset.scoreKey);
    const done = score != null;
    entry.querySelector(".done").hidden = !done;
    if (done) {
      completed += 1;
      total += Number(score);
    }
    return !done;
  });
  const last = read("last");
  const next = unfinished.find((entry) => entry.dataset.day === last)
    ?? unfinished.find((entry) => !last || entry.dataset.day > last)
    ?? unfinished[0];
  const button = document.querySelector("#continue");
  progress.textContent = "已完成 " + completed + "／" + lessons.length + " 課 · 累計答對 " + total + " 題";
  button.hidden = !next;
  if (next) {
    button.href = next.href;
    button.textContent = last ? "接著讀第 " + Number(next.dataset.day) + " 課" : "開始第 1 課";
  } else {
    progress.textContent += " · 已完成全部樣張";
  }
}

function setupQuiz() {
  write("last", current);
  const questions = Array.from(document.querySelectorAll("#quiz fieldset"));
  const result = document.querySelector("#result");
  const retry = document.querySelector("#retry");
  let answered = 0;
  let score = 0;

  for (const question of questions) {
    const options = Array.from(question.querySelectorAll("button"));
    const explanation = question.querySelector(".feedback");
    const answer = Number(question.dataset.answer);

    options.forEach((option, index) => {
      option.addEventListener("click", () => {
        answered += 1;
        const isCorrect = index === answer;
        if (isCorrect) {
          score += 1;
        } else {
          option.classList.add("incorrect");
        }
        options[answer].classList.add("correct");
        explanation.querySelector("strong").textContent = isCorrect ? "答對了。" : "答錯了。";
        explanation.hidden = false;
        options.forEach((choice) => { choice.disabled = true; });
        const nextQuestion = questions.find((item) => !item.querySelector("button").disabled);
        if (nextQuestion) {
          // Keep the explanation in view. The next keyboard action moves to the next available option.
          explanation.tabIndex = -1;
          explanation.focus({ preventScroll: true });
          return;
        }

        const key = "score-" + document.body.dataset.scoreKey;
        write(key, Math.max(score, Number(read(key) ?? 0)));
        result.textContent = "本次答對 " + score + "／" + answered + " 題。這一課已完成。";
        result.hidden = false;
        retry.hidden = false;
        explanation.tabIndex = -1;
        explanation.focus({ preventScroll: true });
      });
    });
  }

  retry.addEventListener("click", () => {
    answered = 0;
    score = 0;
    for (const question of questions) {
      question.querySelector(".feedback").hidden = true;
      for (const option of question.querySelectorAll("button")) {
        option.disabled = false;
        option.classList.remove("correct", "incorrect");
      }
    }
    result.hidden = true;
    retry.hidden = true;
    questions[0].querySelector("button").focus();
  });
}

if (current) {
  setupQuiz();
} else if (progress) {
  displayProgress();
  window.addEventListener("pageshow", displayProgress);
}
