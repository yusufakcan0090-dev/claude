/* Kesit Stüdyosu — ortak: api, sayfalar, işler, bildirimler, pencereler, dosya ekleme */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const KS = window.KS = {
  state: { settings: {}, projects: [], analyses: [], jobs: [], system: {} },
  page: 'kalite',
  hooks: { jobDone: [], state: [] },
};

KS.api = async (path, body, method) => {
  const opt = { method: method || (body !== undefined ? 'POST' : 'GET'), headers: {} };
  if (body instanceof FormData) opt.body = body;
  else if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
  const r = await fetch(path, opt);
  let data = null;
  try { data = await r.json(); } catch (e) { data = null; }
  if (!r.ok || (data && data.error)) throw new Error((data && data.error) || ('Sunucu hatası ' + r.status));
  return data;
};

/* ---------- yardımcılar ---------- */
KS.esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
KS.fmt = (sec, ms) => {
  sec = Math.max(0, sec || 0);
  const h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = Math.floor(sec % 60);
  const base = (h ? h + ':' + String(m).padStart(2, '0') : String(m).padStart(2, '0')) + ':' + String(s).padStart(2, '0');
  return ms ? base + '.' + String(Math.floor((sec % 1) * 10)) : base;
};
KS.ago = ts => {
  if (!ts) return '';
  const d = (Date.now() / 1000 - ts);
  if (d < 3600) return Math.max(1, Math.round(d / 60)) + ' dk önce';
  if (d < 86400) return Math.round(d / 3600) + ' saat önce';
  if (d < 86400 * 30) return Math.round(d / 86400) + ' gün önce';
  return new Date(ts * 1000).toLocaleDateString('tr-TR');
};
KS.num = n => n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'B' : String(n || 0);
KS.trUpper = s => String(s).replace(/i/g, 'İ').replace(/ı/g, 'I').toUpperCase();
KS.trLower = s => String(s).replace(/I/g, 'ı').replace(/İ/g, 'i').toLowerCase();
KS.clamp = (v, a, b) => Math.max(a, Math.min(b, v));
KS.uid = () => Math.random().toString(36).slice(2, 9);
KS.icon = {
  check: '<svg viewBox="0 0 24 24"><path d="M5 12l5 5L20 7"/></svg>',
  x: '<svg viewBox="0 0 24 24"><path d="M18 6 6 18M6 6l12 12"/></svg>',
  trash: '<svg viewBox="0 0 24 24"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>',
  spark: '<svg viewBox="0 0 24 24"><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/></svg>',
  film: '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M10 9l5 3-5 3z"/></svg>',
  folder: '<svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
  play: '<svg viewBox="0 0 24 24"><path d="M7 4v16l13-8z"/></svg>',
  down: '<svg viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
};

/* range kaydırıcılarının dolgu rengi */
KS.paintRange = el => {
  const p = ((el.value - el.min) / (el.max - el.min)) * 100;
  el.style.setProperty('--p', p + '%');
};
document.addEventListener('input', e => { if (e.target.type === 'range') KS.paintRange(e.target); });

/* ---------- sayfalar ---------- */
KS.go = page => {
  const prev = KS.page;
  KS.page = page;
  if (page !== 'kalite' && KS.kalite && KS.kalite.stopPlay) KS.kalite.stopPlay();  // başka sayfaya geçince oynatma durur
  document.body.classList.toggle('on-kalite', page === 'kalite');
  if (page === 'kalite' && KS.kalite) { KS.kalite.loadYarim(); KS.kalite.restore && KS.kalite.restore(); }
  $$('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.page === page));
  (KS.hooks.page || []).forEach(f => { try { f(page); } catch (e) { console.error(e); } });
  $$('.page').forEach(p => p.classList.toggle('active', p.id === 'page-' + page));
  if (page === 'settings') KS.renderSettings();
  if (page === 'kalite' && KS.kalite) { if (prev !== 'kalite') { KS.kalite.open = {}; KS.kalite.src && KS.kalite.renderSide && KS.kalite.renderSide(); } setTimeout(KS.kalite.layout, 30); }  // sayfaya gelince bütün gruplar kapalı
};
$$('.nav-btn[data-page]').forEach(b => b.onclick = () => KS.go(b.dataset.page));
document.addEventListener('click', e => { const g = e.target.closest('[data-goto]'); if (g) KS.go(g.dataset.goto); });

/* ---------- bildirimler ---------- */
KS.toast = (msg, type = '', actions = [], ms = 4500) => {
  const t = document.createElement('div');
  t.className = 'toast ' + type;
  t.innerHTML = `<div style="flex:1"><div class="tt">${msg}</div>${actions.length ? '<div class="ta"></div>' : ''}</div><button class="icon-btn" style="width:26px;height:26px">${KS.icon.x}</button>`;
  actions.forEach(a => {
    const b = document.createElement('button');
    b.className = 'btn sm ' + (a.primary ? 'primary' : 'ghost');
    b.textContent = a.label;
    b.onclick = () => { a.fn(); close(); };
    $('.ta', t).appendChild(b);
  });
  let closed = false;
  const close = () => { if (closed) return; closed = true; t.classList.add('out'); setTimeout(() => t.remove(), 300); };
  t.querySelector('.icon-btn').onclick = close;
  t.addEventListener('click', e => { if (!e.target.closest('.ta')) close(); });
  const box = $('#toasts');
  box.appendChild(t);
  [...box.children].filter(x => !x.classList.contains('out')).slice(0, -3).forEach(x => x.querySelector('.icon-btn').click());
  setTimeout(close, ms ? (actions.length ? ms * 2 : ms) : 15000);
  return close;
};

/* ---------- pencereler ---------- */
KS.modal = (html, { onClose, wide } = {}) => {
  const root = $('#modalRoot');
  root.innerHTML = '';
  const m = document.createElement('div');
  m.className = 'modal';
  if (wide) m.style.width = 'min(720px,94vw)';
  m.innerHTML = html;
  root.appendChild(m);
  root.classList.add('show');
  const close = () => {
    m.classList.add('out');
    root.classList.remove('show');
    setTimeout(() => { if (root.contains(m)) m.remove(); }, 260);
    document.removeEventListener('keydown', esc, true);
    onClose && onClose();
  };
  const esc = e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } };
  document.addEventListener('keydown', esc, true);
  root.onclick = e => { if (e.target === root) close(); };
  $$('[data-close]', m).forEach(b => b.onclick = close);
  return { el: m, close };
};
KS.confirm = (title, text, okLabel = 'Evet', danger = false) => new Promise(res => {
  let done = false;
  const md = KS.modal(`<h2>${title}</h2><p class="msub">${text}</p>
    <div class="mfoot"><button class="btn ghost" data-close>Vazgeç</button><button class="btn ${danger ? 'danger' : 'primary'}" id="cfOk">${okLabel}</button></div>`,
    { onClose: () => { if (!done) res(false); } });
  $('#cfOk', md.el).onclick = () => { done = true; res(true); md.close(); };
});
KS.modalOpen = () => $('#modalRoot').classList.contains('show');

/* ---------- durum ---------- */
KS.refresh = async () => {
  const s = await KS.api('/api/state');
  Object.assign(KS.state, s);
  KS.applyTheme();
  KS.hooks.state.forEach(f => f());
  if (!KS._tourChecked) { KS._tourChecked = true; if (!KS.state.settings.tur_goruldu) setTimeout(() => KS.tour(), 900); }
  KS.renderJobs();
};

/* ---------- görünüm (tema) ---------- */
KS.applyTheme = () => { document.documentElement.dataset.tema = (KS.state.settings || {}).tema || 'koyu'; };

/* ---------- nasıl kullanılır (4 adım) ---------- */
KS.tour = () => {
  const steps = [
    ['📂', 'Dosyanı aç', '<b>Video / Fotoğraf Seç</b>\'e bas ya da dosyayı pencereye sürükleyip bırak.'],
    ['✨', 'Ayarla', 'Sağdaki gruplardan büyütme, yapay zekâ modeli, yüz netleştirme, renk ve FPS\'i seç. Önizlemede ortadaki çizgiyi kaydırarak önce/sonra karşılaştır.'],
    ['💎', 'Kaliteyi artır', 'Önizlemenin altındaki <b>Kaliteyi Artır</b>\'a bas. Bitince video <b>Videolar</b> klasörüne kaydedilir. Programı kapatsan da kaldığı yerden devam eder.'],
  ];
  let i = 0;
  const md = KS.modal('<div id="tourBox"></div>');
  const draw = () => {
    const [ic, t, d] = steps[i];
    $('#tourBox', md.el).innerHTML = `<div class="tour"><div class="tour-ic">${ic}</div><div class="tour-n">Adım ${i + 1} / ${steps.length}</div><h2>${t}</h2><p>${d}</p>
      <div class="tour-dots">${steps.map((_, k) => `<i class="${k === i ? 'on' : ''}"></i>`).join('')}</div>
      <div class="mfoot"><button class="btn ghost" id="tSkip">${i ? 'Geri' : 'Atla'}</button><button class="btn primary" id="tNext">${i === steps.length - 1 ? 'Başla' : 'İleri'}</button></div></div>`;
    $('#tSkip', md.el).onclick = () => { if (i) { i--; draw(); } else done(); };
    $('#tNext', md.el).onclick = () => { if (i < steps.length - 1) { i++; draw(); } else done(); };
  };
  const done = () => { md.close(); KS.api('/api/settings', { tur_goruldu: true }).then(r => KS.state.settings = r).catch(() => { }); };
  draw();
};

/* ---------- işler ---------- */
let jobsOpen = false, lastJobStatus = {}, pollTimer = null;
KS._doneAt = {};
const jobIcon = { indir: '⬇', analiz: '✨', an: '✂', altyazi: '💬', aktar: '🎬', guncelle: '🔄', kalite: '💎', otoedit: '🤖', gorsel: '🖼' };
KS.renderJobs = () => {
  const now = Date.now() / 1000;
  // bitenler 5 sn sonra listeden düşer; hiç iş yoksa kutu tamamen gizlenir
  (KS.state.jobs || []).forEach(j => { if ((j.status === 'bitti' || j.status === 'hata') && !KS._doneAt[j.id]) KS._doneAt[j.id] = now; });
  const jobs = (KS.state.jobs || []).filter(j => j.status === 'calisiyor' || j.status === 'bekliyor' || now - (KS._doneAt[j.id] || now) < 5);
  const dock = $('#jobsDock');
  const running = jobs.filter(j => j.status === 'calisiyor' || j.status === 'bekliyor');
  dock.classList.toggle('has', running.length > 0);
  dock.classList.toggle('only-kq', running.length > 0 && running.every(j => j.kind === 'kalite'));
  dock.classList.toggle('open', jobsOpen && running.length > 0);
  { const sj = $('#sideJobs'), pct = running.length ? Math.round(running.reduce((s, j) => s + j.progress, 0) / running.length * 100) : 0;
    sj.hidden = !running.length; $('#sideJobsPct').textContent = '%' + pct; $('#sideJobsN').textContent = running.length > 1 ? running.length + ' iş' : 'İş';
    $('#sideJobsRing').style.strokeDashoffset = String(94.25 * (1 - pct / 100)); sj.classList.toggle('paused', running.some(j => j.paused)); }
  $('#jobsPillText').textContent = running.length ? `${running.length} işlem sürüyor · %${Math.round(running.reduce((s, j) => s + j.progress, 0) / running.length * 100)}` : '';
  const list = $('#jobsList');
  const html = jobs.slice().reverse().map(j => `
    <div class="job ${j.status}" data-id="${j.id}">
      <div class="row"><span class="job-ico">${jobIcon[j.kind] || '•'}</span><span class="jt">${KS.esc(j.title)}</span>
      ${j.status === 'calisiyor' || j.status === 'bekliyor' ? `<button class="jx" title="İptal" data-cancel="${j.id}">${KS.icon.x}</button>` : j.status === 'bitti' ? '<span style="color:var(--green)">✓</span>' : '<span style="color:var(--red)">!</span>'}</div>
      <div class="progress"><i style="width:${Math.round((j.status === 'hata' ? 1 : j.progress) * 100)}%;${j.status === 'hata' ? 'background:var(--red);animation:none' : ''}"></i></div>
      <div class="jm">${KS.esc(j.message)}</div>
    </div>`).join('');
  // aynı işler duruyorsa sadece yüzde ve mesajı güncelle (her seferinde baştan çizilince kartlar sönük kalıyordu)
  const ids = jobs.map(j => j.id + j.status).join(',');
  if (list.dataset.ids !== ids) { list.innerHTML = html; list.dataset.ids = ids; }
  else jobs.forEach(j => { const el = list.querySelector(`[data-id="${j.id}"]`); if (!el) return; const b = el.querySelector('.progress i'); if (b) b.style.width = Math.round((j.status === 'hata' ? 1 : j.progress) * 100) + '%'; const m = el.querySelector('.jm'); if (m && m.textContent !== j.message) m.textContent = j.message; });
};
document.addEventListener('mousedown', e => { if (jobsOpen && !e.target.closest('#jobsDock,#sideJobs')) { jobsOpen = false; KS.renderJobs(); } });
$('#jobsPill').onclick = () => { jobsOpen = !jobsOpen; KS.renderJobs(); };
$('#sideJobs').onclick = () => { jobsOpen = !jobsOpen; KS.renderJobs(); };
$('#jobsList').onclick = e => {
  const c = e.target.closest('[data-cancel]');
  if (c) KS.api(`/api/jobs/${c.dataset.cancel}/cancel`, {}).then(() => KS.toast('İptal ediliyor...'));
};
KS.openJobs = () => { jobsOpen = true; KS.renderJobs(); };

async function pollJobs() {
  try {
    const jobs = await KS.api('/api/jobs');
    KS.state.jobs = jobs;
    let needRefresh = false;
    for (const j of jobs) {
      const prev = lastJobStatus[j.id];
      if (prev && prev !== j.status && (j.status === 'bitti' || j.status === 'hata')) {
        needRefresh = true;
        KS.onJobFinished(j);
      }
      lastJobStatus[j.id] = j.status;
    }
    KS.renderJobs();
    KS.hooks.jobTick && KS.hooks.jobTick.forEach(f => f(jobs));
    if (needRefresh) await KS.refresh();
  } catch (e) { /* sunucu meşgul */ }
  const active = (KS.state.jobs || []).some(j => j.status === 'calisiyor' || j.status === 'bekliyor');
  pollTimer = setTimeout(pollJobs, active ? 600 : 2000);
}
KS.hooks.jobTick = [];
KS.kickJobs = () => { clearTimeout(pollTimer); pollJobs(); };
KS.trackJob = id => { lastJobStatus[id] = 'bekliyor'; KS.kickJobs(); };

KS.onJobFinished = j => {
  KS.hooks.jobDone.forEach(f => f(j));
  if (j.kind === 'onizleme' && (j.status !== 'hata' || /ptal edildi/.test(j.message || ''))) return;  // önizleme videosu Kalite'de kendisi açılır
  if (j.status === 'hata') {
    KS.toast('<b>Olmadı:</b> ' + KS.esc(j.title) + '<br><span style="color:var(--muted);font-size:12px">' + KS.esc(j.message) + '</span>', 'err', [], 9000);
    return;
  }
  const r = j.result || {};
  if (j.kind === 'aktar') {
    KS.toast('🎬 <b>Video hazır!</b><br><span style="color:var(--muted);font-size:12px">' + KS.esc(r.name || '') + '</span>', 'ok', [
      { label: '▶ Oynat', primary: true, fn: () => KS.api('/api/play', { path: r.path }) },
      { label: 'Klasörde göster', fn: () => KS.api('/api/reveal', { path: r.path }) },
    ], 8000);
  } else if (j.kind === 'arac' && r.path) {
    KS.toast('✓ <b>' + KS.esc(j.title.replace(/:.*$/, '')) + ' hazır</b><br><span style="color:var(--muted);font-size:12px">' + KS.esc(r.name || '') + '</span>', 'ok', [
      { label: '▶ Oynat', primary: true, fn: () => KS.api('/api/play', { path: r.path }) },
      { label: 'Klasörde göster', fn: () => KS.api('/api/reveal', { path: r.path }) },
    ], 8000);

  }
};

/* ---------- sistem çipi ---------- */
KS.loadSystem = async () => {
  try {
    const s = await KS.api('/api/system');
    KS.state.system = s;
    const chip = $('#gpuChip');
    chip.className = 'gpu-chip ' + (s.gpu ? 'ok' : 'warn');
    $('span', chip).textContent = s.gpu ? 'NVIDIA hazır' : s.vendor === 'amd' ? 'AMD hazır' : s.vendor === 'intel' ? 'Intel' : 'GPU yok';
    chip.title = s.gpu || s.vendor ? 'Yapay zekâ ekran kartında çalışır' : 'Ekran kartı bulunamadı, yapay zekâ işlemleri yavaş olur';
    const base = $('span', chip).textContent;
    clearInterval(KS._chipT);
    KS._chipT = setInterval(async () => { if (document.hidden) return; try { const k = await KS.api('/api/koruma'); $('span', chip).textContent = k.gpu_temp != null ? `${base.replace(' hazır', '').replace('GPU yok', 'GPU')} ${Math.round(k.gpu_temp)}°C` : base; chip.classList.toggle('hot', k.gpu_temp != null && k.gpu_temp >= (k.gpu_limit || 80) - 5); } catch (e) { } }, 3000);
  } catch (e) { }
};

/* =================================================================
   DOSYA EKLEME — tek yer: buton, Ctrl+O, sürükle-bırak
   video -> yeni proje, müzik -> müzik katmanı, resim -> resim katmanı
   ================================================================= */
KS.addFile = async () => {
  try {
    const f = await KS.api('/api/pick_any', {});
    if (f && f.path) KS.handleFile(f);
  } catch (e) { KS.toast(KS.esc(e.message), 'err'); }
};

KS.handleFile = async f => {
  if (f.error) return KS.toast(KS.esc(f.error), 'err');
  if (KS.toolDrop && KS.toolDrop[KS.page]) return KS.toolDrop[KS.page](f);
  if (KS.page === 'kalite' && (f.kind === 'video' || f.kind === 'image') && KS.kalite) return KS.kalite.load(f.path);
  if (KS.page === 'donustur' && KS.donustur && ['video', 'audio', 'image'].includes(f.kind)) return KS.donustur.add([f.path]);
  // klip bulucu ve editör yok: video/fotoğraf Kalite'ye, ses Dönüştür'e gider
  if ((f.kind === 'video' || f.kind === 'image') && KS.kalite) { KS.go('kalite'); return KS.kalite.load(f.path); }
  if (f.kind === 'audio' && KS.donustur) { KS.go('donustur'); return KS.donustur.add([f.path]); }
  KS.toast('Bu dosya türü desteklenmiyor. Video, fotoğraf ya da ses dosyası seç.', 'err');
};

/* sürükle-bırak */
let dropPathTimer = null, dropGotPath = false;
const dropOverlay = document.createElement('div');
dropOverlay.className = 'drop-overlay';
dropOverlay.innerHTML = `<div class="drop-box"><div class="drop-ico">${KS.icon.plus}</div><b>Bırak, ekleyeyim</b><span>Video / fotoğraf → Kalite Artır · Ses → Dönüştür</span></div>`;
document.body.appendChild(dropOverlay);
let dragDepth = 0, dragHideT = null;
const hideDrop = () => { dragDepth = 0; clearTimeout(dragHideT); dropOverlay.classList.remove('show'); };
const armHide = () => { clearTimeout(dragHideT); dragHideT = setTimeout(hideDrop, 700); };
window.addEventListener('dragenter', e => { if ([...(e.dataTransfer?.types || [])].includes('Files')) { dragDepth++; dropOverlay.classList.add('show'); armHide(); } });
window.addEventListener('dragleave', e => { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth || !e.relatedTarget) hideDrop(); });
window.addEventListener('dragover', e => { e.preventDefault(); if (dropOverlay.classList.contains('show')) armHide(); });
window.addEventListener('drop', hideDrop, true);
window.addEventListener('dragend', hideDrop, true);
['mousemove', 'mousedown', 'keydown', 'blur', 'focus'].forEach(ev => window.addEventListener(ev, () => { if (dropOverlay.classList.contains('show')) hideDrop(); }, true));
dropOverlay.addEventListener('click', hideDrop);
KS.hideDrop = hideDrop;
window.addEventListener('drop', e => {
  e.preventDefault();
  dragDepth = 0; dropOverlay.classList.remove('show');
  const files = [...(e.dataTransfer?.files || [])];
  if (!files.length) return;
  // pywebview gerçek dosya yolunu Python'dan gönderir (KS.onDropPath). Gelmezse yükleyerek ekle.
  dropGotPath = false;
  clearTimeout(dropPathTimer);
  dropPathTimer = setTimeout(async () => {
    if (dropGotPath) return;
    for (const file of files) {
      const close = KS.toast(`⬆ ${KS.esc(file.name)} ekleniyor...`, '', [], 0);
      try {
        const fd = new FormData(); fd.append('file', file);
        const f = await KS.api('/api/upload', fd);
        close(); KS.handleFile(f);
      } catch (err) { close(); KS.toast(KS.esc(err.message), 'err'); }
    }
  }, 450);
});
KS.onDropPath = async paths => {
  hideDrop();
  dropGotPath = true;
  for (const p of [].concat(paths)) {
    try { KS.handleFile(await KS.api('/api/describe', { path: p })); }
    catch (e) { KS.toast(KS.esc(e.message), 'err'); }
  }
};

/* ---------- genel kısayollar ---------- */
// Türkçe klavyede I tuşu 'ı' verir; harf tuşlarını fiziksel tuştan oku
KS.keyOf = e => { if (/^Key[A-Z]$/.test(e.code || '')) return e.code.slice(3).toLowerCase(); const k = e.key || ''; return (k === 'ı' || k === 'İ') ? 'i' : k.toLowerCase(); };
document.addEventListener('keydown', e => {
  if (KS.modalOpen()) return;
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
  const k = KS.keyOf(e);
  if ((e.ctrlKey || e.metaKey) && (k === 'o' || k === 'i')) { e.preventDefault(); KS.addFile(); return; }
  if (typing) return;
  if (e.altKey && k === '1') { KS.go('kalite'); e.preventDefault(); }
  if (e.altKey && k === '2') { KS.go('donustur'); e.preventDefault(); }
  if (e.altKey && k === '3') { KS.go('settings'); e.preventDefault(); }
});

/* =================================================================
   AYARLAR
   ================================================================= */
KS.renderSettings = () => {
  const s = KS.state.settings, sys = KS.state.system || {}, up = KS.state.update || {};
    const row = (title, desc, ctrl) => `<div class="st-row"><div class="st-t"><b>${title}</b>${desc ? `<span>${desc}</span>` : ''}</div><div class="st-c">${ctrl}</div></div>`;
  const IC = {genel:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/></svg>',guncel:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.6-6.4"/><path d="M21 3v6h-6"/></svg>',ai:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.8 4.6L18.5 9.4l-4.7 1.8L12 16l-1.8-4.8L5.5 9.4l4.7-1.8Z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8Z"/></svg>',donanim:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/></svg>',yardim:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 2.5-3 4.5"/><path d="M12 17.5h.01"/></svg>'};
  const TABS = [['genel','Genel','Kayıt klasörü ve görünüm'],['guncel','Güncelleme','Sürüm ve paylaşım'],['ai','Yapay Zekâ','Asistan için Gemini anahtarı'],['donanim','Donanım','Koruma, sıcaklık ve sistem'],['yardim','Yardım','Kullanım ve kısayollar']], T = KS.stTab = TABS.some(t => t[0] === KS.stTab) ? KS.stTab : 'genel';
  $('#settingsGrid').innerHTML = `<div class="st-lay">
    <nav class="st-nav">${TABS.map(([k, n, d]) => `<button class="st-tab${T === k ? ' on' : ''}" data-tab="${k}"><span class="st-ti">${IC[k]}</span><span class="st-tt"><b>${n}</b><small>${d}</small></span></button>`).join('')}
      <div class="st-ver">B.E.K <b id="stVer">${KS.esc(up.current ? 'v' + up.current : (($('#verTag') || {}).textContent || ''))}</b></div></nav>
    <div class="st-main">
      <section class="st-pane${T === 'genel' ? ' on' : ''}" data-pane="genel">
        <div class="st-ph"><span class="st-pi">${IC.genel}</span><div><h2>Genel</h2><p>Kayıt klasörü ve görünüm</p></div></div>
        <div class="st-card"><h3>Dosyalar</h3>
          ${row('Kayıt klasörü', KS.esc(s.cikti_klasoru || ''), '<button class="btn ghost sm" id="setOutOpen">Aç</button><button class="btn ghost sm" id="setOutBtn">Değiştir</button>')}
        </div>
        <div class="st-card"><h3>Görünüm</h3>
          ${row('Görünüm', 'Programın renkleri', `<div class="seg" id="setTheme">${[['koyu', 'Koyu'], ['dahakoyu', 'Daha koyu'], ['acik', 'Açık']].map(([v, n]) => `<button data-v="${v}" class="${(s.tema || 'koyu') === v ? 'on' : ''}">${n}</button>`).join('')}</div>`)}
        </div>
      </section>
      <section class="st-pane${T === 'guncel' ? ' on' : ''}" data-pane="guncel">
        <div class="st-ph"><span class="st-pi">${IC.guncel}</span><div><h2>Güncelleme</h2><p>Sürüm ve otomatik güncelleme</p></div></div>
        <div class="st-card"><h3>Sürüm</h3>
          ${row('Güncelleme', up.available ? `Yeni sürüm hazır: v${KS.esc(up.latest)}` : (up.current ? `v${KS.esc(up.current)} · güncel` : KS.esc(($('#verTag') || {}).textContent || 'Kontrol edilmedi')), `<button class="btn ${up.available ? 'primary' : 'ghost'} sm" id="setUpd">${up.available ? 'Güncelle' : 'Kontrol et'}</button>`)}
          ${row('Otomatik güncelleme', s.oto_guncelle !== false ? 'Açık · yeni sürüm gelince boşta olduğun bir anda kendisi kurar' : 'Kapalı · yeni sürüm gelince sadece haber verir', `<button class="sw-tog ${s.oto_guncelle !== false ? 'on' : ''}" id="setAutoUpd" aria-label="Otomatik güncelleme"><i></i></button>`)}
        </div>
        <div class="st-card"><h3>Paylaş</h3>
          ${row('Programı paylaş', 'Arkadaşına bu linki at: indirip çift tıklaması yeter', '<button class="btn ghost sm" id="setShareLink">Linki kopyala</button>')}
        </div>
      </section>
      <section class="st-pane${T === 'ai' ? ' on' : ''}" data-pane="ai">
        <div class="st-ph"><span class="st-pi">${IC.ai}</span><div><h2>Yapay Zekâ</h2><p>Asistan için Gemini anahtarı</p></div></div>
        <div class="st-card"><h3>Gemini</h3>
          ${row('Gemini anahtarı', s.gemini_anahtar ? '✓ Bağlı · asistan açık' : 'Ücretsiz alınır: Google AI Studio → Create API key', `<input class="inp" id="setKey" type="password" value="${KS.esc(s.gemini_anahtar || '')}" placeholder="AIza..."><button class="btn primary sm" id="setKeySave">Kaydet</button>`)}
          ${row('Anahtar nasıl alınır?', 'Google hesabınla giriş yap, "Create API key"e bas, kopyala', '<button class="btn ghost sm" id="setKeyGet">AI Studio\'yu aç</button>' + (s.gemini_anahtar ? '<button class="btn ghost sm" id="setKeyDel">Kaldır</button>' : ''))}
        </div>
      </section>
      <section class="st-pane${T === 'donanim' ? ' on' : ''}" data-pane="donanim">
        <div class="st-ph"><span class="st-pi">${IC.donanim}</span><div><h2>Donanım</h2><p>Koruma, sıcaklık ve sistem</p></div></div>
        <div class="st-card"><h3>Koruma</h3>
          ${row('Yük seviyesi', 'Ağır işlerde (kalite artırma) ekran kartı ve işlemci ne kadar zorlansın', `<div class="seg" id="setKor">${[['sessiz', '🌙 Sessiz'], ['dengeli', '⚖️ Dengeli'], ['tam', '🚀 Tam güç']].map(([v, n]) => `<button data-v="${v}" class="${((s.koruma || {}).mod || 'dengeli') === v ? 'on' : ''}">${n}</button>`).join('')}</div>`)}
          ${row('Sıcaklık sınırı', 'Ekran kartı bu sıcaklığa gelince iş durur, soğuyunca devam eder', `<span class="st-kor"><input type="range" min="60" max="90" id="setKorLim" value="${(s.koruma || {}).gpu_limit || 80}"><b id="setKorV">${(s.koruma || {}).gpu_limit || 80}°C</b></span>`)}
        </div>
        <div class="st-card"><h3>Canlı durum</h3>
          ${row('Şu an', 'Canlı takip (2 saniyede bir)', '<span class="st-live" id="setKorLive">okunuyor...</span>')}
          <div class="st-sys"><span class="${sys.gpu || sys.vendor ? 'ok' : 'no'}" title="${KS.esc(sys.gpu_name || '')}">● Ekran kartı: ${sys.gpu ? 'NVIDIA' : sys.vendor === 'amd' ? 'AMD' : sys.vendor === 'intel' ? 'Intel' : 'yok'}</span><span class="${sys.ffmpeg ? 'ok' : 'no'}">● FFmpeg ${sys.ffmpeg ? 'hazır' : 'yok'}</span></div>
        </div>
      </section>
      <section class="st-pane${T === 'yardim' ? ' on' : ''}" data-pane="yardim">
        <div class="st-ph"><span class="st-pi">${IC.yardim}</span><div><h2>Yardım</h2><p>Kullanım ve kısayollar</p></div></div>
        <div class="st-card"><h3>Öğren</h3>
          ${row('Nasıl kullanılır?', '3 adımda kısa anlatım', '<button class="btn ghost sm" id="setTour">Göster</button>')}
          ${row('Klavye kısayolları', '', '<button class="btn ghost sm" id="setKeys">Göster</button>')}
        </div>
      </section>
    </div></div>`;
  $$('.st-tab').forEach(b => b.onclick = () => { KS.stTab = b.dataset.tab; $$('.st-tab').forEach(x => x.classList.toggle('on', x === b)); $$('.st-pane').forEach(p => p.classList.toggle('on', p.dataset.pane === KS.stTab)); $('.st-main').scrollTop = 0; });
  const save = patch => KS.api('/api/settings', patch).then(r => { KS.state.settings = r; });
  $('#setOutBtn').onclick = async () => { const r = await KS.api('/api/pick_folder', {}); if (r.path) { await save({ cikti_klasoru: r.path }); KS.renderSettings(); } };
  $('#setOutOpen').onclick = () => KS.api('/api/reveal', { path: s.cikti_klasoru }).catch(() => KS.toast('Klasör henüz yok, ilk videoda oluşacak.'));
  $('#setShareLink').onclick = async () => { if (await KS.copy('https://github.com/yusufakcan0090-dev/claude/raw/kesit-studyosu/BEK_Kurulum.exe')) KS.toast('Link kopyalandı. Arkadaşın indirip çift tıklasın.', 'ok'); };
  $('#setAutoUpd').onclick = () => save({ oto_guncelle: s.oto_guncelle === false }).then(KS.renderSettings);
  $('#setUpd').onclick = () => up.available ? KS.updateDialog() : KS.checkUpdate(true, true).then(KS.renderSettings);
  $$('#setTheme button').forEach(b => b.onclick = () => save({ tema: b.dataset.v }).then(() => { KS.applyTheme(); KS.renderSettings(); }));
  $$('#setKor button').forEach(b => b.onclick = () => save({ koruma: { ...(s.koruma || {}), mod: b.dataset.v, gpu_limit: { sessiz: 72, dengeli: 80, tam: 86 }[b.dataset.v] } }).then(KS.renderSettings));
  { const r = $('#setKorLim'); KS.paintRange(r); r.oninput = () => { $('#setKorV').textContent = r.value + '°C'; KS.paintRange(r); }; r.onchange = () => save({ koruma: { ...(s.koruma || {}), gpu_limit: +r.value } }); }
  clearInterval(KS._korT); const korLive = async () => { const el = $('#setKorLive'); if (!el || KS.page !== 'settings') return clearInterval(KS._korT); try { const k = await KS.api('/api/koruma'); el.innerHTML = [k.gpu_temp != null ? `<span class="kq-live"></span>Ekran kartı <b>${Math.round(k.gpu_temp)}°C</b>${k.gpu_util != null ? ' · %' + Math.round(k.gpu_util) : ''}` : 'Ekran kartı sıcaklığı okunamıyor', k.cpu_temp != null ? `İşlemci <b>${k.cpu_temp}°C</b>` : ''].filter(Boolean).join(' · '); } catch (e) { } };
  korLive(); KS._korT = setInterval(korLive, 2000);
  $('#setTour').onclick = () => KS.tour();
  $('#setKey').addEventListener('keydown', e => e.stopPropagation());
  $('#setKeySave').onclick = () => KS.ai.saveKey($('#setKey').value, $('#setKeySave'));
  $('#setKeyGet').onclick = () => KS.openUrl('https://aistudio.google.com/apikey');
  if ($('#setKeyDel')) $('#setKeyDel').onclick = () => save({ gemini_anahtar: '' }).then(KS.renderSettings);
  $('#setKeys').onclick = () => KS.modal(`<h2>Klavye Kısayolları</h2>${KS.shortcutsHtml()}<div class="mfoot"><button class="btn primary" data-close>Tamam</button></div>`, { wide: true });
};

KS.shortcuts = [
  ['Ctrl + O', 'Video / fotoğraf aç'], ['Alt + 1', 'Kalite Artır'], ['Alt + 2', 'Dönüştür'], ['Alt + 3', 'Ayarlar'],
];
KS.shortcutsHtml = () => `<div class="kbd-list">${KS.shortcuts.map(([k, d]) => `<span>${k.split(' ').map(x => /^[+/]$|^\/$/.test(x) ? x : `<kbd>${x}</kbd>`).join(' ')}</span><span style="color:var(--muted);font-size:13px">${d}</span>`).join('')}</div>`;

/* ---------- otomatik güncelleme ---------- */
KS.checkUpdate = async (force, manual) => {
  try {
    const u = await KS.api('/api/update/check' + (force ? '?force=1' : ''));
    KS.state.update = u;
    $('#verTag').textContent = 'v' + (u.current || ''); if ($('#stVer')) $('#stVer').textContent = 'v' + (u.current || '');
    $('#updBtn').hidden = !u.available;
    if (u.available && !manual && (KS.state.settings || {}).oto_guncelle !== false) {
      // otomatik kurulacak; bildirim yerine sessizce bekle
    } else if (u.available && !manual) {
      KS.toast(`✨ <b>Yeni sürüm var: v${KS.esc(u.latest)}</b>`, '', [{ label: 'Neler yeni?', primary: true, fn: KS.updateDialog }], 9000);
    } else if (manual) {
      if (u.available) KS.updateDialog();
      else if (u.error) KS.toast('Güncelleme kontrol edilemedi. İnternetini kontrol et.', 'err');
      else KS.toast('✓ En güncel sürümü kullanıyorsun (v' + KS.esc(u.current) + ')', 'ok');
    }
  } catch (e) { if (manual) KS.toast(KS.esc(e.message), 'err'); }
};
KS.updateDialog = () => {
  const u = KS.state.update || {};
  const md = KS.modal(`<h2>✨ Yeni sürüm: v${KS.esc(u.latest)}</h2><p class="msub">Şu an v${KS.esc(u.current)} kullanıyorsun. Ayarların korunur.</p>
    <div class="notes">${u.surumler && u.surumler.length > 1 ? u.surumler.map(s => `<b class="nv">v${KS.esc(s.v)}</b>${s.notlar.map(n => `<div>${KS.esc(n)}</div>`).join('')}`).join('') : (u.notes || []).map(n => `<div>${KS.esc(n)}</div>`).join('')}</div>
    <div class="mfoot"><button class="btn ghost" data-close>Sonra</button><button class="btn primary glow" id="updGo">${KS.icon.down}Şimdi güncelle</button></div>`);
  $('#updGo', md.el).onclick = async () => {
    md.close();
    if (KS.editor && KS.editor.flush) await KS.editor.flush();
    const r = await KS.api('/api/update/apply', {});
    KS.trackJob(r.job); KS.openJobs();
    KS.toast('⬇ Güncelleme indiriliyor...');
  };
};
$('#updBtn').onclick = KS.updateDialog;
KS.hooks.jobDone.push(j => {
  if (j.kind !== 'guncelle' || j.status !== 'bitti') return;
  const ov = document.createElement('div');
  ov.className = 'restart-ov';
  ov.innerHTML = `<div><div class="spin" style="width:42px;height:42px;border-width:4px"></div><b>Güncellendi! Yeniden başlatılıyor...</b><span style="color:var(--muted)">Pencere birazdan kapanıp yeni sürümle açılacak.</span></div>`;
  document.body.appendChild(ov);
  setTimeout(() => KS.api('/api/restart', {}).catch(() => { }), 800);
});

/* ---------- tam otomatik güncelleme: boşta olunca kendisi kurar ---------- */
KS._lastInput = Date.now();
['keydown', 'mousedown', 'wheel'].forEach(ev => addEventListener(ev, () => { KS._lastInput = Date.now(); }, true));
KS._autoUpd = false;
KS.autoUpdateTick = async () => {
  const s = KS.state.settings || {};
  if (s.oto_guncelle === false || KS._autoUpd) return;
  const u = KS.state.update;
  if (!u || !u.available) return;
  const busy = (KS.state.jobs || []).some(j => j.status === 'calisiyor' || j.status === 'bekliyor');
  const typing = Date.now() - KS._lastInput < 45000;
  const modal = $('#modalRoot') && $('#modalRoot').classList.contains('show');
  const chatting = KS.ai && KS.ai.busy;
  const Q = KS.kalite, ekran = Q && (Q.done || Q.playing || Q.klip);  // bitmiş sonuç / önizleme / oynatma ekrandayken yeniden başlayıp silmesin
  if (busy || typing || modal || chatting || ekran) return;  // iş varken ya da kullanırken bölme
  KS._autoUpd = true;
  try {
    if (KS.editor && KS.editor.flush) await KS.editor.flush();
    KS.toast(`✨ Yeni sürüm v${KS.esc(u.latest)} kuruluyor... Program birazdan kendini yenileyecek.`, '', [], 8000);
    const r = await KS.api('/api/update/apply', {});
    KS.trackJob(r.job);
  } catch (e) { KS._autoUpd = false; }
};
setInterval(() => KS.checkUpdate(true, false), 15 * 60 * 1000);  // açıkken de 15 dakikada bir bak
setInterval(() => KS.autoUpdateTick(), 20 * 1000);

/* ---------- başlat ---------- */
window.addEventListener('load', async () => {
  try { await KS.refresh(); } catch (e) { KS.toast('Sunucuya bağlanılamadı: ' + KS.esc(e.message), 'err'); }
  KS.loadSystem();
  pollJobs();
  setTimeout(() => KS.checkUpdate(false, false), 2500);
  $$('input[type=range]').forEach(KS.paintRange);
});

/* ================================================================ program içi oynatıcı */
// Sonucu programın içinde oynatır: kare kare ilerleme, yavaşlatma, önce/sonra. Açılamazsa dışarıdaki oynatıcıya geçer.
KS.player = async (path, srcPath) => {
  if (!path) return;
  const isImg = /\.(png|jpe?g|webp|bmp|gif|tiff?)$/i.test(path);
  const url = p => '/media/kalite_src?path=' + encodeURIComponent(p);
  let fps = 30;
  try { const i = await KS.api('/api/kalite/info?path=' + encodeURIComponent(path)); fps = +i.fps || 30; } catch (e) { }
  const old = $('#kpl'); if (old) old.remove();
  const el = document.createElement('div'); el.id = 'kpl'; el.className = 'kpl';
  const name = KS.esc(path.split(/[\\/]/).pop());
  el.innerHTML = `<div class="kpl-top"><b>${name}</b><span class="kpl-info" id="kplInfo">${isImg ? '' : Math.round(fps * 100) / 100 + ' FPS'}</span>
      <span class="kpl-sp"></span>${srcPath ? '<button class="btn ghost sm" id="kplAB" title="Orijinal ile karşılaştır (B)">⇆ Önce / Sonra</button>' : ''}
      <button class="btn ghost sm" id="kplExt">Dışarıda aç</button><button class="btn ghost sm" id="kplX" title="Kapat (Esc)">✕</button></div>
    <div class="kpl-stage">${isImg ? `<img id="kplImg" src="${url(path)}">` : `<video id="kplV" src="${url(path)}" autoplay playsinline></video>`}<span class="kpl-tag" id="kplTag">SONRA</span></div>
    ${isImg ? '' : `<div class="kpl-bar"><button class="btn primary sm" id="kplPlay">⏸</button><button class="btn ghost sm" id="kplPrev" title="Önceki kare (←)">◀ Kare</button><button class="btn ghost sm" id="kplNext" title="Sonraki kare (→)">Kare ▶</button>
      <span class="kpl-time" id="kplT">0:00</span><input type="range" id="kplSeek" min="0" max="1000" value="0"><span class="kpl-time" id="kplD">0:00</span>
      <div class="seg" id="kplSpd">${[[0.25, '¼x'], [0.5, '½x'], [1, '1x']].map(([v, n]) => `<button data-v="${v}" class="${v === 1 ? 'on' : ''}">${n}</button>`).join('')}</div>
      <button class="btn ghost sm" id="kplLoop" title="Döngü">🔁</button></div>`}`;
  document.body.appendChild(el);
  requestAnimationFrame(() => el.classList.add('show'));
  let showingSrc = false, closed = false;
  const close = () => { if (closed) return; closed = true; const v = $('#kplV'); if (v) { v.onerror = v.ontimeupdate = v.onplay = v.onpause = v.onloadedmetadata = null; v.pause(); v.removeAttribute('src'); v.load(); } el.remove(); removeEventListener('keydown', key, true); };
  const external = () => { KS.api('/api/play', { path: showingSrc ? srcPath : path }).catch(() => { }); };
  $('#kplX').onclick = close; $('#kplExt').onclick = external;
  const v = $('#kplV');
  const fmt = s => { s = Math.max(0, s || 0); return Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0'); };
  if (v) {
    v.loop = true;
    let failed = false;
    v.onerror = () => {
      if (failed || closed) return; failed = true;
      if (showingSrc) { KS.toast('Orijinal video bu oynatıcıda açılamıyor, sonuca dönüldü.', 'err'); showingSrc = false; v.src = url(path); return; }
      close(); KS.toast('Bu video programın içinde açılamadı, dışarıdaki oynatıcıda açılıyor.'); external();
    };
    const sync = () => { if (closed) return; $('#kplT').textContent = fmt(v.currentTime); $('#kplD').textContent = fmt(v.duration); if (v.duration) { const s = $('#kplSeek'); s.value = Math.round(v.currentTime / v.duration * 1000); KS.paintRange && KS.paintRange(s); } $('#kplPlay').textContent = v.paused ? '▶' : '⏸'; };
    v.ontimeupdate = sync; v.onplay = sync; v.onpause = sync; v.onloadedmetadata = sync;
    $('#kplPlay').onclick = () => v.paused ? v.play() : v.pause();
    const step = d => { v.pause(); v.currentTime = Math.max(0, Math.min((v.duration || 0) - 0.001, v.currentTime + d / fps)); };
    $('#kplPrev').onclick = () => step(-1); $('#kplNext').onclick = () => step(1);
    $('#kplSeek').oninput = e => { if (v.duration) v.currentTime = e.target.value / 1000 * v.duration; };
    $$('#kplSpd button').forEach(b => b.onclick = () => { v.playbackRate = +b.dataset.v; $$('#kplSpd button').forEach(x => x.classList.toggle('on', x === b)); });
    $('#kplLoop').onclick = e => { v.loop = !v.loop; e.target.classList.toggle('on', v.loop); }; $('#kplLoop').classList.add('on');
  }
  if ($('#kplAB')) $('#kplAB').onclick = () => {
    showingSrc = !showingSrc;
    $('#kplTag').textContent = showingSrc ? 'ÖNCE' : 'SONRA'; $('#kplTag').classList.toggle('src', showingSrc);
    if (v) { const t = v.currentTime, play = !v.paused, rate = v.playbackRate; v.src = url(showingSrc ? srcPath : path); v.onloadeddata = () => { v.currentTime = t; v.playbackRate = rate; if (play) v.play(); v.onloadeddata = null; }; }
    else $('#kplImg').src = url(showingSrc ? srcPath : path);
  };
  const key = e => {
    if (!document.body.contains(el)) return;
    const k = e.key;
    if (k === 'Escape') { close(); } else if (v && k === ' ') { v.paused ? v.play() : v.pause(); }
    else if (v && k === 'ArrowLeft') { v.pause(); v.currentTime = Math.max(0, v.currentTime - 1 / fps); } else if (v && k === 'ArrowRight') { v.pause(); v.currentTime += 1 / fps; }
    else if ((k === 'b' || k === 'B') && $('#kplAB')) $('#kplAB').click(); else return;
    e.preventDefault(); e.stopPropagation();
  };
  addEventListener('keydown', key, true);
};
