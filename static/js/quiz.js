/**
 * Interactive Quiz Engine for CodeBase Tutor:
 * Submits selected answers to /api/quizzes/<slug>/submit, displays feedback & score,
 * and allows retrying the quiz cleanly.
 */

(function () {
  "use strict";

  const quizForm = document.getElementById("quizForm");
  if (!quizForm) return;

  const slug = quizForm.dataset.quizSlug;
  const submitBtn = document.getElementById("submitQuizBtn");
  const resetFormBtn = document.getElementById("resetQuizFormBtn");
  const retryBtn = document.getElementById("retryQuizBtn");
  const resultBanner = document.getElementById("quizResultBanner");
  const resultStatus = document.getElementById("quizResultStatus");
  const scoreHeadline = document.getElementById("quizScoreHeadline");
  const scoreSubtext = document.getElementById("quizScoreSubtext");

  quizForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const cards = quizForm.querySelectorAll(".quiz-question-card");
    const answers = {};
    cards.forEach((card) => {
      const idx = card.dataset.questionIndex;
      const checked = card.querySelector(`input[name="q_${idx}"]:checked`);
      if (checked) {
        answers[idx] = Number(checked.value);
      }
    });

    submitBtn.disabled = true;
    submitBtn.textContent = "Grading...";

    try {
      const res = await fetch(`/api/quizzes/${encodeURIComponent(slug)}/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        window.showToast(data.error || "Could not grade quiz.");
        return;
      }

      // Highlight per-question feedback
      data.results.forEach((item) => {
        const card = quizForm.querySelector(`[data-question-index="${item.index}"]`);
        if (!card) return;

        const options = card.querySelectorAll(".quiz-option");
        options.forEach((opt) => {
          opt.classList.remove("correct", "incorrect");
          const optIdx = Number(opt.dataset.optionIndex);
          if (optIdx === item.correct_index) {
            opt.classList.add("correct");
          } else if (item.selected_index !== null && optIdx === item.selected_index && !item.is_correct) {
            opt.classList.add("incorrect");
          }
        });

        const expBox = card.querySelector(".quiz-explanation");
        if (expBox) {
          expBox.style.display = "block";
          expBox.style.background = item.is_correct
            ? "rgba(16, 185, 129, 0.14)"
            : "rgba(244, 63, 94, 0.14)";
          expBox.style.color = item.is_correct ? "#a7f3d0" : "#fecdd3";
          expBox.textContent = (item.is_correct ? "✓ Correct: " : "✗ Incorrect: ") + item.explanation;
        }
      });

      resultBanner.style.display = "block";
      resultStatus.className = data.passed ? "badge badge-live" : "badge badge-simulated";
      resultStatus.textContent = data.passed ? "Passed!" : "Keep Practicing";
      scoreHeadline.textContent = `Your Score: ${data.score} / ${data.total} (${data.percentage}%)`;
      scoreSubtext.textContent = data.saved
        ? "Score saved to your student dashboard and learning streak updated."
        : "Sign in to save future quiz scores to your dashboard.";

      resultBanner.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (_err) {
      window.showToast("Network error submitting quiz.");
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Submit Quiz & View Score";
    }
  });

  function resetQuizState() {
    quizForm.reset();
    quizForm.querySelectorAll(".quiz-option").forEach((el) => {
      el.classList.remove("correct", "incorrect");
    });
    quizForm.querySelectorAll(".quiz-explanation").forEach((el) => {
      el.style.display = "none";
      el.textContent = "";
    });
    resultBanner.style.display = "none";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  if (resetFormBtn) resetFormBtn.addEventListener("click", resetQuizState);
  if (retryBtn) retryBtn.addEventListener("click", resetQuizState);
})();
