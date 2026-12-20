/**
 * Zero-dependency HiDPI Canvas charts for the CodeBase Tutor Admin Dashboard.
 */

(function () {
  "use strict";

  const loginCanvas = document.getElementById("adminLoginChart");
  const courseCanvas = document.getElementById("adminCourseChart");
  if (!loginCanvas && !courseCanvas) return;

  const loginLabels = JSON.parse(
    document.getElementById("adminLoginLabelsData")?.textContent || "[]"
  );
  const loginCounts = JSON.parse(
    document.getElementById("adminLoginCountsData")?.textContent || "[]"
  );
  const courseData = JSON.parse(
    document.getElementById("adminCourseChartData")?.textContent || "[]"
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

  function drawLoginChart() {
    if (!loginCanvas) return;
    const { ctx, width, height } = setupCanvas(loginCanvas);
    ctx.clearRect(0, 0, width, height);

    const padL = 34;
    const padR = 16;
    const padT = 18;
    const padB = 32;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;

    const maxVal = Math.max(4, ...loginCounts);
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

    const count = loginLabels.length || 7;
    const slotW = plotW / count;
    const barW = Math.min(34, slotW * 0.54);

    loginLabels.forEach((label, idx) => {
      const val = loginCounts[idx] || 0;
      const barH = Math.max(4, (val / maxVal) * plotH);
      const x = padL + idx * slotW + (slotW - barW) / 2;
      const y = padT + plotH - barH;

      const grad = ctx.createLinearGradient(0, y, 0, padT + plotH);
      grad.addColorStop(0, "#38bdf8");
      grad.addColorStop(1, "#8b5cf6");

      ctx.fillStyle = val === 0 ? "rgba(148,163,184,0.2)" : grad;
      roundRect(ctx, x, val === 0 ? padT + plotH - 4 : y, barW, val === 0 ? 4 : barH, 6);
      ctx.fill();

      ctx.fillStyle = "#cbd5e1";
      ctx.textAlign = "center";
      ctx.fillText(label, x + barW / 2, height - 10);
    });
  }

  function drawCourseChart() {
    if (!courseCanvas) return;
    const { ctx, width, height } = setupCanvas(courseCanvas);
    ctx.clearRect(0, 0, width, height);

    if (!courseData.length) {
      ctx.fillStyle = "#94a3b8";
      ctx.font = "13px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("No course enrollment data available", width / 2, height / 2);
      return;
    }

    const padX = 14;
    const topY = 8;
    const rowH = Math.min(34, (height - topY - 4) / courseData.length);

    courseData.forEach((course, idx) => {
      const y = topY + idx * rowH;
      ctx.font = "600 11.5px Inter, sans-serif";
      ctx.fillStyle = "#f8fafc";
      ctx.textAlign = "left";
      ctx.fillText(`${course.title} (${course.enrollments})`, padX, y + 11);

      ctx.textAlign = "right";
      ctx.fillStyle = "#c4b5fd";
      ctx.fillText(`${course.avg_pct}%`, width - padX, y + 11);

      const trackY = y + 17;
      const trackW = width - padX * 2;
      ctx.fillStyle = "rgba(255,255,255,0.09)";
      roundRect(ctx, padX, trackY, trackW, 8, 4);
      ctx.fill();

      const fillW = Math.max(course.avg_pct > 0 ? 8 : 0, (trackW * course.avg_pct) / 100);
      if (fillW > 0) {
        const grad = ctx.createLinearGradient(padX, 0, padX + trackW, 0);
        grad.addColorStop(0, "#ec4899");
        grad.addColorStop(1, "#38bdf8");
        ctx.fillStyle = grad;
        roundRect(ctx, padX, trackY, fillW, 8, 4);
        ctx.fill();
      }
    });
  }

  function renderAll() {
    drawLoginChart();
    drawCourseChart();
  }

  renderAll();
  window.addEventListener("resize", renderAll);
})();
