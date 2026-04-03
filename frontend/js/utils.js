/**
 * frontend/js/utils.js  — shared helpers for all pages
 */

const API_BASE = 'http://localhost:8000/api';

// ── API call helper ────────────────────────────────────
async function api(endpoint, opts = {}) {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts
  });
  if (!res.ok) {
    const e = await res.json().catch(() => ({}));
    throw new Error(e.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// ── Toast notifications ────────────────────────────────
function toast(msg, type = 'ok') {
  let box = document.querySelector('.toast-box');
  if (!box) {
    box = document.createElement('div');
    box.className = 'toast-box';
    document.body.appendChild(box);
  }
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `<span>${type === 'ok' ? '✓' : '✕'}</span><span>${msg}</span>`;
  box.appendChild(t);
  setTimeout(() => {
    t.style.opacity = '0';
    t.style.transition = '.25s';
    setTimeout(() => t.remove(), 250);
  }, 3000);
}

// ── Simple markdown → HTML ─────────────────────────────
function md(text) {
  if (!text) return '';
  return text
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm,  '<h2>$1</h2>')
    .replace(/^# (.+)$/gm,   '<h1>$1</h1>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g,   '<em>$1</em>')
    .replace(/`(.+?)`/g,     '<code>$1</code>')
    .replace(/^\- (.+)$/gm,  '<li>$1</li>')
    .replace(/\n\n/g,        '</p><p>')
    .trim();
}

// ── Format date ────────────────────────────────────────
function fmtDate(d) {
  return new Date(d).toLocaleDateString('en-US',
    { month: 'short', day: 'numeric', year: 'numeric' });
}

// ── Copy to clipboard ──────────────────────────────────
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast('Copied to clipboard!');
  } catch { toast('Failed to copy', 'err'); }
}

// ── Modal helpers ──────────────────────────────────────
function openModal(id)  { document.getElementById(id).classList.add('open'); }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }

// ── Set active nav link based on current URL path ─────
function setNav() {
  const path = location.pathname;
  document.querySelectorAll('.nav-link').forEach(a => {
    a.classList.remove('active');
    const href = a.getAttribute('href') || '';
    // Match exact path
    if (href === path) {
      a.classList.add('active');
    }
    // Dashboard: both '/' and '/index' 
    else if (href === '/' && (path === '/' || path === '')) {
      a.classList.add('active');
    }
  });
}

document.addEventListener('DOMContentLoaded', setNav);

// ── Close overlay on backdrop click ───────────────────
document.addEventListener('click', e => {
  if (e.target.classList.contains('overlay')) {
    e.target.classList.remove('open');
  }
});
