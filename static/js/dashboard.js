/**
 * Zero-dependency HiDPI Canvas charts for the CodeBase Tutor Student Dashboard.
 */

(function () {
  "use strict";

  const weeklyCanvas = document.getElementById("weeklyActivityChart");
  const progressCanvas = document.getElementById("courseProgressChart");
  if (!weeklyCanvas && !progressCanvas) return;

  const weeklyLabels = JSON.parse(
    document.getElementById("weeklyLabelsData")?.textContent || "[]"
  );
  const weeklyCounts = JSON.parse(
    document.getElementById("weeklyCountsData")?.textContent || "[]"
  );
  const enrolledCourses = JSON.parse(
    document.getElementById("enrolledProgressData")?.textContent || "[]"
  );

  function setupCanvas(canvas) {
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(260, rect.width);
    const height = Math.max(200, rect.height);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    return { ctx, width, height };
  }

  function drawWeeklyChart() {
    if (!weeklyCanvas) return;
    const { ctx, width, height } = setupCanvas(weeklyCanvas);
    ctx.clearRect(0, 0, width, height);

    const padL = 34;
    const padR = 16;
    const padT = 18;
    const padB = 32;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;

    const maxVal = Math.max(4, ...weeklyCounts);
    ctx.strokeStyle = "rgba(255,255,255,0.08)";
    ctx.lineWidth = 1;
    ctx.font = "11px Inter, sans-serif";
    ctx.fillStyle = "#94a3b8";

    for (let step = 0; step <= 4; step++) {
      const y = padT + (plotH * step) / 4;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(width - padR, y);
      ctx.stroke();
      const val = Math.round(maxVal - (maxVal * step) / 4);
      ctx.fillText(String(val), 8, y + 4);
    }

    const count = weeklyLabels.length || 7;
    const slotW = plotW / count;
    const barW = Math.min(34, slotW * 0.54);

    weeklyLabels.forEach((label, idx) => {
      const val = weeklyCounts[idx] || 0;
      const barH = Math.max(4, (val / maxVal) * plotH);
      const x = padL + idx * slotW + (slotW - barW) / 2;
      const y = padT + plotH - barH;

      const grad = ctx.createLinearGradient(0, y, 0, padT + plotH);
      grad.addColorStop(0, "#a855f7");
      grad.addColorStop(1, "#38bdf8");

      ctx.fillStyle = val === 0 ? "rgba(148,163,184,0.2)" : grad;
      roundRect(ctx, x, val === 0 ? padT + plotH - 4 : y, barW, val === 0 ? 4 : barH, 6);
      ctx.fill();

      ctx.fillStyle = "#cbd5e1";
      ctx.textAlign = "center";
      ctx.fillText(label, x + barW / 2, height - 10);
    });
  }

  function drawProgressChart() {
    if (!progressCanvas) return;
    const { ctx, width, height } = setupCanvas(progressCanvas);
    ctx.clearRect(0, 0, width, height);

    if (!enrolledCourses.length) {
      ctx.fillStyle = "#94a3b8";
      ctx.font = "13px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Enroll in a course to see progress analytics", width / 2, height / 2);
      return;
    }

    const padX = 16;
    const topY = 18;
    const rowH = Math.min(48, (height - topY - 12) / enrolledCourses.length);

    enrolledCourses.forEach((course, idx) => {
      const y = topY + idx * rowH;
      ctx.font = "600 12px Inter, sans-serif";
      ctx.fillStyle = "#f8fafc";
      ctx.textAlign = "left";
      ctx.fillText(course.title, padX, y + 12);

      ctx.textAlign = "right";
      ctx.fillStyle = "#c4b5fd";
      ctx.fillText(`${course.progress}%`, width - padX, y + 12);

      const trackY = y + 20;
      const trackW = width - padX * 2;
      ctx.fillStyle = "rgba(255,255,255,0.09)";
      roundRect(ctx, padX, trackY, trackW, 10, 5);
      ctx.fill();

      const fillW = Math.max(course.progress > 0 ? 10 : 0, (trackW * course.progress) / 100);
      if (fillW > 0) {
        const grad = ctx.createLinearGradient(padX, 0, padX + trackW, 0);
        grad.addColorStop(0, "#7c3aed");
        grad.addColorStop(1, "#38bdf8");
        ctx.fillStyle = grad;
        roundRect(ctx, padX, trackY, fillW, 10, 5);
        ctx.fill();
      }
    });
  }

  function roundRect(ctx, x, y, w, h, r) {
    const radius = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.arcTo(x + w, y, x + w, y + h, radius);
    ctx.arcTo(x + w, y + h, x, y + h, radius);
    ctx.arcTo(x, y + h, x, y, radius);
    ctx.arcTo(x, y, x + w, y, radius);
    ctx.closePath();
  }

  function renderAll() {
    drawWeeklyChart();
    drawProgressChart();
  }

  renderAll();
  window.addEventListener("resize", renderAll);
})();
