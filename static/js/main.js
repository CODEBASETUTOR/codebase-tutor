/**
 * Shared frontend interactions for CodeBase Tutor:
 * - Mobile navbar drawer
 * - Live navbar search dropdown
 * - Lesson completion toggle
 * - Tutorial inline practice questions
 * - Auth form validation helpers
 */

(function () {
  "use strict";

  window.showToast = function (message) {
    const toast = document.getElementById("toast");
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(window.__toastTimer);
    window.__toastTimer = setTimeout(() => {
      toast.classList.remove("show");
    }, 3000);
  };

  // Mobile navigation drawer
  const navToggle = document.getElementById("navToggle");
  const navCollapse = document.getElementById("navCollapse");
  if (navToggle && navCollapse) {
    // Clear inline display when resizing across mobile/desktop
    const syncNavDisplay = () => {
      if (window.innerWidth > 900) {
        navCollapse.style.display = "flex";
        navCollapse.classList.remove("open");
      } else if (!navCollapse.classList.contains("open")) {
        navCollapse.style.display = "";
      }
    };
    syncNavDisplay();
    window.addEventListener("resize", syncNavDisplay);

    navToggle.addEventListener("click", () => {
      const isOpen = navCollapse.classList.toggle("open");
      navCollapse.style.display = isOpen ? "flex" : "";
      navToggle.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // Live navbar search dropdown
  const searchInput = document.getElementById("globalSearchInput");
  const searchDropdown = document.getElementById("searchDropdown");
  if (searchInput && searchDropdown) {
    let searchTimer = null;
    searchInput.addEventListener("input", () => {
      const query = searchInput.value.trim();
      clearTimeout(searchTimer);
      if (query.length < 2) {
        searchDropdown.classList.remove("open");
        searchDropdown.innerHTML = "";
        return;
      }

      searchTimer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
          const data = await res.json();
          if (!data.items || data.items.length === 0) {
            searchDropdown.innerHTML =
              '<div style="padding:0.65rem 0.75rem;color:#94a3b8;font-size:0.85rem;">No matches. Press Enter for full search.</div>';
          } else {
            searchDropdown.innerHTML = data.items
              .map(
                (item) => `
                  <a href="${item.url}" class="search-dropdown-item">
                    <span style="font-weight:600;color:#f8fafc;">${escapeHtml(item.title)}</span>
                    <span class="badge badge-intermediate">${escapeHtml(item.type)}</span>
                  </a>
                `
              )
              .join("");
          }
          searchDropdown.classList.add("open");
        } catch (_err) {
          searchDropdown.classList.remove("open");
        }
      }, 220);
    });

    document.addEventListener("click", (evt) => {
      if (!searchInput.contains(evt.target) && !searchDropdown.contains(evt.target)) {
        searchDropdown.classList.remove("open");
      }
    });
  }

  // Lesson completion toggle button
  const toggleBtn = document.getElementById("toggleCompleteBtn");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", async () => {
      const isAuth = toggleBtn.dataset.authenticated === "true";
      if (!isAuth) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        return;
      }

      const lessonId = toggleBtn.dataset.lessonId;
      toggleBtn.disabled = true;
      try {
        const res = await fetch(`/api/lessons/${lessonId}/toggle`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
        });
        const data = await res.json();
        if (!res.ok || !data.ok) {
          window.showToast(data.error || "Could not update progress.");
          return;
        }

        if (data.completed) {
          toggleBtn.className = "btn btn-success";
          toggleBtn.textContent = "✓ Completed";
          window.showToast("Lesson marked complete! Progress saved.");
        } else {
          toggleBtn.className = "btn btn-primary";
          toggleBtn.textContent = "Mark as Completed";
          window.showToast("Lesson marked incomplete.");
        }

        // Update sidebar progress & lesson dot
        const label = document.getElementById("courseProgressLabel");
        const pct = document.getElementById("courseProgressPct");
        const bar = document.getElementById("courseProgressBar");
        if (label) label.textContent = `${data.completed_count}/${data.total_lessons} Lessons Done`;
        if (pct) pct.textContent = `${data.progress_pct}%`;
        if (bar) bar.style.width = `${data.progress_pct}%`;

        const navItem = document.querySelector(`[data-lesson-nav="${lessonId}"]`);
        if (navItem) {
          navItem.classList.toggle("done", data.completed);
          const dot = navItem.querySelector(".lesson-status-dot");
          if (dot) {
            if (data.completed) {
              dot.dataset.origIndex = dot.dataset.origIndex || dot.textContent.trim();
              dot.textContent = "✓";
            } else if (dot.dataset.origIndex) {
              dot.textContent = dot.dataset.origIndex;
            }
          }
        }
      } catch (_err) {
        window.showToast("Network error while saving progress.");
      } finally {
        toggleBtn.disabled = false;
      }
    });
  }

  // Tutorial inline practice questions
  const practiceBlocks = document.querySelectorAll("[data-practice-question]");
  practiceBlocks.forEach((block) => {
    const answerIdx = Number(block.dataset.answer);
    const feedback = block.querySelector(".practice-feedback");
    const buttons = block.querySelectorAll(".practice-opt-btn");

    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const chosen = Number(btn.dataset.optIndex);
        buttons.forEach((b) => {
          b.classList.remove("correct", "incorrect");
        });

        const explanation = feedback ? feedback.dataset.explanation : "";
        if (chosen === answerIdx) {
          btn.classList.add("correct");
          if (feedback) {
            feedback.style.display = "block";
            feedback.style.color = "#6ee7b7";
            feedback.textContent = `✓ Correct! ${explanation}`;
          }
        } else {
          btn.classList.add("incorrect");
          if (feedback) {
            feedback.style.display = "block";
            feedback.style.color = "#fda4af";
            feedback.textContent = `✗ Not quite. ${explanation}`;
          }
        }
      });
    });
  });

  // Login Demo Account quick-fill
  const fillDemoBtn = document.getElementById("fillDemoBtn");
  if (fillDemoBtn) {
    fillDemoBtn.addEventListener("click", () => {
      const emailInput = document.getElementById("loginEmail");
      const pwInput = document.getElementById("loginPassword");
      if (emailInput) emailInput.value = "student@codebasetutor.edu";
      if (pwInput) pwInput.value = "Tutor1234";
      window.showToast("Demo student credentials filled! Click Sign In.");
    });
  }

  // Registration & Reset Password client-side password match validation
  function attachPasswordValidation(formId, pwId, confirmId) {
    const form = document.getElementById(formId);
    if (!form) return;
    form.addEventListener("submit", (e) => {
      const pw = document.getElementById(pwId)?.value || "";
      const confirmPw = document.getElementById(confirmId)?.value || "";
      const hasLetter = /[A-Za-z]/.test(pw);
      const hasDigit = /\d/.test(pw);

      if (pw.length < 8 || !hasLetter || !hasDigit) {
        e.preventDefault();
        window.showToast("Password must be 8+ chars with letters and numbers.");
        return;
      }
      if (pw !== confirmPw) {
        e.preventDefault();
        window.showToast("Passwords do not match.");
      }
    });
  }

  attachPasswordValidation("registerForm", "regPassword", "confirmPassword");
  attachPasswordValidation("forgotPasswordForm", "forgotNewPassword", "forgotConfirmPassword");
  attachPasswordValidation("resetPasswordForm", "newResetPassword", "confirmResetPassword");

  // Copy admin-generated password reset URL
  const copyResetBtn = document.getElementById("copyResetUrlBtn");
  const resetUrlInput = document.getElementById("generatedResetUrlInput");
  if (copyResetBtn && resetUrlInput) {
    copyResetBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(resetUrlInput.value);
        window.showToast("Reset link copied to clipboard!");
      } catch (_err) {
        resetUrlInput.select();
        document.execCommand("copy");
        window.showToast("Reset link copied!");
      }
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
})();
