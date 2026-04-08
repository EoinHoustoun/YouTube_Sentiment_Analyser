/**
 * wordcloud.js — SentimentTube
 *
 * Wraps wordcloud2.js to render frequency-weighted word clouds onto a canvas.
 * Positive words render in green (#00d084), negative words in red (#ff4757).
 */

/**
 * Render a word cloud into a canvas element.
 *
 * @param {string} canvasId   - id of the <canvas> element
 * @param {Array}  wordData   - array of { word: string, count: number }
 * @param {string} baseColor  - hex colour for the words
 */
function renderWordCloud(canvasId, wordData, baseColor) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;

  if (!wordData || wordData.length === 0) {
    const empty = document.getElementById('wc-empty');
    if (empty) empty.hidden = false;
    canvas.hidden = true;
    return;
  }

  // Size canvas to container
  const container = canvas.parentElement;
  canvas.width  = container.offsetWidth  || 700;
  canvas.height = container.offsetHeight || 380;

  // Normalise counts to a weight range wordcloud2 renders well (12–80)
  const maxCount = Math.max(...wordData.map(d => d.count));
  const minCount = Math.min(...wordData.map(d => d.count));
  const range = maxCount - minCount || 1;

  const list = wordData.map(({ word, count }) => {
    const norm   = (count - minCount) / range;          // 0-1
    const weight = Math.round(12 + norm * 68);           // 12-80
    return [word, weight];
  });

  // Colour variants: slightly randomise lightness for depth
  function colorFn() {
    const [r, g, b] = hexToRgb(baseColor);
    const factor = 0.7 + Math.random() * 0.3;
    return `rgb(${Math.round(r*factor)},${Math.round(g*factor)},${Math.round(b*factor)})`;
  }

  WordCloud(canvas, {
    list,
    gridSize:      Math.round(canvas.width / 80),
    weightFactor:  1,
    fontFamily:    "'Inter', -apple-system, sans-serif",
    color:         colorFn,
    rotateRatio:   0.25,
    rotationSteps: 2,
    backgroundColor: '#1a1a1a',
    minSize:       10,
    drawOutOfBound: false,
    shrinkToFit:   true,
  });
}

// ─── Utility: hex → [r, g, b] ───────────────────────────────────────────────
function hexToRgb(hex) {
  const clean = hex.replace('#', '');
  const bigint = parseInt(clean, 16);
  return [(bigint >> 16) & 255, (bigint >> 8) & 255, bigint & 255];
}
