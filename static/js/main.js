/**
 * static/js/main.js — AttendWise client-side enhancements
 * Demonstrates: Basic JavaScript for UX improvements
 */

document.addEventListener("DOMContentLoaded", () => {
  // ── File upload display ────────────────────────────────
  const fileInput = document.getElementById("attendance_file");
  const fileDisplay = document.getElementById("file-name-display");

  if (fileInput && fileDisplay) {
    fileInput.addEventListener("change", () => {
      const name = fileInput.files[0]?.name ?? "No file chosen";
      fileDisplay.textContent = "📎 " + name;
    });
  }

  // ── Flash auto-dismiss ─────────────────────────────────
  document.querySelectorAll(".flash").forEach((el) => {
    setTimeout(() => {
      el.style.transition = "opacity 0.5s";
      el.style.opacity = "0";
      setTimeout(() => el.remove(), 500);
    }, 4500);
  });

  // ── Animate health ring on load ────────────────────────
  const fg = document.querySelector(".progress-ring circle.fg");
  if (fg) {
    const finalOffset = fg.getAttribute("stroke-dashoffset");
    fg.style.strokeDashoffset = "377";
    requestAnimationFrame(() => {
      fg.style.transition = "stroke-dashoffset 1.2s cubic-bezier(.4,0,.2,1)";
      fg.style.strokeDashoffset = finalOffset;
    });
  }

  // ── Highlight active nav link ──────────────────────────
  const path = window.location.pathname;
  document.querySelectorAll(".nav-links a").forEach((link) => {
    if (link.getAttribute("href") === path) {
      link.classList.add("active");
    }
  });

  // ── Radio toggle visual (radio-box) ───────────────────
  document
    .querySelectorAll(".radio-option input[type=radio]")
    .forEach((radio) => {
      radio.addEventListener("change", () => {
        const group = document.querySelectorAll(`input[name="${radio.name}"]`);
        group.forEach((r) =>
          r.nextElementSibling?.classList.remove("active-radio"),
        );
        radio.nextElementSibling?.classList.add("active-radio");
      });
    });
});
