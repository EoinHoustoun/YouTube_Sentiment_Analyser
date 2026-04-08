/**
 * main.js — SentimentTube
 *
 * Handles:
 *  - Index page: form submission, loading overlay, demo mode
 *  - Results page: data loading, comment rendering, tab switching, exports
 */

// ═══════════════════════════════════════════════════════════════════════════
// Shared utilities
// ═══════════════════════════════════════════════════════════════════════════

function $id(id) { return document.getElementById(id); }
function $qs(sel) { return document.querySelector(sel); }

function showError(msg) {
  const toast = $id('error-toast');
  const msgEl = $id('error-message');
  if (!toast || !msgEl) { alert(msg); return; }
  msgEl.textContent = msg;
  toast.hidden = false;
  setTimeout(() => { toast.hidden = true; }, 6000);
}

// ═══════════════════════════════════════════════════════════════════════════
// INDEX PAGE
// ═══════════════════════════════════════════════════════════════════════════

const analyzeForm = $id('analyze-form');
if (analyzeForm) {

  // ── Loading overlay step messages ──────────────────────────────────────
  const LOADING_STEPS = [
    { text: 'Fetching video info…',               pct: 8  },
    { text: 'Loading comments from YouTube…',     pct: 22 },
    { text: 'Running AI sentiment analysis…',     pct: 55 },
    { text: 'Detecting emotions in comments…',    pct: 75 },
    { text: 'Building word cloud and charts…',    pct: 90 },
    { text: 'Almost done, preparing results…',    pct: 97 },
  ];

  let _stepTimer = null;

  function startLoadingUI() {
    const overlay = $id('loading-overlay');
    const stepEl  = $id('loading-step');
    const fillEl  = $id('loading-progress-fill');
    overlay.hidden = false;
    document.body.style.overflow = 'hidden';

    let idx = 0;
    function tick() {
      if (idx >= LOADING_STEPS.length) return;
      const s = LOADING_STEPS[idx++];
      stepEl.textContent  = s.text;
      fillEl.style.width  = s.pct + '%';
      const delay = idx === 1 ? 600 : idx < 3 ? 3000 : idx < 5 ? 12000 : 5000;
      _stepTimer = setTimeout(tick, delay);
    }
    tick();
  }

  function stopLoadingUI() {
    clearTimeout(_stepTimer);
    $id('loading-overlay').hidden = true;
    document.body.style.overflow  = '';
  }

  // ── Form submit ────────────────────────────────────────────────────────
  analyzeForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const url = ($id('url-input')?.value || '').trim();
    if (!url) {
      showError('Please paste a YouTube URL first.');
      return;
    }

    const btn = $id('analyze-btn');
    btn.disabled = true;
    startLoadingUI();

    try {
      const resp = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });

      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.error || `Server error ${resp.status}`);
      }

      // Cache result for the results page
      sessionStorage.setItem('sentimentResult', JSON.stringify(data));
      const videoId = data.video?.id || 'demo_video';
      stopLoadingUI();
      window.location.href = `/results?video_id=${encodeURIComponent(videoId)}`;

    } catch (err) {
      stopLoadingUI();
      btn.disabled = false;
      showError(err.message || 'An unexpected error occurred. Please try again.');
    }
  });

  // ── Demo button ────────────────────────────────────────────────────────
  const demoBtn = $id('load-demo-btn');
  if (demoBtn) {
    demoBtn.addEventListener('click', async (e) => {
      e.preventDefault();
      const btn = $id('analyze-btn');
      btn.disabled = true;
      startLoadingUI();
      try {
        const resp = await fetch('/api/demo');
        const data = await resp.json();
        sessionStorage.setItem('sentimentResult', JSON.stringify(data));
        stopLoadingUI();
        window.location.href = '/results?video_id=demo_video';
      } catch (err) {
        stopLoadingUI();
        btn.disabled = false;
        showError('Failed to load demo data.');
      }
    });
  }
}

// ═══════════════════════════════════════════════════════════════════════════
// RESULTS PAGE
// ═══════════════════════════════════════════════════════════════════════════

if (document.querySelector('.results-main')) {
  loadResults();
}

async function loadResults() {
  // Try sessionStorage first (avoids a round-trip after fresh analysis)
  let data = null;
  const cached = sessionStorage.getItem('sentimentResult');
  if (cached) {
    try { data = JSON.parse(cached); } catch (_) { /* ignore */ }
  }

  // Fallback: fetch from server cache
  if (!data) {
    const params = new URLSearchParams(window.location.search);
    const videoId = params.get('video_id');
    if (!videoId) { window.location.href = '/'; return; }
    try {
      const resp = await fetch(`/api/result/${encodeURIComponent(videoId)}`);
      if (!resp.ok) { window.location.href = '/'; return; }
      data = await resp.json();
    } catch (_) { window.location.href = '/'; return; }
  }

  renderResults(data);
}

function renderResults(data) {
  const video     = data.video     || {};
  const sentiment = data.sentiment || {};
  const emotions  = data.emotions  || {};
  const topCmt    = data.top_comments || {};
  const videoId   = video.id || 'demo_video';

  // ── Demo bar ─────────────────────────────────────────────────────────
  if (data.is_demo) {
    const bar = $id('demo-bar');
    if (bar) bar.hidden = false;
  }

  // ── Video metadata ────────────────────────────────────────────────────
  const thumb = $id('video-thumbnail');
  if (thumb && video.thumbnail) {
    thumb.src = video.thumbnail;
    thumb.alt = video.title || 'Video thumbnail';
  }
  setText('video-channel',  video.channel || '—');
  setText('video-title',    video.title   || '—');
  setText('video-views',    video.views_formatted    || fmtNum(video.views));
  setText('video-likes',    video.likes_formatted    || fmtNum(video.likes));
  setText('video-comments', video.comments_formatted || fmtNum(video.comments));
  setText('video-analyzed', (data.total_analyzed || 0).toLocaleString());

  document.title = `SentimentTube — ${video.title || 'Results'}`;

  // ── Sentiment metric cards ────────────────────────────────────────────
  animateValue('metric-positive', sentiment.positive || 0, '%');
  animateValue('metric-negative', sentiment.negative || 0, '%');
  animateValue('metric-neutral',  sentiment.neutral  || 0, '%');

  setTimeout(() => {
    setWidth('bar-positive', sentiment.positive || 0);
    setWidth('bar-negative', sentiment.negative || 0);
    setWidth('bar-neutral',  sentiment.neutral  || 0);
  }, 200);

  // ── Health gauge ──────────────────────────────────────────────────────
  const score = sentiment.health_score || 0;
  animateValue('health-score', score, '');
  setText('health-label-text', sentiment.health_label || '—');
  drawHealthArc(score, sentiment.health_label);

  // ── Charts ────────────────────────────────────────────────────────────
  if (typeof renderSentimentDonut === 'function') {
    renderSentimentDonut(sentiment.positive, sentiment.neutral, sentiment.negative);
  }
  if (typeof renderEmotionChart === 'function') {
    renderEmotionChart(emotions);
  }
  if (typeof renderTimelineChart === 'function') {
    renderTimelineChart(data.timeline || { labels: [], values: [] });
  }

  // ── Word clouds ───────────────────────────────────────────────────────
  if (typeof renderWordCloud === 'function' && data.wordcloud) {
    setTimeout(() => {
      renderWordCloud('wc-positive', data.wordcloud.positive || [], '#00d084');
      renderWordCloud('wc-negative', data.wordcloud.negative || [], '#ff4757');
    }, 300);
  }

  // ── Top comments ──────────────────────────────────────────────────────
  ['positive', 'negative', 'controversial'].forEach(cat => {
    const container = $id(`comments-${cat}`);
    if (!container) return;
    const comments = topCmt[cat] || [];
    container.innerHTML = comments.length
      ? comments.map(buildCommentCard).join('')
      : '<p style="color:var(--text-3);font-size:14px;padding:8px">No comments in this category.</p>';
  });

  // ── Tab switching ─────────────────────────────────────────────────────
  document.querySelectorAll('.tab').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      btn.classList.add('active');
      const target = $id(`comments-${btn.dataset.tab}`);
      if (target) target.classList.add('active');
    });
  });

  // ── Word cloud tab switching ───────────────────────────────────────────
  document.querySelectorAll('.wc-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.wc-tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const which = btn.dataset.wc;
      const posCanvas = $id('wc-positive');
      const negCanvas = $id('wc-negative');
      if (posCanvas) posCanvas.hidden = which !== 'positive';
      if (negCanvas) negCanvas.hidden = which !== 'negative';
    });
  });

  // ── Export buttons ────────────────────────────────────────────────────
  function bindExport(idList, type) {
    idList.forEach(id => {
      const el = $id(id);
      if (el) el.addEventListener('click', () => {
        window.location.href = `/export/${type}?video_id=${encodeURIComponent(videoId)}`;
      });
    });
  }
  bindExport(['export-csv-btn', 'export-csv-btn2'], 'csv');
  bindExport(['export-pdf-btn', 'export-pdf-btn2'], 'pdf');

  // ── Fade-in intersection observer ──────────────────────────────────────
  const observer = new IntersectionObserver(
    entries => entries.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('visible'); observer.unobserve(e.target); }
    }),
    { threshold: 0.08 }
  );
  document.querySelectorAll('.fade-in').forEach(el => observer.observe(el));
}

// ═══════════════════════════════════════════════════════════════════════════
// DOM helpers
// ═══════════════════════════════════════════════════════════════════════════

function setText(id, val) {
  const el = $id(id);
  if (el) el.textContent = val;
}

function setWidth(id, pct) {
  const el = $id(id);
  if (el) el.style.width = Math.min(100, pct) + '%';
}

function fmtNum(n) {
  if (!n) return '—';
  n = Number(n);
  if (n >= 1e9) return (n/1e9).toFixed(1) + 'B';
  if (n >= 1e6) return (n/1e6).toFixed(1) + 'M';
  if (n >= 1e3) return (n/1e3).toFixed(1) + 'K';
  return n.toLocaleString();
}

function animateValue(id, target, suffix = '', duration = 1200) {
  const el = $id(id);
  if (!el) return;
  const start = Date.now();
  const step = () => {
    const elapsed = Date.now() - start;
    const progress = Math.min(1, elapsed / duration);
    const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
    const current = Math.round(target * eased * 10) / 10;
    el.textContent = current + suffix;
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// ─── Health gauge arc ──────────────────────────────────────────────────────
function drawHealthArc(score, label) {
  const arcEl = $id('health-arc');
  if (!arcEl) return;

  const cx = 100, cy = 100, r = 80;
  const startAngle = Math.PI;  // 180°
  const sweepAngle = Math.PI * Math.min(score, 100) / 100;
  const endAngle   = startAngle + sweepAngle;

  const ex = cx + r * Math.cos(endAngle);
  const ey = cy + r * Math.sin(endAngle);
  const largeArc = sweepAngle > Math.PI ? 1 : 0;

  arcEl.setAttribute('d', `M 20 100 A ${r} ${r} 0 ${largeArc} 1 ${ex.toFixed(2)} ${ey.toFixed(2)}`);

  const color = score >= 75 ? '#00d084'
              : score >= 50 ? '#7bed9f'
              : score >= 25 ? '#ffa502'
              :               '#ff4757';
  arcEl.setAttribute('stroke', color);

  const numEl = $id('health-score');
  if (numEl) {
    numEl.style.color = color;
    animateValue('health-score', score, '');
  }
}

// ─── Comment card HTML builder ─────────────────────────────────────────────
function buildCommentCard(c) {
  const label = c.label || 'neutral';
  const badgeClass = `badge-${label}`;
  const labelText = label.charAt(0).toUpperCase() + label.slice(1);
  const likes = (c.like_count || 0).toLocaleString();
  const text = escapeHtml(c.text || '');
  const author = escapeHtml(c.author || 'Anonymous');
  const posScore = ((c.positive || 0) * 100).toFixed(0);
  const negScore = ((c.negative || 0) * 100).toFixed(0);
  const neuScore = ((c.neutral  || 0) * 100).toFixed(0);

  return `
    <div class="comment-card">
      <div class="comment-top">
        <span class="comment-author">${author}</span>
        <div class="comment-meta">
          <span class="sentiment-badge ${badgeClass}">${labelText}</span>
          <span class="comment-likes">👍 ${likes}</span>
        </div>
      </div>
      <p class="comment-text">${text}</p>
      <div class="sentiment-scores">
        <span class="score-item">😊 Positive <strong>${posScore}%</strong></span>
        <span class="score-item">😐 Neutral <strong>${neuScore}%</strong></span>
        <span class="score-item">😠 Negative <strong>${negScore}%</strong></span>
      </div>
    </div>`;
}

function escapeHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
