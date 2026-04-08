/**
 * charts.js — SentimentTube
 *
 * Chart.js chart renderers for:
 *   - Sentiment donut
 *   - Emotion horizontal bar
 *   - Comment volume timeline
 *
 * All charts use the dark dashboard colour palette defined in styles.css.
 */

// ─── Shared Chart.js defaults ───────────────────────────────────────────────
Chart.defaults.color = '#888888';
Chart.defaults.font.family = "'Inter', -apple-system, sans-serif";
Chart.defaults.borderColor = '#2a2a2a';

// ═══════════════════════════════════════════════════════════════════════════
// Sentiment Donut
// ═══════════════════════════════════════════════════════════════════════════

/**
 * Renders a donut chart showing Positive / Neutral / Negative percentages.
 * @param {number} pos  - Positive %
 * @param {number} neu  - Neutral %
 * @param {number} neg  - Negative %
 */
function renderSentimentDonut(pos = 0, neu = 0, neg = 0) {
  const canvas = document.getElementById('sentiment-donut');
  if (!canvas) return;

  new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: ['Positive', 'Neutral', 'Negative'],
      datasets: [{
        data: [pos, neu, neg],
        backgroundColor: ['#00d084', '#ffa502', '#ff4757'],
        borderColor: '#1a1a1a',
        borderWidth: 3,
        hoverOffset: 6,
      }],
    },
    options: {
      cutout: '68%',
      animation: { animateRotate: true, duration: 1000 },
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            color: '#cccccc',
            padding: 18,
            boxWidth: 12,
            font: { size: 13, weight: '500' },
          },
        },
        tooltip: {
          backgroundColor: '#222222',
          borderColor: '#3a3a3a',
          borderWidth: 1,
          titleColor: '#ffffff',
          bodyColor: '#aaaaaa',
          padding: 12,
          callbacks: {
            label: ctx => ` ${ctx.label}: ${ctx.parsed.toFixed(1)}%`,
          },
        },
      },
    },
    plugins: [{
      // Centre text plugin — shows the dominant sentiment
      id: 'centreText',
      afterDraw(chart) {
        const { width, height, ctx } = chart;
        const cx = width / 2;
        const cy = height / 2 - 20;  // offset for legend

        const sorted = [
          { label: 'Positive', val: pos, color: '#00d084' },
          { label: 'Neutral',  val: neu, color: '#ffa502' },
          { label: 'Negative', val: neg, color: '#ff4757' },
        ].sort((a, b) => b.val - a.val);
        const top = sorted[0];

        ctx.save();
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        ctx.font = `700 ${Math.min(28, width / 7)}px Inter, sans-serif`;
        ctx.fillStyle = top.color;
        ctx.fillText(`${top.val.toFixed(0)}%`, cx, cy - 10);

        ctx.font = `500 ${Math.min(12, width / 16)}px Inter, sans-serif`;
        ctx.fillStyle = '#888888';
        ctx.fillText(top.label, cx, cy + 16);

        ctx.restore();
      },
    }],
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// Emotion Horizontal Bar Chart
// ═══════════════════════════════════════════════════════════════════════════

const EMOTION_COLORS = {
  joy:      '#ffd32a',
  anger:    '#ff4757',
  surprise: '#7bed9f',
  sadness:  '#5352ed',
  disgust:  '#a29bfe',
  fear:     '#fd79a8',
  neutral:  '#636e72',
};

const EMOTION_LABELS = {
  joy:      '😄 Joy',
  anger:    '😡 Anger',
  surprise: '😲 Surprise',
  sadness:  '😢 Sadness',
  disgust:  '🤢 Disgust',
  fear:     '😨 Fear',
  neutral:  '😐 Neutral',
};

/**
 * Renders a horizontal bar chart of emotion percentages.
 * @param {Object} emotions - { joy: 52.3, anger: 8.1, ... }
 */
function renderEmotionChart(emotions = {}) {
  const canvas = document.getElementById('emotion-bar');
  if (!canvas) return;

  const order = ['joy', 'surprise', 'neutral', 'anger', 'sadness', 'disgust', 'fear'];
  const filtered = order.filter(k => k in emotions);

  const labels = filtered.map(k => EMOTION_LABELS[k] || k);
  const values = filtered.map(k => emotions[k] || 0);
  const colors = filtered.map(k => EMOTION_COLORS[k] || '#555');

  new Chart(canvas, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.map(c => c + 'cc'),   // slight transparency
        borderColor: colors,
        borderWidth: 1.5,
        borderRadius: 6,
        borderSkipped: false,
      }],
    },
    options: {
      indexAxis: 'y',
      animation: { duration: 900 },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#222222',
          borderColor: '#3a3a3a',
          borderWidth: 1,
          titleColor: '#ffffff',
          bodyColor: '#aaaaaa',
          padding: 12,
          callbacks: {
            label: ctx => ` ${ctx.parsed.x.toFixed(1)}% of comments`,
          },
        },
      },
      scales: {
        x: {
          grid: { color: '#2a2a2a' },
          ticks: { color: '#666', callback: v => v + '%' },
          max: Math.max(...values) * 1.25 || 100,
        },
        y: {
          grid: { display: false },
          ticks: { color: '#cccccc', font: { size: 13 } },
        },
      },
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// Comment Timeline Chart
// ═══════════════════════════════════════════════════════════════════════════

/**
 * Renders a bar chart of comment volume over time (grouped by month).
 * @param {{ labels: string[], values: number[] }} timeline
 */
function renderTimelineChart(timeline = { labels: [], values: [] }) {
  const canvas = document.getElementById('timeline-chart');
  if (!canvas) return;

  if (!timeline.labels.length) {
    canvas.parentElement.innerHTML =
      '<p style="color:var(--text-3);font-size:14px;text-align:center;padding:40px">Not enough date data to show timeline.</p>';
    return;
  }

  // Create gradient fill
  const ctx = canvas.getContext('2d');
  const grad = ctx.createLinearGradient(0, 0, 0, 200);
  grad.addColorStop(0, 'rgba(255,0,0,0.5)');
  grad.addColorStop(1, 'rgba(255,0,0,0.02)');

  new Chart(canvas, {
    type: 'bar',
    data: {
      labels: timeline.labels,
      datasets: [{
        label: 'Comments',
        data: timeline.values,
        backgroundColor: grad,
        borderColor: '#FF0000',
        borderWidth: 1.5,
        borderRadius: 4,
        hoverBackgroundColor: 'rgba(255,0,0,0.7)',
      }],
    },
    options: {
      animation: { duration: 800 },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#222222',
          borderColor: '#3a3a3a',
          borderWidth: 1,
          titleColor: '#ffffff',
          bodyColor: '#aaaaaa',
          padding: 12,
          callbacks: {
            title: items => items[0].label,
            label: ctx => ` ${ctx.parsed.y.toLocaleString()} comments`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            color: '#666',
            maxTicksLimit: 12,
            maxRotation: 45,
          },
        },
        y: {
          grid: { color: '#1e1e1e' },
          ticks: {
            color: '#666',
            callback: v => v >= 1000 ? (v / 1000).toFixed(0) + 'K' : v,
          },
        },
      },
    },
  });
}
