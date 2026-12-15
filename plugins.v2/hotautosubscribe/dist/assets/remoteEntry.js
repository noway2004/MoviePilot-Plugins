// MoviePilot NEO Vue 3 Module Federation UI for HotAutoSubscribe (热播自动订阅 v2.0.0)
// Zero-build native ES module using host shared Vue 3.5 runtime.

let sharedScope = null;
let vuePromise = null;

async function loadVue() {
  if (vuePromise) return vuePromise;
  vuePromise = (async () => {
    const scope = sharedScope || (globalThis.__federation_shared__ && globalThis.__federation_shared__.default) || {};
    const vueMap = scope.vue || {};
    const entry = vueMap['3.5.13'] || Object.values(vueMap)[0];
    if (!entry || typeof entry.get !== 'function') {
      throw new Error('Vue shared runtime unavailable');
    }
    const factory = await entry.get();
    return typeof factory === 'function' ? factory() : factory;
  })();
  return vuePromise;
}

const STYLE_ID = 'hotautosubscribe-ui-v2-style';
const CSS_TEXT = `
.has-root {
  --has-bg: #ffffff;
  --has-bg-soft: #f8fafc;
  --has-bg-hover: #f1f5f9;
  --has-card: #ffffff;
  --has-border: #e2e8f0;
  --has-border-strong: #cbd5e1;
  --has-text: #0f172a;
  --has-text-2: #475569;
  --has-text-3: #94a3b8;
  --has-primary: #2563eb;
  --has-primary-hover: #1d4ed8;
  --has-primary-soft: #eff6ff;
  --has-green: #16a34a;
  --has-green-bg: #f0fdf4;
  --has-blue: #2563eb;
  --has-blue-bg: #eff6ff;
  --has-slate: #475569;
  --has-slate-bg: #f1f5f9;
  --has-amber: #d97706;
  --has-amber-bg: #fffbeb;
  --has-gray: #64748b;
  --has-gray-bg: #f8fafc;
  --has-rose: #dc2626;
  --has-rose-bg: #fef2f2;
  --has-shadow-pop: 0 10px 28px rgba(15, 23, 42, 0.12), 0 2px 6px rgba(15, 23, 42, 0.06);

  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  background: var(--has-bg);
  color: var(--has-text);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  min-height: 640px;
  position: relative;
  overflow: visible;
}

.v-theme--dark .has-root,
.has-root.has-dark {
  --has-bg: #111827;
  --has-bg-soft: #182234;
  --has-bg-hover: #1f2b40;
  --has-card: #162032;
  --has-border: #263449;
  --has-border-strong: #374a66;
  --has-text: #f1f5f9;
  --has-text-2: #94a3b8;
  --has-text-3: #64748b;
  --has-primary: #3b82f6;
  --has-primary-hover: #60a5fa;
  --has-primary-soft: rgba(59, 130, 246, 0.16);
  --has-green: #4ade80;
  --has-green-bg: rgba(34, 197, 94, 0.14);
  --has-blue: #60a5fa;
  --has-blue-bg: rgba(59, 130, 246, 0.16);
  --has-slate: #cbd5e1;
  --has-slate-bg: rgba(148, 163, 184, 0.14);
  --has-amber: #fbbf24;
  --has-amber-bg: rgba(245, 158, 11, 0.16);
  --has-gray: #94a3b8;
  --has-gray-bg: rgba(148, 163, 184, 0.10);
  --has-rose: #f87171;
  --has-rose-bg: rgba(239, 68, 68, 0.15);
  --has-shadow-pop: 0 12px 32px rgba(0, 0, 0, 0.45);
}

.has-root * { box-sizing: border-box; }

/* Header */
.has-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 22px 10px;
}
.has-header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.has-brand-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: var(--has-primary-soft);
  color: var(--has-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.has-breadcrumb {
  font-size: 12px;
  color: var(--has-text-3);
  line-height: 1.2;
}
.has-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
}
.has-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--has-text);
  line-height: 1.25;
}
.has-ver {
  font-size: 11px;
  font-weight: 600;
  color: var(--has-text-2);
  background: var(--has-bg-soft);
  border: 1px solid var(--has-border);
  padding: 1px 7px;
  border-radius: 999px;
}
.has-running-pill {
  font-size: 11px;
  font-weight: 600;
  color: var(--has-primary);
  background: var(--has-primary-soft);
  padding: 2px 9px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.has-dot-pulse {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--has-primary);
  animation: hasPulse 1.2s ease-in-out infinite;
}
@keyframes hasPulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.35; transform: scale(0.8); } }

.has-header-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.has-icon-btn {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--has-text-2);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}
.has-icon-btn:hover {
  background: var(--has-bg-hover);
  color: var(--has-text);
}

/* Tabs */
.has-tabs {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 22px;
  border-bottom: 1px solid var(--has-border);
}
.has-tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 10px 14px;
  border: none;
  background: transparent;
  color: var(--has-text-2);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: color 0.15s;
}
.has-tab:hover { color: var(--has-text); }
.has-tab.active {
  color: var(--has-primary);
  font-weight: 600;
}
.has-tab.active::after {
  content: "";
  position: absolute;
  left: 10px;
  right: 10px;
  bottom: -1px;
  height: 2px;
  background: var(--has-primary);
  border-radius: 2px;
}

/* Body Container */
.has-body {
  padding: 18px 22px 22px;
  flex: 1;
}

/* KPI Strip (6 cards) */
.has-kpi-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}
.has-kpi {
  border-radius: 10px;
  padding: 12px 14px;
  border: 1px solid var(--has-border);
  background: var(--has-bg-soft);
  cursor: pointer;
  text-align: left;
  transition: border-color 0.15s, transform 0.12s, background 0.15s;
}
.has-kpi:hover { border-color: var(--has-border-strong); }
.has-kpi.kpi-green { background: var(--has-green-bg); border-color: rgba(22, 163, 74, 0.22); }
.has-kpi.kpi-blue { background: var(--has-blue-bg); border-color: rgba(37, 99, 235, 0.22); }
.has-kpi.kpi-slate { background: var(--has-slate-bg); border-color: rgba(100, 116, 139, 0.22); }
.has-kpi.kpi-amber { background: var(--has-amber-bg); border-color: rgba(217, 119, 6, 0.22); }
.has-kpi.kpi-gray { background: var(--has-gray-bg); border-color: var(--has-border); }
.has-kpi.kpi-rose { background: var(--has-rose-bg); border-color: rgba(220, 38, 38, 0.22); }
.has-kpi.active {
  border-color: var(--has-primary);
  outline: 1px solid var(--has-primary);
}
.has-kpi-val {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}
.has-kpi.kpi-green .has-kpi-val { color: var(--has-green); }
.has-kpi.kpi-blue .has-kpi-val { color: var(--has-blue); }
.has-kpi.kpi-slate .has-kpi-val { color: var(--has-slate); }
.has-kpi.kpi-amber .has-kpi-val { color: var(--has-amber); }
.has-kpi.kpi-gray .has-kpi-val { color: var(--has-gray); }
.has-kpi.kpi-rose .has-kpi-val { color: var(--has-rose); }
.has-kpi-label {
  font-size: 12px;
  color: var(--has-text-2);
  margin-top: 4px;
}

/* Toolbar */
.has-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}
.has-toolbar-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

/* Form Inputs & Buttons */
.has-input, .has-select {
  height: 34px;
  padding: 0 11px;
  border-radius: 8px;
  border: 1px solid var(--has-border);
  background: var(--has-card);
  color: var(--has-text);
  font-size: 13px;
  outline: none;
  transition: border-color 0.15s;
}
.has-input:focus, .has-select:focus {
  border-color: var(--has-primary);
}
.has-input::placeholder { color: var(--has-text-3); }

.has-btn {
  height: 34px;
  padding: 0 13px;
  border-radius: 8px;
  border: 1px solid var(--has-border);
  background: var(--has-card);
  color: var(--has-text);
  font-size: 13px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, color 0.15s;
  white-space: nowrap;
}
.has-btn:hover { background: var(--has-bg-hover); border-color: var(--has-border-strong); }
.has-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.has-btn-primary {
  background: var(--has-primary);
  border-color: var(--has-primary);
  color: #ffffff;
}
.has-btn-primary:hover {
  background: var(--has-primary-hover);
  border-color: var(--has-primary-hover);
  color: #ffffff;
}
.has-btn-soft {
  background: var(--has-primary-soft);
  border-color: transparent;
  color: var(--has-primary);
}
.has-btn-soft:hover {
  background: rgba(37, 99, 235, 0.16);
}
.has-btn-danger {
  color: var(--has-rose);
  border-color: rgba(220, 38, 38, 0.3);
  background: var(--has-rose-bg);
}
.has-btn-danger:hover { background: rgba(220, 38, 38, 0.16); }

/* Poster Card Grid (3 cols in standard modal, 4 cols on wide modal) */
.has-card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(245px, 1fr));
  gap: 12px;
}
.has-media-card {
  position: relative;
  display: flex;
  gap: 11px;
  padding: 10px;
  border-radius: 10px;
  border: 1px solid var(--has-border);
  background: var(--has-card);
  transition: border-color 0.15s, background 0.15s;
}
.has-media-card:hover { border-color: var(--has-border-strong); }
.has-media-card.selected {
  border-color: var(--has-primary);
  background: var(--has-primary-soft);
}
.has-poster-wrap {
  position: relative;
  width: 74px;
  height: 108px;
  border-radius: 7px;
  overflow: hidden;
  background: var(--has-bg-soft);
  border: 1px solid var(--has-border);
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--has-text-3);
}
.has-poster-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.has-poster-badge {
  position: absolute;
  left: 4px;
  right: 4px;
  bottom: 4px;
  padding: 2px 4px;
  border-radius: 5px;
  font-size: 10px;
  font-weight: 600;
  text-align: center;
  color: #ffffff;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  backdrop-filter: blur(4px);
}
.has-badge-subscribed { background: rgba(22, 163, 74, 0.92); }
.has-badge-dry_run { background: rgba(37, 99, 235, 0.92); }
.has-badge-emby_exists { background: rgba(2, 132, 199, 0.92); }
.has-badge-sub_exists { background: rgba(71, 85, 105, 0.92); }
.has-badge-filtered { background: rgba(217, 119, 6, 0.92); }
.has-badge-unrecognized { background: rgba(71, 85, 105, 0.88); }
.has-badge-failed { background: rgba(220, 38, 38, 0.92); }

.has-card-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.has-card-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--has-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 6px;
}
.has-meta-line {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--has-text-2);
  line-height: 1.55;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.has-meta-line svg { flex-shrink: 0; color: var(--has-text-3); }
.has-vote-pill {
  margin-left: auto;
  font-size: 11px;
  font-weight: 600;
  color: var(--has-amber);
}
.has-card-footer {
  margin-top: auto;
  padding-top: 4px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}
.has-reason {
  font-size: 11px;
  color: var(--has-text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.has-more-btn {
  width: 26px;
  height: 22px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--has-text-2);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.has-more-btn:hover { background: var(--has-bg-hover); color: var(--has-text); }

.has-popover {
  position: absolute;
  right: 10px;
  bottom: 34px;
  z-index: 40;
  min-width: 132px;
  background: var(--has-card);
  border: 1px solid var(--has-border);
  border-radius: 9px;
  padding: 5px;
  box-shadow: var(--has-shadow-pop);
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.has-pop-item {
  width: 100%;
  border: none;
  background: transparent;
  color: var(--has-text);
  font-size: 12px;
  padding: 7px 9px;
  border-radius: 6px;
  text-align: left;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 7px;
}
.has-pop-item:hover { background: var(--has-bg-hover); }
.has-pop-item.danger { color: var(--has-rose); }

.has-check-box {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 18px;
  height: 18px;
  border-radius: 5px;
  border: 1.5px solid var(--has-border-strong);
  background: var(--has-card);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
.has-check-box.checked {
  background: var(--has-primary);
  border-color: var(--has-primary);
  color: #ffffff;
}

/* Pagination */
.has-pager {
  margin-top: 16px;
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 6px;
  flex-wrap: wrap;
}
.has-page-btn {
  min-width: 32px;
  height: 32px;
  padding: 0 8px;
  border-radius: 7px;
  border: 1px solid var(--has-border);
  background: var(--has-card);
  color: var(--has-text-2);
  font-size: 13px;
  cursor: pointer;
}
.has-page-btn:hover:not(:disabled) { background: var(--has-bg-hover); color: var(--has-text); }
.has-page-btn.active {
  background: var(--has-primary-soft);
  border-color: var(--has-primary);
  color: var(--has-primary);
  font-weight: 600;
}
.has-page-btn:disabled { opacity: 0.4; cursor: not-allowed; }

/* 3-Column Config Layout (tuned for NEO modal width ~850-1200px) */
.has-cfg-layout {
  display: grid;
  grid-template-columns: 176px minmax(0, 1fr) 208px;
  gap: 14px;
  align-items: start;
}
.has-cfg-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.has-nav-heading {
  font-size: 12px;
  font-weight: 600;
  color: var(--has-text-3);
  padding: 2px 10px 6px;
}
.has-nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 11px;
  border-radius: 9px;
  border: none;
  background: transparent;
  color: var(--has-text-2);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
  transition: background 0.14s, color 0.14s;
}
.has-nav-item:hover { background: var(--has-bg-hover); color: var(--has-text); }
.has-nav-item.active {
  background: var(--has-primary-soft);
  color: var(--has-primary);
  font-weight: 600;
}
.has-nav-badge {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: #ffffff;
  flex-shrink: 0;
}
.has-nav-dot {
  margin-left: auto;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--has-border-strong);
  flex-shrink: 0;
}
.has-nav-dot.on { background: #22c55e; }

.has-cfg-main {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.has-section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.has-section-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--has-text);
  display: flex;
  align-items: center;
  gap: 8px;
}
.has-section-sub {
  font-size: 12px;
  color: var(--has-text-3);
  margin-top: 2px;
}

.has-group-card {
  border: 1px solid var(--has-border);
  border-radius: 12px;
  background: var(--has-card);
  overflow: hidden;
}
.has-group-card-title {
  padding: 11px 16px;
  font-size: 13px;
  font-weight: 600;
  color: var(--has-text);
  background: var(--has-bg-soft);
  border-bottom: 1px solid var(--has-border);
}
.has-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 13px 16px;
  border-bottom: 1px solid var(--has-border);
}
.has-row:last-child { border-bottom: none; }
.has-row-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--has-text);
}
.has-row-desc {
  font-size: 12px;
  color: var(--has-text-3);
  margin-top: 2px;
}

/* Clean Pill Switch */
.has-switch {
  position: relative;
  width: 42px;
  height: 24px;
  border-radius: 999px;
  border: none;
  background: var(--has-border-strong);
  cursor: pointer;
  transition: background 0.16s;
  flex-shrink: 0;
  padding: 0;
}
.has-switch.on { background: var(--has-primary); }
.has-switch-knob {
  position: absolute;
  top: 3px;
  left: 3px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #ffffff;
  transition: transform 0.16s;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.18);
}
.has-switch.on .has-switch-knob { transform: translateX(18px); }

/* Sub-source Chips */
.has-chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 14px 16px;
}
.has-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--has-border);
  background: var(--has-bg-soft);
  color: var(--has-text-2);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.14s;
}
.has-chip:hover { border-color: var(--has-border-strong); color: var(--has-text); }
.has-chip.on {
  background: var(--has-primary-soft);
  border-color: var(--has-primary);
  color: var(--has-primary);
  font-weight: 600;
}

.has-field-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  padding: 14px 16px;
}
.has-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.has-field.full { grid-column: 1 / -1; }
.has-field label {
  font-size: 12px;
  font-weight: 600;
  color: var(--has-text-2);
}

/* Right Overview Card */
.has-overview {
  border: 1px solid var(--has-border);
  border-radius: 12px;
  background: var(--has-card);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.has-ov-head {
  font-size: 13px;
  font-weight: 700;
  color: var(--has-text);
  display: flex;
  align-items: center;
  gap: 6px;
}
.has-ov-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  color: var(--has-text-2);
}
.has-ov-line strong { color: var(--has-text); font-variant-numeric: tabular-nums; }
.has-ov-divider { height: 1px; background: var(--has-border); margin: 4px 0; }
.has-ov-pills {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
}
.has-ov-pill {
  border-radius: 8px;
  padding: 7px 9px;
  background: var(--has-bg-soft);
  border: 1px solid var(--has-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--has-text-2);
}
.has-ov-pill strong { color: var(--has-text); font-variant-numeric: tabular-nums; }

.has-save-bar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 4px;
}

/* Toast */
.has-toast {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 9999;
  padding: 10px 16px;
  border-radius: 9px;
  background: #0f172a;
  color: #ffffff;
  font-size: 13px;
  font-weight: 500;
  box-shadow: 0 10px 25px rgba(15, 23, 42, 0.25);
}
.has-toast.err { background: #dc2626; }

/* Empty state */
.has-empty {
  padding: 48px 20px;
  text-align: center;
  color: var(--has-text-3);
  font-size: 14px;
  border: 1px dashed var(--has-border);
  border-radius: 12px;
}

/* Responsive */
@media (max-width: 960px) {
  .has-cfg-layout { grid-template-columns: 168px minmax(0, 1fr); }
  .has-overview { grid-column: 1 / -1; }
}
@media (max-width: 760px) {
  .has-kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .has-cfg-layout { grid-template-columns: 1fr; }
}
@media (max-width: 560px) {
  .has-card-grid { grid-template-columns: 1fr; }
  .has-field-grid { grid-template-columns: 1fr; }
}
`;

function injectStyle() {
  if (typeof document === 'undefined') return;
  let el = document.getElementById(STYLE_ID);
  if (!el) {
    el = document.createElement('style');
    el.id = STYLE_ID;
    document.head.appendChild(el);
  }
  if (el.textContent !== CSS_TEXT) el.textContent = CSS_TEXT;
}

function makeSvg(h, paths, size = 16, viewBox = '0 0 24 24') {
  return h(
    'svg',
    {
      width: size,
      height: size,
      viewBox,
      fill: 'none',
      stroke: 'currentColor',
      'stroke-width': '1.8',
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
    },
    paths.map(d => (typeof d === 'string' ? h('path', { d }) : h(d.t, d.a)))
  );
}

const ICONS = {
  rss: (h, s = 20) => makeSvg(h, ['M4 11a9 9 0 0 1 9 9', 'M4 4a16 16 0 0 1 16 16', { t: 'circle', a: { cx: 5, cy: 19, r: 1.4, fill: 'currentColor', stroke: 'none' } }], s),
  history: (h, s = 15) => makeSvg(h, ['M3 12a9 9 0 1 0 3-6.7L3 8', 'M3 3v5h5', 'M12 7v5l3 2'], s),
  bell: (h, s = 15) => makeSvg(h, ['M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9', 'M13.73 21a2 2 0 0 1-3.46 0'], s),
  sliders: (h, s = 15) => makeSvg(h, ['M4 21v-7', 'M4 10V3', 'M12 21v-9', 'M12 8V3', 'M20 21v-5', 'M20 12V3', 'M1 14h6', 'M9 8h6', 'M17 16h6'], s),
  refresh: (h, s = 16) => makeSvg(h, ['M21 12a9 9 0 1 1-2.64-6.36', 'M21 3v6h-6'], s),
  close: (h, s = 16) => makeSvg(h, ['M18 6 6 18', 'M6 6l12 12'], s),
  film: (h, s = 13) => makeSvg(h, [{ t: 'rect', a: { x: 2, y: 4, width: 20, height: 16, rx: 2 } }, 'M7 4v16', 'M17 4v16', 'M2 12h20'], s),
  source: (h, s = 13) => makeSvg(h, ['M4 11a9 9 0 0 1 9 9', 'M4 4a16 16 0 0 1 16 16', { t: 'circle', a: { cx: 5, cy: 19, r: 1.5 } }], s),
  clock: (h, s = 13) => makeSvg(h, [{ t: 'circle', a: { cx: 12, cy: 12, r: 9 } }, 'M12 7v5l3 2'], s),
  cal: (h, s = 13) => makeSvg(h, [{ t: 'rect', a: { x: 3, y: 4, width: 18, height: 18, rx: 2 } }, 'M16 2v4', 'M8 2v4', 'M3 10h18'], s),
  more: (h, s = 15) => makeSvg(h, [{ t: 'circle', a: { cx: 5, cy: 12, r: 1.5, fill: 'currentColor', stroke: 'none' } }, { t: 'circle', a: { cx: 12, cy: 12, r: 1.5, fill: 'currentColor', stroke: 'none' } }, { t: 'circle', a: { cx: 19, cy: 12, r: 1.5, fill: 'currentColor', stroke: 'none' } }], s),
  play: (h, s = 14) => makeSvg(h, ['M6 4l14 8-14 8V4z'], s),
  check: (h, s = 12) => makeSvg(h, ['M20 6 9 17l-5-5'], s),
  trash: (h, s = 14) => makeSvg(h, ['M3 6h18', 'M8 6V4h8v2', 'M19 6l-1 14H6L5 6'], s),
  ban: (h, s = 14) => makeSvg(h, [{ t: 'circle', a: { cx: 12, cy: 12, r: 9 } }, 'M5.6 5.6l12.8 12.8'], s),
  plus: (h, s = 14) => makeSvg(h, ['M12 5v14', 'M5 12h14'], s),
  chart: (h, s = 15) => makeSvg(h, ['M18 20V10', 'M12 20V4', 'M6 20v-6'], s),
};

const GROUP_BADGE = {
  douban: { label: '豆', bg: '#00B51D' },
  tencent: { label: '腾', bg: '#FF6A00' },
  youku: { label: '优', bg: '#0B84FF' },
  iqiyi: { label: '爱', bg: '#00BE06' },
  mango: { label: '芒', bg: '#F59E0B' },
  anime: { label: '番', bg: '#EC4899' },
};

const STATUS_META = {
  subscribed: { label: '已订阅', cls: 'has-badge-subscribed' },
  dry_run: { label: '试跑命中', cls: 'has-badge-dry_run' },
  emby_exists: { label: '库中已有', cls: 'has-badge-emby_exists' },
  sub_exists: { label: '订阅已有', cls: 'has-badge-sub_exists' },
  filtered: { label: '被过滤', cls: 'has-badge-filtered' },
  unrecognized: { label: '未识别', cls: 'has-badge-unrecognized' },
  failed: { label: '异常', cls: 'has-badge-failed' },
};

async function createShellComponent(defaultTab) {
  const Vue = await loadVue();
  const { defineComponent, h, ref, reactive, computed, watch, onMounted, onUnmounted } = Vue;

  return defineComponent({
    name: defaultTab === 'config' ? 'HotAutoSubscribeConfig' : 'HotAutoSubscribePage',
    props: {
      api: { type: Object, required: true },
      initialConfig: { type: Object, default: null },
      show_switch: { type: Boolean, default: true },
    },
    emits: ['close', 'switch', 'save', 'action'],
    setup(props, { emit }) {
      injectStyle();

      const activeTab = ref(defaultTab);
      const toast = reactive({ show: false, text: '', err: false });
      let toastTimer = null;
      function showToast(text, err = false) {
        toast.text = text;
        toast.err = !!err;
        toast.show = true;
        if (toastTimer) clearTimeout(toastTimer);
        toastTimer = setTimeout(() => { toast.show = false; }, 2800);
      }

      // Shared running & meta state
      const running = ref(false);
      const runningGroup = ref(null);
      const version = ref('2.0.0');
      const groups = ref([]);
      const overview = ref({
        enabled_groups: 0,
        total_groups: 6,
        enabled_sources: 0,
        total_sources: 16,
        counts: { all: 0, subscribed: 0, emby_exists: 0, sub_exists: 0, filtered: 0, unrecognized: 0, dry_run: 0, failed: 0 },
      });

      // History tab state
      const histStatus = ref('all');
      const histGroup = ref('all');
      const histKeyword = ref('');
      const histPage = ref(1);
      const histPages = ref(1);
      const histTotal = ref(0);
      const histItems = ref([]);
      const histCounts = ref({ all: 0, subscribed: 0, emby_exists: 0, sub_exists: 0, filtered: 0, unrecognized: 0, dry_run: 0, failed: 0 });
      const jumpPage = ref('1');
      const multiSelect = ref(false);
      const selectedUids = ref(new Set());
      const openMenuUid = ref(null);
      const failedPosters = ref(new Set());

      // Manage tab state
      const manageSubTab = ref('subs');
      const subsList = ref([]);
      const subsSearch = ref('');
      const blocklist = ref([]);
      const newBlockTitle = ref('');

      // Config tab state
      const cfgNav = ref('global');
      const saving = ref(false);
      const form = ref(null);

      let pollTimer = null;
      let searchDebounce = null;

      async function loadConfig() {
        try {
          const res = await props.api.get('plugin/HotAutoSubscribe/config');
          if (!res) return;
          groups.value = res.groups || [];
          overview.value = res.overview || overview.value;
          version.value = res.version || '2.0.0';
          running.value = !!(res.overview && res.overview.running);
          runningGroup.value = (res.overview && res.overview.running_group) || null;
          form.value = JSON.parse(JSON.stringify(res.config || {}));
        } catch (e) {
          showToast('读取配置失败：' + (e.message || e), true);
        }
      }

      async function loadHistory() {
        try {
          const res = await props.api.get('plugin/HotAutoSubscribe/history', {
            params: {
              status: histStatus.value,
              group: histGroup.value,
              keyword: histKeyword.value,
              page: histPage.value,
              page_size: 12,
            },
          });
          if (!res) return;
          histItems.value = res.items || [];
          histTotal.value = res.total || 0;
          histPages.value = res.pages || 1;
          histPage.value = res.page || 1;
          jumpPage.value = String(histPage.value);
          histCounts.value = res.counts || histCounts.value;
          running.value = !!res.running;
          runningGroup.value = res.running_group || null;
        } catch (e) {
          showToast('加载订阅历史失败：' + (e.message || e), true);
        }
      }

      async function loadSubscribes() {
        try {
          const res = await props.api.get('plugin/HotAutoSubscribe/subscribes', {
            params: { keyword: subsSearch.value },
          });
          if (!res) return;
          subsList.value = res.subscribes || [];
          blocklist.value = res.blocklist || [];
        } catch (e) {
          showToast('加载订阅管理失败：' + (e.message || e), true);
        }
      }

      async function refreshAll() {
        openMenuUid.value = null;
        await loadConfig();
        if (activeTab.value === 'history') await loadHistory();
        if (activeTab.value === 'manage') await loadSubscribes();
      }

      async function saveConfig() {
        if (!form.value || saving.value) return;
        saving.value = true;
        try {
          const payload = JSON.parse(JSON.stringify(form.value));
          const res = await props.api.post('plugin/HotAutoSubscribe/config', payload);
          if (res && res.success) {
            form.value = JSON.parse(JSON.stringify(res.config || form.value));
            showToast('配置已保存');
            await loadConfig();
            if (payload.onlyonce) {
              running.value = true;
              startPolling();
            }
          } else {
            showToast((res && res.message) || '保存失败', true);
          }
        } catch (e) {
          showToast('保存失败：' + (e.message || e), true);
        } finally {
          saving.value = false;
        }
      }

      async function triggerRun(groupKey = null, dryRun = null) {
        try {
          const res = await props.api.post('plugin/HotAutoSubscribe/run', { group: groupKey, dry_run: dryRun });
          if (res && res.success) {
            running.value = true;
            runningGroup.value = groupKey || 'all';
            showToast(res.message || '已启动巡检');
            startPolling();
          } else {
            showToast((res && res.message) || '启动失败', true);
          }
        } catch (e) {
          showToast('触发运行失败：' + (e.message || e), true);
        }
      }

      function startPolling() {
        if (pollTimer) clearInterval(pollTimer);
        pollTimer = setInterval(async () => {
          await loadHistory();
          await loadConfig();
          if (!running.value) {
            clearInterval(pollTimer);
            pollTimer = null;
          }
        }, 4000);
      }

      async function deleteHistoryUids(uids) {
        if (!uids || !uids.length) return;
        try {
          const res = await props.api.post('plugin/HotAutoSubscribe/history/delete', { uids });
          if (res && res.success) {
            selectedUids.value = new Set();
            openMenuUid.value = null;
            showToast('已删除记录');
            await loadHistory();
            await loadConfig();
          }
        } catch (e) {
          showToast('删除失败：' + (e.message || e), true);
        }
      }

      async function manualSubscribe(item) {
        openMenuUid.value = null;
        try {
          const res = await props.api.post('plugin/HotAutoSubscribe/history/subscribe', {
            uid: item.uid,
            title: item.title,
            tmdb_id: item.tmdb_id,
            mtype: item.mtype,
            season: item.season,
            year: item.year,
          });
          if (res && res.success) {
            showToast(res.message || '已添加订阅');
            await loadHistory();
          } else {
            showToast((res && res.message) || '添加订阅失败', true);
          }
        } catch (e) {
          showToast('订阅异常：' + (e.message || e), true);
        }
      }

      async function addBlock(title, tmdb_id = null) {
        openMenuUid.value = null;
        const clean = (title || '').trim();
        if (!clean && !tmdb_id) return;
        try {
          const res = await props.api.post('plugin/HotAutoSubscribe/blocklist', {
            action: 'add',
            title: clean,
            tmdb_id,
          });
          if (res && res.success) {
            blocklist.value = res.blocklist || blocklist.value;
            newBlockTitle.value = '';
            showToast(res.message || '已加入屏蔽名单');
          }
        } catch (e) {
          showToast('操作失败：' + (e.message || e), true);
        }
      }

      async function removeBlock(entry) {
        try {
          const res = await props.api.post('plugin/HotAutoSubscribe/blocklist', {
            action: 'remove',
            title: entry.title,
            tmdb_id: entry.tmdb_id,
          });
          if (res && res.success) {
            blocklist.value = res.blocklist || [];
            showToast('已取消屏蔽');
          }
        } catch (e) {
          showToast('操作失败：' + (e.message || e), true);
        }
      }

      async function deleteActiveSub(sub) {
        try {
          const res = await props.api.post('plugin/HotAutoSubscribe/subscribes/delete', { id: sub.id });
          if (res && res.success) {
            showToast(res.message || '已删除订阅');
            await loadSubscribes();
          } else {
            showToast((res && res.message) || '删除失败', true);
          }
        } catch (e) {
          showToast('删除异常：' + (e.message || e), true);
        }
      }

      function toggleSelect(uid) {
        const next = new Set(selectedUids.value);
        if (next.has(uid)) next.delete(uid);
        else next.add(uid);
        selectedUids.value = next;
      }

      function selectAllPage() {
        const next = new Set(selectedUids.value);
        const allOn = histItems.value.length > 0 && histItems.value.every(it => next.has(it.uid));
        if (allOn) {
          histItems.value.forEach(it => next.delete(it.uid));
        } else {
          histItems.value.forEach(it => next.add(it.uid));
        }
        selectedUids.value = next;
      }

      function onDocClick() {
        if (openMenuUid.value) openMenuUid.value = null;
      }

      watch(activeTab, tab => {
        openMenuUid.value = null;
        if (tab === 'history') loadHistory();
        else if (tab === 'manage') loadSubscribes();
        else if (tab === 'config') loadConfig();
      });

      watch([histStatus, histGroup], () => {
        histPage.value = 1;
        loadHistory();
      });

      function onSearchInput(val) {
        histKeyword.value = val;
        if (searchDebounce) clearTimeout(searchDebounce);
        searchDebounce = setTimeout(() => {
          histPage.value = 1;
          loadHistory();
        }, 300);
      }

      onMounted(async () => {
        if (typeof document !== 'undefined') document.addEventListener('click', onDocClick);
        await loadConfig();
        if (activeTab.value === 'history') await loadHistory();
        else if (activeTab.value === 'manage') await loadSubscribes();
        if (running.value) startPolling();
      });

      onUnmounted(() => {
        if (typeof document !== 'undefined') document.removeEventListener('click', onDocClick);
        if (pollTimer) clearInterval(pollTimer);
        if (searchDebounce) clearTimeout(searchDebounce);
        if (toastTimer) clearTimeout(toastTimer);
      });

      // ---------- UI Render Helpers ----------

      function renderSwitch(val, onToggle) {
        return h('button', {
          type: 'button',
          class: ['has-switch', val ? 'on' : ''],
          role: 'switch',
          'aria-checked': !!val,
          onClick: () => onToggle(!val),
        }, [h('span', { class: 'has-switch-knob' })]);
      }

      function renderHeader() {
        return h('div', { class: 'has-header' }, [
          h('div', { class: 'has-header-left' }, [
            h('div', { class: 'has-brand-icon' }, [ICONS.rss(h, 20)]),
            h('div', null, [
              h('div', { class: 'has-breadcrumb' }, 'MoviePilot › 插件'),
              h('div', { class: 'has-title-row' }, [
                h('span', { class: 'has-title' }, '热播自动订阅'),
                h('span', { class: 'has-ver' }, 'v' + version.value),
                running.value
                  ? h('span', { class: 'has-running-pill' }, [h('span', { class: 'has-dot-pulse' }), '巡检中'])
                  : null,
              ]),
            ]),
          ]),
          h('div', { class: 'has-header-actions' }, [
            h('button', { type: 'button', class: 'has-icon-btn', title: '刷新', onClick: refreshAll }, [ICONS.refresh(h, 16)]),
            h('button', { type: 'button', class: 'has-icon-btn', title: '关闭', onClick: () => emit('close') }, [ICONS.close(h, 16)]),
          ]),
        ]);
      }

      function renderTabs() {
        const tabs = [
          { key: 'history', label: '订阅历史', icon: ICONS.history },
          { key: 'manage', label: '订阅管理', icon: ICONS.bell },
          { key: 'config', label: '订阅配置', icon: ICONS.sliders },
        ];
        return h('nav', { class: 'has-tabs' }, tabs.map(t =>
          h('button', {
            key: t.key,
            type: 'button',
            class: ['has-tab', activeTab.value === t.key ? 'active' : ''],
            onClick: () => { activeTab.value = t.key; },
          }, [t.icon(h, 15), h('span', null, t.label)])
        ));
      }

      function renderHistoryTab() {
        const c = histCounts.value || {};
        const kpis = [
          { key: 'subscribed', label: '已订阅', val: c.subscribed || 0, cls: 'kpi-green' },
          { key: 'emby_exists', label: '媒体库已存在', val: c.emby_exists || 0, cls: 'kpi-blue' },
          { key: 'sub_exists', label: '订阅已存在', val: c.sub_exists || 0, cls: 'kpi-slate' },
          { key: 'filtered', label: '被过滤', val: c.filtered || 0, cls: 'kpi-amber' },
          { key: 'unrecognized', label: '未识别', val: c.unrecognized || 0, cls: 'kpi-gray' },
          { key: (c.dry_run || 0) > 0 ? 'dry_run' : 'failed', label: (c.dry_run || 0) > 0 ? '试跑命中' : '异常', val: (c.dry_run || 0) > 0 ? (c.dry_run || 0) : (c.failed || 0), cls: (c.dry_run || 0) > 0 ? 'kpi-blue' : 'kpi-rose' },
        ];

        const pageNums = [];
        const totalP = histPages.value;
        const curP = histPage.value;
        for (let p = 1; p <= totalP; p++) {
          if (p === 1 || p === totalP || (p >= curP - 1 && p <= curP + 1)) pageNums.push(p);
          else if (pageNums[pageNums.length - 1] !== '...') pageNums.push('...');
        }

        return h('div', { class: 'has-body' }, [
          // KPI Row
          h('div', { class: 'has-kpi-grid' }, kpis.map(k =>
            h('button', {
              key: k.key + k.label,
              type: 'button',
              class: ['has-kpi', k.cls, histStatus.value === k.key ? 'active' : ''],
              onClick: () => { histStatus.value = histStatus.value === k.key ? 'all' : k.key; },
            }, [
              h('div', { class: 'has-kpi-val' }, String(k.val)),
              h('div', { class: 'has-kpi-label' }, k.label),
            ])
          )),

          // Filter & Action Toolbar
          h('div', { class: 'has-toolbar' }, [
            h('div', { class: 'has-toolbar-group' }, [
              h('select', {
                class: 'has-select',
                value: histGroup.value,
                onChange: e => { histGroup.value = e.target.value; },
              }, [
                h('option', { value: 'all' }, '全部平台'),
                ...groups.value.map(g => h('option', { key: g.key, value: g.key }, g.title)),
              ]),
              h('input', {
                class: 'has-input',
                style: 'width: 200px;',
                placeholder: '搜索片名、榜单或说明...',
                value: histKeyword.value,
                onInput: e => onSearchInput(e.target.value),
              }),
              (histStatus.value !== 'all' || histGroup.value !== 'all' || histKeyword.value)
                ? h('button', {
                    type: 'button',
                    class: 'has-btn',
                    onClick: () => { histStatus.value = 'all'; histGroup.value = 'all'; histKeyword.value = ''; histPage.value = 1; loadHistory(); },
                  }, '重置筛选')
                : null,
            ]),
            h('div', { class: 'has-toolbar-group' }, [
              multiSelect.value
                ? [
                    h('button', { type: 'button', class: 'has-btn', onClick: selectAllPage }, '全选本页'),
                    h('button', {
                      type: 'button',
                      class: 'has-btn has-btn-danger',
                      disabled: selectedUids.value.size === 0,
                      onClick: () => deleteHistoryUids(Array.from(selectedUids.value)),
                    }, [ICONS.trash(h, 14), `删除 (${selectedUids.value.size})`]),
                    h('button', { type: 'button', class: 'has-btn', onClick: () => { multiSelect.value = false; selectedUids.value = new Set(); } }, '取消'),
                  ]
                : [
                    h('button', {
                      type: 'button',
                      class: 'has-btn has-btn-soft',
                      disabled: running.value,
                      onClick: () => triggerRun(null, true),
                    }, [ICONS.play(h, 13), '试跑一次']),
                    h('button', {
                      type: 'button',
                      class: 'has-btn has-btn-primary',
                      disabled: running.value,
                      onClick: () => triggerRun(null, false),
                    }, [ICONS.play(h, 13), '立即巡检']),
                    h('button', { type: 'button', class: 'has-btn', onClick: () => { multiSelect.value = true; } }, '多选'),
                  ],
            ]),
          ]),

          // 4-Column Poster Cards
          histItems.value.length === 0
            ? h('div', { class: 'has-empty' }, '暂无匹配的历史记录，可点击上方「试跑一次」或「立即巡检」拉取最新热播榜')
            : h('div', { class: 'has-card-grid' }, histItems.value.map(item => {
                const stMeta = STATUS_META[item.status] || { label: item.status || '未知', cls: 'has-badge-sub_exists' };
                const isSel = selectedUids.value.has(item.uid);
                const showImg = item.poster && !failedPosters.value.has(item.uid);
                return h('div', {
                  key: item.uid,
                  class: ['has-media-card', isSel ? 'selected' : ''],
                  onClick: multiSelect.value ? () => toggleSelect(item.uid) : undefined,
                  style: multiSelect.value ? 'cursor: pointer;' : '',
                }, [
                  // Poster
                  h('div', { class: 'has-poster-wrap' }, [
                    showImg
                      ? h('img', {
                          class: 'has-poster-img',
                          src: item.poster,
                          loading: 'lazy',
                          referrerpolicy: 'no-referrer',
                          onError: () => {
                            const next = new Set(failedPosters.value);
                            next.add(item.uid);
                            failedPosters.value = next;
                          },
                        })
                      : ICONS.film(h, 24),
                    h('span', { class: ['has-poster-badge', stMeta.cls] }, stMeta.label),
                  ]),
                  // Details
                  h('div', { class: 'has-card-info' }, [
                    h('div', { class: 'has-card-title', title: item.display_title || item.title }, item.display_title || item.title),
                    h('div', { class: 'has-meta-line' }, [
                      ICONS.film(h, 12),
                      h('span', null, item.mtype === 'movie' ? '电影' : '电视剧'),
                      item.vote ? h('span', { class: 'has-vote-pill' }, '★ ' + item.vote) : null,
                    ]),
                    h('div', { class: 'has-meta-line', title: item.source }, [
                      ICONS.source(h, 12),
                      h('span', null, item.source || '-'),
                    ]),
                    h('div', { class: 'has-meta-line' }, [
                      ICONS.clock(h, 12),
                      h('span', null, (item.time || '').slice(0, 16)),
                    ]),
                    h('div', { class: 'has-meta-line' }, [
                      ICONS.cal(h, 12),
                      h('span', null, item.year ? item.year + ' 年' : '年份未知'),
                    ]),
                    h('div', { class: 'has-card-footer' }, [
                      h('span', { class: 'has-reason', title: item.reason }, item.reason || ''),
                      !multiSelect.value
                        ? h('button', {
                            type: 'button',
                            class: 'has-more-btn',
                            onClick: e => {
                              e.stopPropagation();
                              openMenuUid.value = openMenuUid.value === item.uid ? null : item.uid;
                            },
                          }, [ICONS.more(h, 14)])
                        : null,
                    ]),
                  ]),
                  // Multi-select checkbox
                  multiSelect.value
                    ? h('div', { class: ['has-check-box', isSel ? 'checked' : ''] }, isSel ? [ICONS.check(h, 12)] : [])
                    : null,
                  // Action popover
                  openMenuUid.value === item.uid
                    ? h('div', { class: 'has-popover', onClick: e => e.stopPropagation() }, [
                        item.status !== 'subscribed'
                          ? h('button', { type: 'button', class: 'has-pop-item', onClick: () => manualSubscribe(item) }, [ICONS.plus(h, 13), '手动订阅'])
                          : null,
                        h('button', { type: 'button', class: 'has-pop-item', onClick: () => addBlock(item.title, item.tmdb_id) }, [ICONS.ban(h, 13), '永久屏蔽']),
                        h('button', { type: 'button', class: 'has-pop-item danger', onClick: () => deleteHistoryUids([item.uid]) }, [ICONS.trash(h, 13), '删除记录']),
                      ])
                    : null,
                ]);
              })),

          // Pagination
          histTotal.value > 0
            ? h('div', { class: 'has-pager' }, [
                h('button', {
                  type: 'button',
                  class: 'has-page-btn',
                  disabled: histPage.value <= 1,
                  onClick: () => { histPage.value--; loadHistory(); },
                }, '‹'),
                ...pageNums.map((p, i) =>
                  p === '...'
                    ? h('span', { key: 'e' + i, style: 'padding:0 4px;color:var(--has-text-3);' }, '…')
                    : h('button', {
                        key: 'p' + p,
                        type: 'button',
                        class: ['has-page-btn', histPage.value === p ? 'active' : ''],
                        onClick: () => { histPage.value = p; loadHistory(); },
                      }, String(p))
                ),
                h('button', {
                  type: 'button',
                  class: 'has-page-btn',
                  disabled: histPage.value >= histPages.value,
                  onClick: () => { histPage.value++; loadHistory(); },
                }, '›'),
                h('input', {
                  class: 'has-input',
                  style: 'width: 60px; height: 32px; margin-left: 6px; text-align: center;',
                  value: jumpPage.value,
                  onInput: e => { jumpPage.value = e.target.value; },
                  onKeyup: e => {
                    if (e.key === 'Enter') {
                      const n = parseInt(jumpPage.value, 10);
                      if (n >= 1 && n <= histPages.value) { histPage.value = n; loadHistory(); }
                    }
                  },
                }),
                h('button', {
                  type: 'button',
                  class: 'has-page-btn',
                  onClick: () => {
                    const n = parseInt(jumpPage.value, 10);
                    if (n >= 1 && n <= histPages.value) { histPage.value = n; loadHistory(); }
                  },
                }, '跳转'),
                h('span', { style: 'margin-left:auto;font-size:12px;color:var(--has-text-3);' }, `共 ${histTotal.value} 条`),
              ])
            : null,
        ]);
      }

      function renderManageTab() {
        return h('div', { class: 'has-body' }, [
          h('div', { class: 'has-toolbar' }, [
            h('div', { class: 'has-toolbar-group' }, [
              h('button', {
                type: 'button',
                class: ['has-btn', manageSubTab.value === 'subs' ? 'has-btn-primary' : ''],
                onClick: () => { manageSubTab.value = 'subs'; loadSubscribes(); },
              }, `本插件活跃订阅 (${subsList.value.length})`),
              h('button', {
                type: 'button',
                class: ['has-btn', manageSubTab.value === 'block' ? 'has-btn-primary' : ''],
                onClick: () => { manageSubTab.value = 'block'; loadSubscribes(); },
              }, `永久屏蔽名单 (${blocklist.value.length})`),
            ]),
            manageSubTab.value === 'subs'
              ? h('input', {
                  class: 'has-input',
                  style: 'width: 220px;',
                  placeholder: '搜索已订阅片名...',
                  value: subsSearch.value,
                  onInput: e => { subsSearch.value = e.target.value; loadSubscribes(); },
                })
              : h('div', { class: 'has-toolbar-group' }, [
                  h('input', {
                    class: 'has-input',
                    style: 'width: 220px;',
                    placeholder: '输入片名加入永久屏蔽...',
                    value: newBlockTitle.value,
                    onInput: e => { newBlockTitle.value = e.target.value; },
                    onKeyup: e => { if (e.key === 'Enter') addBlock(newBlockTitle.value); },
                  }),
                  h('button', {
                    type: 'button',
                    class: 'has-btn has-btn-primary',
                    onClick: () => addBlock(newBlockTitle.value),
                  }, [ICONS.ban(h, 13), '添加屏蔽']),
                ]),
          ]),

          manageSubTab.value === 'subs'
            ? (subsList.value.length === 0
                ? h('div', { class: 'has-empty' }, '暂无由「热播自动订阅」创建的活跃订阅')
                : h('div', { class: 'has-card-grid' }, subsList.value.map(sub => {
                    const done = Math.max(0, (sub.total_episode || 0) - (sub.lack_episode || 0));
                    return h('div', { key: sub.id, class: 'has-media-card' }, [
                      h('div', { class: 'has-poster-wrap' }, [
                        sub.poster
                          ? h('img', { class: 'has-poster-img', src: sub.poster, loading: 'lazy', referrerpolicy: 'no-referrer' })
                          : ICONS.film(h, 24),
                        h('span', { class: 'has-poster-badge has-badge-subscribed' }, sub.season ? `S${String(sub.season).padStart(2, '0')}` : '电影'),
                      ]),
                      h('div', { class: 'has-card-info' }, [
                        h('div', { class: 'has-card-title', title: sub.name }, sub.name),
                        h('div', { class: 'has-meta-line' }, [ICONS.film(h, 12), h('span', null, sub.type || '-')]),
                        sub.total_episode
                          ? h('div', { class: 'has-meta-line' }, [ICONS.chart(h, 12), h('span', null, `进度 ${done} / ${sub.total_episode} 集`)])
                          : null,
                        h('div', { class: 'has-meta-line' }, [ICONS.cal(h, 12), h('span', null, sub.year || '-')]),
                        h('div', { class: 'has-card-footer' }, [
                          h('span', { class: 'has-reason' }, (sub.date || '').slice(0, 10)),
                          h('button', {
                            type: 'button',
                            class: 'has-btn has-btn-danger',
                            style: 'height: 24px; padding: 0 8px; font-size: 11px;',
                            onClick: () => deleteActiveSub(sub),
                          }, '删除'),
                        ]),
                      ]),
                    ]);
                  })))
            : (blocklist.value.length === 0
                ? h('div', { class: 'has-empty' }, '屏蔽名单为空，可在订阅历史卡片右上角菜单中一键永久屏蔽不想追的作品')
                : h('div', { class: 'has-group-card' }, blocklist.value.map(b =>
                    h('div', { key: b.title + String(b.tmdb_id || ''), class: 'has-row' }, [
                      h('div', null, [
                        h('div', { class: 'has-row-label' }, b.title),
                        h('div', { class: 'has-row-desc' }, (b.tmdb_id ? `TMDB #${b.tmdb_id} · ` : '') + (b.time || '')),
                      ]),
                      h('button', {
                        type: 'button',
                        class: 'has-btn',
                        onClick: () => removeBlock(b),
                      }, '取消屏蔽'),
                    ])
                  ))),
        ]);
      }

      function renderGlobalConfig(f) {
        return [
          h('div', { class: 'has-section-head' }, [
            h('div', null, [
              h('div', { class: 'has-section-title' }, [ICONS.sliders(h, 16), '全局设置']),
              h('div', { class: 'has-section-sub' }, '插件总开关、默认筛选阈值与订阅归属，作用于所有来源'),
            ]),
          ]),
          // 1. 运行
          h('div', { class: 'has-group-card' }, [
            h('div', { class: 'has-group-card-title' }, '1. 运行'),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '启用插件'), h('div', { class: 'has-row-desc' }, '总开关，关闭后所有定时巡检停止')]),
              renderSwitch(f.enabled, v => { f.enabled = v; }),
            ]),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '运行通知'), h('div', { class: 'has-row-desc' }, '新增订阅后发送消息通知')]),
              renderSwitch(f.notify, v => { f.notify = v; }),
            ]),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '试跑模式（只记录不建单）'), h('div', { class: 'has-row-desc' }, '开启后仅模拟筛选与入库核验，不写入实际订阅')]),
              renderSwitch(f.dry_run, v => { f.dry_run = v; }),
            ]),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '定时执行 Cron'), h('div', { class: 'has-row-desc' }, '默认每天 08:30 自动巡检')]),
              h('input', {
                class: 'has-input',
                style: 'width: 190px;',
                value: f.cron || '',
                placeholder: '30 8 * * *',
                onInput: e => { f.cron = e.target.value; },
              }),
            ]),
          ]),
          // 2. 订阅与默认过滤
          h('div', { class: 'has-group-card' }, [
            h('div', { class: 'has-group-card-title' }, '2. 订阅与默认筛选'),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '订阅用户名'), h('div', { class: 'has-row-desc' }, '订阅记录归属的用户名，用于订阅管理归类')]),
              h('input', {
                class: 'has-input',
                style: 'width: 190px;',
                value: f.username || '',
                onInput: e => { f.username = e.target.value; },
              }),
            ]),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '媒体库已存在仍订阅'), h('div', { class: 'has-row-desc' }, '关闭时严格跳过 Emby 已完整入库的影视')]),
              renderSwitch(f.allow_emby_exists, v => { f.allow_emby_exists = v; }),
            ]),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '无评分新剧放行'), h('div', { class: 'has-row-desc' }, '刚开播暂无评分的热播新剧不因最低评分被误杀')]),
              renderSwitch(f.allow_unrated, v => { f.allow_unrated = v; }),
            ]),
            h('div', { class: 'has-field-grid' }, [
              h('div', { class: 'has-field' }, [
                h('label', null, '每榜默认条数（1-50）'),
                h('input', { class: 'has-input', type: 'number', value: f.limit_per_source ?? 15, onInput: e => { f.limit_per_source = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, '默认最低评分（留空不限）'),
                h('input', { class: 'has-input', type: 'number', step: '0.1', placeholder: '如 6.5', value: f.min_vote ?? '', onInput: e => { f.min_vote = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, '默认最早年份'),
                h('input', { class: 'has-input', type: 'number', placeholder: '如 2025', value: f.min_year ?? '', onInput: e => { f.min_year = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, '默认最晚年份（留空不限）'),
                h('input', { class: 'has-input', type: 'number', placeholder: '留空不限', value: f.max_year ?? '', onInput: e => { f.max_year = e.target.value; } }),
              ]),
              h('div', { class: 'has-field full' }, [
                h('label', null, '全局排除关键词（逗号分隔）'),
                h('input', { class: 'has-input', placeholder: '先导片,幕后,花絮,演唱会,晚会', value: f.exclude_keywords || '', onInput: e => { f.exclude_keywords = e.target.value; } }),
              ]),
            ]),
          ]),
          // 3. 一次性维护
          h('div', { class: 'has-group-card' }, [
            h('div', { class: 'has-group-card-title' }, '3. 一次性维护'),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '保存后立即运行一次'), h('div', { class: 'has-row-desc' }, '保存后立即巡检所有已启用来源，随后自动复位')]),
              renderSwitch(f.onlyonce, v => { f.onlyonce = v; }),
            ]),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, '清空历史记录'), h('div', { class: 'has-row-desc' }, '保存后清空全部订阅历史，随后自动复位')]),
              renderSwitch(f.clear_history, v => { f.clear_history = v; }),
            ]),
          ]),
        ];
      }

      function renderGroupConfig(f, grp) {
        if (!f.group_configs) f.group_configs = {};
        if (!f.group_configs[grp.key]) {
          f.group_configs[grp.key] = { enabled: true, sources: grp.sources.map(s => s.key), limit: '', min_year: '', max_year: '', min_vote: '', allow_unrated: null, exclude_keywords: '' };
        }
        const gc = f.group_configs[grp.key];
        const badge = GROUP_BADGE[grp.key] || { label: grp.title[0], bg: '#2563eb' };

        function toggleSubSource(sk) {
          const arr = Array.isArray(gc.sources) ? [...gc.sources] : [];
          const i = arr.indexOf(sk);
          if (i >= 0) arr.splice(i, 1);
          else arr.push(sk);
          gc.sources = arr;
        }

        const unratedVal = gc.allow_unrated === null || gc.allow_unrated === undefined ? 'inherit' : (gc.allow_unrated ? 'true' : 'false');

        return [
          h('div', { class: 'has-section-head' }, [
            h('div', null, [
              h('div', { class: 'has-section-title' }, [
                h('span', { class: 'has-nav-badge', style: `background:${badge.bg}` }, badge.label),
                grp.title,
              ]),
              h('div', { class: 'has-section-sub' }, grp.desc),
            ]),
            h('button', {
              type: 'button',
              class: 'has-btn has-btn-soft',
              disabled: running.value,
              onClick: () => triggerRun(grp.key, null),
            }, [ICONS.play(h, 13), '运行此分组']),
          ]),
          // 1. 启用与子榜单
          h('div', { class: 'has-group-card' }, [
            h('div', { class: 'has-group-card-title' }, '1. 开关与子榜单选择'),
            h('div', { class: 'has-row' }, [
              h('div', null, [h('div', { class: 'has-row-label' }, `启用 ${grp.title}`), h('div', { class: 'has-row-desc' }, '关闭后定时巡检跳过该平台所有子榜单')]),
              renderSwitch(gc.enabled, v => { gc.enabled = v; }),
            ]),
            h('div', { class: 'has-chip-list' }, grp.sources.map(s => {
              const on = (gc.sources || []).includes(s.key);
              return h('button', {
                key: s.key,
                type: 'button',
                class: ['has-chip', on ? 'on' : ''],
                onClick: () => toggleSubSource(s.key),
              }, [
                on ? ICONS.check(h, 13) : null,
                h('span', null, s.title),
              ]);
            })),
          ]),
          // 2. 独立过滤覆盖
          h('div', { class: 'has-group-card' }, [
            h('div', { class: 'has-group-card-title' }, '2. 独立过滤覆盖（留空继承全局）'),
            h('div', { class: 'has-field-grid' }, [
              h('div', { class: 'has-field' }, [
                h('label', null, `每榜条数上限（全局：${f.limit_per_source || 15}）`),
                h('input', { class: 'has-input', type: 'number', placeholder: '留空继承全局', value: gc.limit ?? '', onInput: e => { gc.limit = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, `最低评分（全局：${f.min_vote || '不限'}）`),
                h('input', { class: 'has-input', type: 'number', step: '0.1', placeholder: '留空继承全局', value: gc.min_vote ?? '', onInput: e => { gc.min_vote = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, `最早年份（全局：${f.min_year || '不限'}）`),
                h('input', { class: 'has-input', type: 'number', placeholder: '留空继承全局', value: gc.min_year ?? '', onInput: e => { gc.min_year = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, `最晚年份（全局：${f.max_year || '不限'}）`),
                h('input', { class: 'has-input', type: 'number', placeholder: '留空继承全局', value: gc.max_year ?? '', onInput: e => { gc.max_year = e.target.value; } }),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, '无评分新剧策略'),
                h('select', {
                  class: 'has-select',
                  value: unratedVal,
                  onChange: e => {
                    const v = e.target.value;
                    gc.allow_unrated = v === 'inherit' ? null : (v === 'true');
                  },
                }, [
                  h('option', { value: 'inherit' }, '继承全局设置'),
                  h('option', { value: 'true' }, '放行无评分新剧'),
                  h('option', { value: 'false' }, '过滤无评分条目'),
                ]),
              ]),
              h('div', { class: 'has-field' }, [
                h('label', null, '额外排除关键词（叠加全局）'),
                h('input', { class: 'has-input', placeholder: '逗号分隔，可选', value: gc.exclude_keywords || '', onInput: e => { gc.exclude_keywords = e.target.value; } }),
              ]),
            ]),
          ]),
        ];
      }

      function renderConfigTab() {
        const f = form.value;
        if (!f) return h('div', { class: 'has-body' });

        const gcMap = f.group_configs || {};
        const enabledGroups = groups.value.filter(g => gcMap[g.key] && gcMap[g.key].enabled).length;
        const enabledSubs = groups.value.reduce((acc, g) => {
          const gc = gcMap[g.key];
          return acc + (gc && gc.enabled ? (gc.sources || []).length : 0);
        }, 0);
        const curGrp = groups.value.find(g => g.key === cfgNav.value);
        const oc = (overview.value && overview.value.counts) || {};

        return h('div', { class: 'has-body' }, [
          h('div', { class: 'has-cfg-layout' }, [
            // Left Sidebar
            h('aside', { class: 'has-cfg-nav' }, [
              h('div', { class: 'has-nav-heading' }, '设置分组'),
              h('button', {
                type: 'button',
                class: ['has-nav-item', cfgNav.value === 'global' ? 'active' : ''],
                onClick: () => { cfgNav.value = 'global'; },
              }, [ICONS.sliders(h, 16), h('span', null, '全局设置')]),
              ...groups.value.map(g => {
                const badge = GROUP_BADGE[g.key] || { label: g.title[0], bg: '#2563eb' };
                const isOn = !!(gcMap[g.key] && gcMap[g.key].enabled);
                return h('button', {
                  key: g.key,
                  type: 'button',
                  class: ['has-nav-item', cfgNav.value === g.key ? 'active' : ''],
                  onClick: () => { cfgNav.value = g.key; },
                }, [
                  h('span', { class: 'has-nav-badge', style: `background:${badge.bg}` }, badge.label),
                  h('span', null, g.title),
                  h('span', { class: ['has-nav-dot', isOn ? 'on' : ''] }),
                ]);
              }),
            ]),

            // Center Form
            h('section', { class: 'has-cfg-main' }, [
              ...(cfgNav.value === 'global' || !curGrp ? renderGlobalConfig(f) : renderGroupConfig(f, curGrp)),
              h('div', { class: 'has-save-bar' }, [
                h('button', {
                  type: 'button',
                  class: 'has-btn',
                  onClick: loadConfig,
                }, '撤销修改'),
                h('button', {
                  type: 'button',
                  class: 'has-btn has-btn-primary',
                  disabled: saving.value,
                  onClick: saveConfig,
                }, saving.value ? '保存中...' : '保存配置'),
              ]),
            ]),

            // Right Overview Card
            h('aside', { class: 'has-overview' }, [
              h('div', { class: 'has-ov-head' }, [ICONS.chart(h, 15), '概览']),
              h('div', { class: 'has-ov-line' }, [h('span', null, '启用平台'), h('strong', null, `${enabledGroups} / ${groups.value.length}`)]),
              h('div', { class: 'has-ov-line' }, [h('span', null, '启用子榜'), h('strong', null, `${enabledSubs} / ${overview.value.total_sources || 16}`)]),
              h('div', { class: 'has-ov-line' }, [h('span', null, '运行通知'), h('strong', null, f.notify ? '开' : '关')]),
              h('div', { class: 'has-ov-line' }, [h('span', null, '已存在仍订阅'), h('strong', null, f.allow_emby_exists ? '开' : '关')]),
              h('div', { class: 'has-ov-line' }, [h('span', null, '试跑模式'), h('strong', null, f.dry_run ? '开' : '关')]),
              h('div', { class: 'has-ov-divider' }),
              h('div', { class: 'has-ov-head' }, [ICONS.history(h, 15), '运行概览']),
              h('div', { class: 'has-ov-line' }, [h('span', null, '累计处理'), h('strong', { style: 'font-size:16px;' }, String(oc.all || 0))]),
              h('div', { class: 'has-ov-pills' }, [
                h('div', { class: 'has-ov-pill' }, [h('span', null, '已订阅'), h('strong', { style: 'color:var(--has-green);' }, String(oc.subscribed || 0))]),
                h('div', { class: 'has-ov-pill' }, [h('span', null, '媒体库'), h('strong', { style: 'color:var(--has-blue);' }, String(oc.emby_exists || 0))]),
                h('div', { class: 'has-ov-pill' }, [h('span', null, '已存在'), h('strong', null, String(oc.sub_exists || 0))]),
                h('div', { class: 'has-ov-pill' }, [h('span', null, '已过滤'), h('strong', { style: 'color:var(--has-amber);' }, String(oc.filtered || 0))]),
              ]),
            ]),
          ]),
        ]);
      }

      return () => h('div', { class: 'has-root' }, [
        renderHeader(),
        renderTabs(),
        activeTab.value === 'history'
          ? renderHistoryTab()
          : (activeTab.value === 'manage' ? renderManageTab() : renderConfigTab()),
        toast.show ? h('div', { class: ['has-toast', toast.err ? 'err' : ''] }, toast.text) : null,
      ]);
    },
  });
}

let pageCache = null;
let configCache = null;

const moduleMap = {
  './Page': async () => {
    if (!pageCache) pageCache = await createShellComponent('history');
    return () => pageCache;
  },
  './Config': async () => {
    if (!configCache) configCache = await createShellComponent('config');
    return () => configCache;
  },
};

export function init(shareScope) {
  sharedScope = shareScope;
  globalThis.__federation_shared__ = globalThis.__federation_shared__ || {};
  Object.entries(shareScope || {}).forEach(([key, value]) => {
    for (const [versionKey, versionValue] of Object.entries(value || {})) {
      const scope = (versionValue && versionValue.scope) || 'default';
      globalThis.__federation_shared__[scope] = globalThis.__federation_shared__[scope] || {};
      const shared = globalThis.__federation_shared__[scope];
      (shared[key] = shared[key] || {})[versionKey] = versionValue;
    }
  });
}

export function get(module) {
  if (!moduleMap[module]) {
    throw new Error('Can not find remote module ' + module);
  }
  return moduleMap[module]();
}
