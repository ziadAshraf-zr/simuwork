/* ═══════════════════════════════════════════════════
   SimuWork — Shared API Client
   All pages import this file via <script src="/api.js">
═══════════════════════════════════════════════════════════ */

const API_BASE = '/api';

/* ── Core fetch wrapper ─────────────────────────── */
async function api(endpoint, method = 'GET', body = null) {
  const token = localStorage.getItem('sw_token');
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (token) opts.headers['Authorization'] = `Bearer ${token}`;
  if (body)  opts.body = JSON.stringify(body);

  try {
    const res  = await fetch(API_BASE + endpoint, opts);
    const json = await res.json();
    if (res.status === 401) { logout(); return null; }
    return json;
  } catch (e) {
    console.error('API error:', e);
    showToast('تعذّر الاتصال بالسيرفر', 'error');
    return null;
  }
}

/* ── Auth helpers ───────────────────────────────── */
function getUser()  { try { return JSON.parse(localStorage.getItem('sw_user')); } catch { return null; } }
function getToken() { return localStorage.getItem('sw_token'); }

function saveAuth(token, user) {
  localStorage.setItem('sw_token', token);
  localStorage.setItem('sw_user', JSON.stringify(user));
}

function logout(redirect = true) {
  localStorage.removeItem('sw_token');
  localStorage.removeItem('sw_user');
  if (!redirect) return;
  if (window.location.pathname !== '/' && window.location.pathname !== '/index.html') {
    window.location.href = '/index.html';
  }
}

/* Guard: redirect to login if not authenticated */
function requireAuth(allowedRoles = []) {
  const user = getUser();
  if (!user || !getToken()) { logout(); return null; }
  if (allowedRoles.length && !allowedRoles.includes(user.role)) {
    window.location.href = '/index.html';
    return null;
  }
  return user;
}

/* ── Toast notifications ────────────────────────── */
function showToast(msg, type = 'info') {
  const colors = { info:'#4fffb0', success:'#4fffb0', error:'#ff6b6b', warning:'#ffc96b' };
  const t = document.createElement('div');
  t.style.cssText = `
    position:fixed; bottom:1.5rem; left:50%; transform:translateX(-50%) translateY(20px);
    background:#1a1d2a; border:1px solid ${colors[type]}44; color:#eef0ff;
    padding:.75rem 1.5rem; border-radius:100px; font-size:.88rem; font-family:'Cairo',sans-serif;
    z-index:9999; opacity:0; transition:all .3s; white-space:nowrap;
    box-shadow:0 4px 24px rgba(0,0,0,.4);
  `;
  t.textContent = msg;
  document.body.appendChild(t);
  requestAnimationFrame(() => { t.style.opacity='1'; t.style.transform='translateX(-50%) translateY(0)'; });
  setTimeout(() => { t.style.opacity='0'; setTimeout(() => t.remove(), 300); }, 3000);
}

/* ── Loading state helpers ──────────────────────── */
function setLoading(el, loading, text = '') {
  if (!el) return;
  if (loading) { el.dataset.orig = el.textContent; el.textContent = '⏳ جاري...'; el.disabled = true; }
  else { el.textContent = text || el.dataset.orig || el.textContent; el.disabled = false; }
}

/* ── Format helpers ─────────────────────────────── */
function fmtDate(d)    { return d ? new Date(d).toLocaleDateString('ar-EG') : '—'; }
function fmtHours(h)   { return h != null ? `${Number(h).toFixed(0)} س` : '—'; }
function fmtRating(r)  { return r ? '★'.repeat(r) + '☆'.repeat(5-r) : '—'; }
function fmtStatus(s)  {
  const map = { active:'نشط', pending_review:'قيد المراجعة', completed:'مكتمل',
                archived:'مؤرشف', pending:'معلق', in_progress:'جارٍ', done:'مكتمل' };
  return map[s] || s;
}
function statusClass(s) {
  const map = { active:'st-active', pending_review:'st-pending', completed:'st-done',
                done:'st-done', in_progress:'st-active', pending:'st-pending' };
  return map[s] || '';
}
function priorityClass(p) {
  return { high:'pri-high', medium:'pri-med', low:'pri-low' }[p] || '';
}
function priorityLabel(p) {
  return { high:'عاجل', medium:'متوسط', low:'عادي' }[p] || p;
}
function trackLabel(t) {
  return { web:'🌐 ويب', db:'🗄️ DB', ai:'🤖 AI', mobile:'📱 تطبيقات',
           security:'🔒 سايبر', cloud:'☁️ سحابي' }[t] || t || '—';
}

/* ── Render avatar initials ─────────────────────── */
function avatar(initials, size=34) {
  return `<div style="width:${size}px;height:${size}px;border-radius:50%;background:linear-gradient(135deg,#4fffb0,#7b61ff);display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:${size*.3}px;color:#0d0f14;flex-shrink:0">${initials||'?'}</div>`;
}

/* ── Unread notification badge ──────────────────── */
async function loadNotifBadge(badgeEl) {
  if (!badgeEl) return;
  const res = await api('/notifications');
  if (res?.data?.unread > 0) {
    badgeEl.textContent = res.data.unread;
    badgeEl.style.display = 'inline-block';
  }
}
