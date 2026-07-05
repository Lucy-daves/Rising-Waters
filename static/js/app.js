// Rising Waters — shared front-end behavior

document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar toggle
  const toggleBtn = document.getElementById("rw-sidebar-toggle");
  const sidebar = document.getElementById("rw-sidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // Prediction form loading overlay
  const predictForm = document.getElementById("rw-predict-form");
  const overlay = document.getElementById("rw-loading-overlay");
  if (predictForm && overlay) {
    predictForm.addEventListener("submit", () => {
      overlay.classList.add("show");
    });
  }

  // Animated count-up for stat cards
  document.querySelectorAll(".rw-count-up").forEach((el) => {
    const target = parseFloat(el.dataset.target || el.textContent);
    const isDecimal = !Number.isInteger(target);
    let current = 0;
    const step = target / 30;
    const tick = () => {
      current += step;
      if (current >= target) {
        el.textContent = isDecimal ? target.toFixed(1) : Math.round(target);
        return;
      }
      el.textContent = isDecimal ? current.toFixed(1) : Math.round(current);
      requestAnimationFrame(tick);
    };
    tick();
  });
});
