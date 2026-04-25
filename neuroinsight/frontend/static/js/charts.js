/**
 * NeuroInsight — Chart.js Visualizations
 * Risk gauge, radar chart, feature importance, confusion matrix, ROC curve.
 */

'use strict';

// ---------------------------------------------------------------------------
// Color helpers
// ---------------------------------------------------------------------------
function riskColorFromProb(prob) {
  if (prob < 0.40) return '#28a745';  // green  — low
  if (prob < 0.70) return '#ffc107';  // amber  — moderate
  return '#dc3545';                   // red    — high
}

// ---------------------------------------------------------------------------
// 1. Risk Gauge (semicircle)
// ---------------------------------------------------------------------------
function drawRiskGauge(probability, elementId) {
  const canvas = document.getElementById(elementId);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const cx = W / 2;
  const cy = H - 20;
  const radius = Math.min(cx, cy) - 10;

  // Background arc (grey)
  ctx.beginPath();
  ctx.arc(cx, cy, radius, Math.PI, 2 * Math.PI);
  ctx.lineWidth = 20;
  ctx.strokeStyle = '#e2e8f0';
  ctx.stroke();

  // Colored arc (value)
  const startAngle = Math.PI;
  const endAngle   = Math.PI + (Math.PI * Math.min(Math.max(probability, 0), 1));
  const color      = riskColorFromProb(probability);

  ctx.beginPath();
  ctx.arc(cx, cy, radius, startAngle, endAngle);
  ctx.lineWidth = 20;
  ctx.strokeStyle = color;
  ctx.lineCap = 'round';
  ctx.stroke();

  // Needle
  const needleAngle = Math.PI + Math.PI * probability;
  const nx = cx + (radius - 10) * Math.cos(needleAngle);
  const ny = cy + (radius - 10) * Math.sin(needleAngle);
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(nx, ny);
  ctx.lineWidth = 3;
  ctx.strokeStyle = '#2d3748';
  ctx.lineCap = 'round';
  ctx.stroke();

  // Center dot
  ctx.beginPath();
  ctx.arc(cx, cy, 8, 0, 2 * Math.PI);
  ctx.fillStyle = '#2d3748';
  ctx.fill();

  // Probability text
  ctx.font = 'bold 26px Inter, sans-serif';
  ctx.fillStyle = color;
  ctx.textAlign = 'center';
  ctx.fillText(`${(probability * 100).toFixed(0)}%`, cx, cy - 18);

  // Labels at ends
  ctx.font = '11px Inter, sans-serif';
  ctx.fillStyle = '#718096';
  ctx.textAlign = 'center';
  ctx.fillText('Low', cx - radius + 10, cy + 18);
  ctx.fillText('High', cx + radius - 10, cy + 18);
}

// ---------------------------------------------------------------------------
// 2. Radar Chart (module scores)
// ---------------------------------------------------------------------------
let _radarChart = null;

function drawRadarChart(labels, values, elementId) {
  const canvas = document.getElementById(elementId);
  if (!canvas) return;

  if (_radarChart) {
    _radarChart.destroy();
    _radarChart = null;
  }

  _radarChart = new Chart(canvas, {
    type: 'radar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Module Score (%)',
        data:  values,
        backgroundColor: 'rgba(26, 115, 232, 0.15)',
        borderColor:     'rgba(26, 115, 232, 0.85)',
        pointBackgroundColor: 'rgba(26, 115, 232, 1)',
        pointBorderColor:     '#fff',
        pointHoverBackgroundColor: '#fff',
        pointHoverBorderColor:     'rgba(26, 115, 232, 1)',
        borderWidth: 2,
        pointRadius: 5,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        r: {
          min: 0, max: 100,
          ticks: { stepSize: 25, font: { size: 11 }, color: '#718096' },
          grid:  { color: 'rgba(0,0,0,.07)' },
          pointLabels: { font: { size: 12 }, color: '#4a5568' },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => `${ctx.label}: ${ctx.raw.toFixed(1)}%`,
          },
        },
      },
    },
  });

  return _radarChart;
}

// ---------------------------------------------------------------------------
// 3. Feature Importance (horizontal bar)
// ---------------------------------------------------------------------------
let _fiChart = null;

function drawFeatureImportance(featureNames, values, elementId) {
  const canvas = document.getElementById(elementId);
  if (!canvas) return;

  if (_fiChart) {
    _fiChart.destroy();
    _fiChart = null;
  }

  const n = Math.min(featureNames.length, 15);
  const labels = featureNames.slice(0, n).map(f => f.replace(/_/g, ' '));
  const data   = values.slice(0, n);
  const colors = data.map((_, i) =>
    `hsl(${210 - i * (120 / n)}, 70%, ${45 + i * (20 / n)}%)`
  );

  // Resize canvas height dynamically
  canvas.height = Math.max(250, n * 28);

  _fiChart = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: '|SHAP Value|',
        data: data,
        backgroundColor: colors,
        borderRadius: 4,
        borderSkipped: false,
      }],
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: {
          beginAtZero: true,
          title: { display: true, text: 'Mean |SHAP Value|', color: '#718096' },
          grid: { color: 'rgba(0,0,0,.05)' },
        },
        y: {
          ticks: { font: { size: 11 }, color: '#4a5568' },
          grid: { display: false },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => ` ${ctx.raw.toFixed(5)}`,
          },
        },
      },
    },
  });

  return _fiChart;
}

// ---------------------------------------------------------------------------
// 4. Confusion Matrix (heatmap via Chart.js matrix-like scatter)
// ---------------------------------------------------------------------------
function drawConfusionMatrix(matrix, elementId) {
  const canvas = document.getElementById(elementId);
  if (!canvas) return;

  const labels = ['Low Risk', 'Moderate Risk', 'High Risk'];
  const n = matrix.length;

  // Flatten matrix to Chart.js bubble data
  const data = [];
  let maxVal = 0;
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < n; j++) {
      maxVal = Math.max(maxVal, matrix[i][j]);
    }
  }
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < n; j++) {
      const val = matrix[i][j];
      const intensity = maxVal > 0 ? val / maxVal : 0;
      data.push({
        x: j,
        y: n - 1 - i,
        r: Math.max(6, intensity * 28),
        v: val,
      });
    }
  }

  new Chart(canvas, {
    type: 'bubble',
    data: {
      datasets: [{
        data: data,
        backgroundColor: data.map(d => {
          const v = maxVal > 0 ? d.v / maxVal : 0;
          return `rgba(26, 115, 232, ${0.15 + v * 0.75})`;
        }),
        borderColor: 'rgba(26, 115, 232, 0.8)',
        borderWidth: 1,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => `Count: ${ctx.raw.v}`,
          },
        },
      },
      scales: {
        x: {
          min: -0.5, max: n - 0.5,
          title: { display: true, text: 'Predicted', color: '#4a5568', font: { weight: '600' } },
          ticks: {
            callback: val => labels[val] || '',
            maxRotation: 30,
            font: { size: 10 },
          },
          grid: { display: false },
        },
        y: {
          min: -0.5, max: n - 0.5,
          title: { display: true, text: 'Actual', color: '#4a5568', font: { weight: '600' } },
          ticks: {
            callback: val => labels[n - 1 - val] || '',
            font: { size: 10 },
          },
          grid: { display: false },
        },
      },
    },
  });
}

// ---------------------------------------------------------------------------
// 5. ROC Curve (multi-class line chart)
// ---------------------------------------------------------------------------
function drawROCCurve(fprValues, tprValues, elementId) {
  const canvas = document.getElementById(elementId);
  if (!canvas) return;

  const colors = ['#1a73e8', '#ea4335', '#34a853'];
  const classLabels = ['Low Risk', 'Moderate Risk', 'High Risk'];

  const datasets = fprValues.map((fpr, idx) => ({
    label: classLabels[idx] || `Class ${idx}`,
    data: fpr.map((x, i) => ({ x, y: tprValues[idx][i] })),
    borderColor:     colors[idx] || '#718096',
    backgroundColor: 'transparent',
    borderWidth: 2,
    pointRadius: 0,
    tension: 0.3,
  }));

  // Chance line
  datasets.push({
    label: 'Chance (AUC=0.5)',
    data: [{ x: 0, y: 0 }, { x: 1, y: 1 }],
    borderColor:     '#a0aec0',
    borderDash:      [6, 3],
    borderWidth:     1,
    pointRadius:     0,
    backgroundColor: 'transparent',
  });

  new Chart(canvas, {
    type: 'line',
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        x: {
          type: 'linear',
          title: { display: true, text: 'False Positive Rate', color: '#4a5568' },
          min: 0, max: 1,
          grid: { color: 'rgba(0,0,0,.05)' },
        },
        y: {
          title: { display: true, text: 'True Positive Rate', color: '#4a5568' },
          min: 0, max: 1,
          grid: { color: 'rgba(0,0,0,.05)' },
        },
      },
      plugins: {
        legend: { position: 'bottom', labels: { font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: ctx => `${ctx.dataset.label}: TPR=${ctx.parsed.y.toFixed(3)}`,
          },
        },
      },
    },
  });
}
