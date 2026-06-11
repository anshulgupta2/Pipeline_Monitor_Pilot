"""Shared luxury Apple-terminal neon theme CSS."""

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --bg: #050508;
  --surface: rgba(18, 18, 22, 0.85);
  --surface2: rgba(28, 28, 35, 0.9);
  --border: rgba(255, 255, 255, 0.08);
  --text: #f5f5f7;
  --muted: #86868b;
  --neon-cyan: #00f5ff;
  --neon-green: #39ff14;
  --neon-pink: #ff006e;
  --neon-purple: #bf5af2;
  --neon-yellow: #ffd60a;
}

/* ── Base layout ─────────────────────────────────────────────────────── */
.stApp {
  background: radial-gradient(ellipse at 20% 0%, rgba(0, 245, 255, 0.06) 0%, transparent 50%),
              radial-gradient(ellipse at 80% 100%, rgba(255, 0, 110, 0.05) 0%, transparent 50%),
              linear-gradient(180deg, #050508 0%, #0a0a0f 50%, #050508 100%);
  color: var(--text);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.block-container {
  padding-top: 0.75rem !important;
  padding-bottom: 1rem !important;
  max-width: 1500px;
}

/* Tighten Streamlit vertical spacing */
[data-testid="stVerticalBlock"] > div {
  gap: 0.4rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
  margin-bottom: 0.35rem !important;
  padding: 0.65rem 0.85rem !important;
  background: var(--surface) !important;
  border-color: var(--border) !important;
  border-radius: 12px !important;
}
[data-testid="column"] {
  padding: 0 !important;
}

h1, h2, h3, h4, p {
  font-family: 'Inter', -apple-system, sans-serif !important;
}

/* ── Hero ────────────────────────────────────────────────────────────── */
.hero-title {
  font-size: 1.75rem;
  font-weight: 700;
  background: linear-gradient(135deg, #fff 0%, var(--neon-cyan) 50%, var(--neon-pink) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin: 0 0 0.15rem 0;
  line-height: 1.2;
}
.hero-sub {
  color: var(--muted);
  font-size: 0.88rem;
  margin: 0 0 0.5rem 0;
  line-height: 1.3;
}

/* ── Section titles ──────────────────────────────────────────────────── */
.panel-title {
  margin: 0 0 0.45rem 0 !important;
  padding: 0 !important;
  font-size: 0.92rem !important;
  font-weight: 600 !important;
  color: var(--text) !important;
  letter-spacing: -0.01em;
  line-height: 1.2;
}

/* ── Terminal log ────────────────────────────────────────────────────── */
.terminal-log {
  background: #000;
  border: 1px solid rgba(0, 245, 255, 0.2);
  border-radius: 10px;
  padding: 0.65rem 0.85rem;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.76rem;
  line-height: 1.55;
  max-height: 260px;
  overflow-y: auto;
  margin: 0;
}
.terminal-log.empty-state {
  color: var(--muted);
  font-style: italic;
  min-height: 80px;
  display: flex;
  align-items: center;
}

.log-info { color: var(--neon-cyan); }
.log-success { color: var(--neon-green); }
.log-warn { color: var(--neon-yellow); }
.log-error { color: var(--neon-pink); }
.log-ts { color: #555; margin-right: 6px; }

/* ── Stage cards ─────────────────────────────────────────────────────── */
.stage-card {
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.65rem 0.85rem;
  margin-bottom: 0.4rem;
  border-left: 3px solid var(--neon-cyan);
}
.stage-card:last-child { margin-bottom: 0; }
.stage-card.pass { border-left-color: var(--neon-green); }
.stage-card.fail { border-left-color: var(--neon-pink); }
.stage-card.skip { border-left-color: var(--neon-yellow); }
.stage-card.wait { border-left-color: var(--neon-purple); }

.stage-title { font-weight: 600; font-size: 0.85rem; margin-bottom: 0.2rem; }
.stage-meta { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: var(--muted); }

/* ── Badges ──────────────────────────────────────────────────────────── */
.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 20px;
  font-size: 0.65rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.badge-success { background: rgba(57,255,20,0.15); color: var(--neon-green); border: 1px solid rgba(57,255,20,0.4); }
.badge-fail { background: rgba(255,0,110,0.15); color: var(--neon-pink); border: 1px solid rgba(255,0,110,0.4); }
.badge-warn { background: rgba(255,214,10,0.15); color: var(--neon-yellow); border: 1px solid rgba(255,214,10,0.4); }
.badge-info { background: rgba(0,245,255,0.12); color: var(--neon-cyan); border: 1px solid rgba(0,245,255,0.35); }
.badge-running { background: rgba(191,90,242,0.15); color: var(--neon-purple); border: 1px solid rgba(191,90,242,0.4); }

/* ── Summary ─────────────────────────────────────────────────────────── */
.summary-banner {
  background: linear-gradient(135deg, rgba(0,245,255,0.08) 0%, rgba(191,90,242,0.08) 100%);
  border: 1px solid rgba(0, 245, 255, 0.25);
  border-radius: 12px;
  padding: 0.85rem 1rem;
  text-align: center;
  margin-top: 0.35rem;
}
.summary-banner.success { border-color: rgba(57,255,20,0.4); }
.summary-banner.fail { border-color: rgba(255,0,110,0.4); }
.summary-banner.incomplete { border-color: rgba(255,214,10,0.4); }
.summary-label { font-size: 0.72rem; color: var(--muted); letter-spacing: 0.1em; text-transform: uppercase; }
.summary-status {
  font-size: 1.6rem;
  font-weight: 700;
  margin: 0.3rem 0;
  background: linear-gradient(135deg, #39ff14, #00f5ff);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.summary-meta { color: var(--muted); font-size: 0.8rem; }

/* ── Metric tiles ────────────────────────────────────────────────────── */
.metrics-row {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 0.45rem;
  margin: 0;
}
.metric-tile {
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.55rem 0.4rem;
  text-align: center;
}
.metric-tile.cyan { border-color: rgba(0,245,255,0.35); }
.metric-tile.green { border-color: rgba(57,255,20,0.35); }
.metric-tile.pink { border-color: rgba(255,0,110,0.35); }
.metric-tile.yellow { border-color: rgba(255,214,10,0.35); }

.metric-label {
  font-size: 0.65rem;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 0.2rem;
  line-height: 1.2;
}
.metric-value {
  font-size: 1.6rem;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
  line-height: 1.1;
}
.metric-value.cyan { color: var(--neon-cyan); }
.metric-value.green { color: var(--neon-green); }
.metric-value.pink { color: var(--neon-pink); }
.metric-value.yellow { color: var(--neon-yellow); }

/* ── Task rows ───────────────────────────────────────────────────────── */
.task-row {
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.65rem 0.85rem;
  margin-bottom: 0.35rem;
  border-left: 3px solid var(--neon-cyan);
}
.task-row:last-child { margin-bottom: 0; }
.task-row.success { border-left-color: var(--neon-green); }
.task-row.fail { border-left-color: var(--neon-pink); }
.task-row.running { border-left-color: var(--neon-purple); box-shadow: 0 0 12px rgba(191,90,242,0.15); }
.task-row.pending { border-left-color: #444; }
.task-row.skip { border-left-color: var(--neon-yellow); }

.task-row-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.35rem;
  gap: 0.5rem;
}
.task-row-title { font-weight: 600; font-size: 0.88rem; }
.task-name-muted { color: var(--muted); font-weight: 400; }
.task-row-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 0.35rem 0.5rem;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.68rem;
  color: var(--muted);
}
.task-row-grid strong {
  color: var(--text);
  display: block;
  font-size: 0.72rem;
  margin-bottom: 1px;
  font-weight: 500;
}
.task-failure {
  margin-top: 0.35rem;
  padding: 0.4rem 0.6rem;
  background: rgba(255,0,110,0.08);
  border: 1px solid rgba(255,0,110,0.25);
  border-radius: 6px;
  font-size: 0.72rem;
  color: var(--neon-pink);
  font-family: 'JetBrains Mono', monospace;
}

/* ── Sidebar & buttons ───────────────────────────────────────────────── */
[data-testid="stSidebar"] {
  background: rgba(8, 8, 12, 0.95) !important;
  border-right: 1px solid var(--border);
}
.stButton > button {
  background: linear-gradient(135deg, rgba(0,245,255,0.2) 0%, rgba(191,90,242,0.2) 100%) !important;
  color: var(--neon-cyan) !important;
  border: 1px solid rgba(0, 245, 255, 0.4) !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
  padding: 0.35rem 0.75rem !important;
}
.stButton > button[kind="secondary"] {
  background: rgba(28, 28, 35, 0.6) !important;
  color: var(--muted) !important;
  border: 1px solid var(--border) !important;
}
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, rgba(0,245,255,0.3) 0%, rgba(191,90,242,0.3) 100%) !important;
  color: var(--neon-cyan) !important;
  border: 1px solid rgba(0, 245, 255, 0.65) !important;
  box-shadow: 0 0 18px rgba(0, 245, 255, 0.3) !important;
}
.stButton > button:disabled {
  opacity: 0.45 !important;
  box-shadow: none !important;
  cursor: not-allowed !important;
}

.run-ready-hint {
  margin: 0 0 0.35rem 0 !important;
  font-size: 0.72rem !important;
  color: var(--neon-green) !important;
  letter-spacing: 0.04em;
}
.run-busy-hint {
  margin: 0 0 0.35rem 0 !important;
  font-size: 0.72rem !important;
  color: var(--neon-purple) !important;
  letter-spacing: 0.04em;
}

.nav-label {
  font-size: 0.68rem;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-bottom: 0.35rem;
}

/* ── Responsive ──────────────────────────────────────────────────────── */
@media (max-width: 1100px) {
  .metrics-row { grid-template-columns: repeat(3, 1fr); }
  .task-row-grid { grid-template-columns: repeat(3, 1fr); }
}
</style>
"""
