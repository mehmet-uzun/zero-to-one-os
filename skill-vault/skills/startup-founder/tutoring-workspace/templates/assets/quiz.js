/* Reusable multiple-choice widget: copy to <workspace>/assets/quiz.js.
 *
 * Markup (one block per question; options written in any order, the script shuffles them):
 *
 * <section class="quiz-item" data-correct="b">
 *   <p class="prompt">Question text</p>
 *   <ul class="options">
 *     <li><button class="option" data-key="a">Option of equal length</button></li>
 *     <li><button class="option" data-key="b">Option of equal length</button></li>
 *     <li><button class="option" data-key="c">Option of equal length</button></li>
 *   </ul>
 *   <p class="feedback" hidden data-ok="Why the right answer is right." data-bad="What to reconsider."></p>
 * </section>
 * <p class="quiz-score" aria-live="polite"></p>
 *
 * Behaviour: immediate feedback, the first answer counts for the score, a wrong choice can be
 * retried so the learner still ends on the right answer. No network, no storage.
 */
(function () {
  "use strict";

  function shuffle(list) {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }

  function updateScore(items) {
    const score = document.querySelector(".quiz-score");
    if (!score) return;
    const answered = items.filter((it) => it.dataset.first);
    const right = answered.filter((it) => it.dataset.first === "right").length;
    score.textContent = answered.length
      ? `First-try score: ${right} of ${answered.length} answered (${items.length} questions).`
      : "";
  }

  function setup(item, items) {
    const correct = item.dataset.correct;
    const optionsList = item.querySelector(".options");
    const feedback = item.querySelector(".feedback");
    if (!correct || !optionsList) return;

    shuffle(Array.from(optionsList.children)).forEach((li) => optionsList.appendChild(li));

    optionsList.addEventListener("click", (event) => {
      const button = event.target.closest("button.option");
      if (!button || button.disabled) return;
      const isRight = button.dataset.key === correct;
      if (!item.dataset.first) item.dataset.first = isRight ? "right" : "wrong";
      button.classList.add(isRight ? "correct" : "wrong");
      button.setAttribute("aria-pressed", "true");
      if (feedback) {
        feedback.hidden = false;
        feedback.textContent = isRight
          ? "Correct. " + (feedback.dataset.ok || "")
          : "Not quite. " + (feedback.dataset.bad || "Try another option.");
      }
      if (isRight) {
        optionsList.querySelectorAll("button.option").forEach((b) => { b.disabled = true; });
      } else {
        button.disabled = true;
      }
      updateScore(items);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    const items = Array.from(document.querySelectorAll(".quiz-item"));
    items.forEach((item) => setup(item, items));
  });
})();
