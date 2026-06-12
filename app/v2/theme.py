"""V2-specific theme overrides."""

V2_THEME_CSS = """
<style>
header[data-testid="stHeader"] {
  background: transparent !important;
  border: none !important;
}
[data-testid="stToolbar"], [data-testid="stDecoration"] {
  display: none !important;
}
[data-testid="stAppViewContainer"] {
  background: #050508 !important;
}
.block-container {
  padding-top: 0.5rem !important;
  max-width: 100% !important;
}
.v2-hero-wrap { margin: 0 0 0.6rem 0; }
.v2-hero-title {
  font-size: 1.75rem;
  font-weight: 700;
  line-height: 1.25;
  margin: 0;
  background: linear-gradient(135deg, #fff 0%, #00f5ff 50%, #ff006e 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.v2-hero-sub {
  color: #86868b;
  font-size: 0.85rem;
  margin: 0.15rem 0 0 0;
}
.task-group-header {
  font-size: 1.05rem;
  font-weight: 700;
  color: #00f5ff;
  margin: 0.5rem 0 0.35rem 0;
  padding-bottom: 0.25rem;
  border-bottom: 1px solid rgba(0, 245, 255, 0.25);
}
.task-group-sub {
  font-size: 0.72rem !important;
  color: #86868b !important;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin: 0.35rem 0 0.25rem 0 !important;
  font-weight: 600 !important;
}
.filter-section-title, .panel-title {
  color: #f5f5f7 !important;
  font-weight: 600 !important;
}
label[data-testid="stWidgetLabel"] p,
[data-testid="stMultiSelect"] label p,
[data-testid="stDateInput"] label p {
  color: #00f5ff !important;
  font-weight: 600 !important;
}
.chat-panel {
  background: rgba(12, 12, 16, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 0.65rem 0.75rem;
}
.chat-header {
  font-weight: 600;
  font-size: 0.88rem;
  color: #f5f5f7;
  margin-bottom: 0.5rem;
}
.chat-msg {
  margin-bottom: 0.5rem;
  padding: 0.45rem 0.6rem;
  border-radius: 8px;
  font-size: 0.78rem;
}
.chat-msg.user {
  background: rgba(0, 245, 255, 0.1);
  border: 1px solid rgba(0, 245, 255, 0.2);
}
.chat-msg.assistant {
  background: rgba(28, 28, 35, 0.9);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.chat-msg-role {
  font-size: 0.65rem;
  color: #86868b;
  text-transform: uppercase;
  margin-bottom: 0.15rem;
}
</style>
"""
