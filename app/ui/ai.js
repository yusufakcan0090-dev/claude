/* B.E.K — Yapay zekâ asistanı */
(() => {
  const A = KS.ai = { busy: false, chat: [] };
  const hasKey = () => !!(KS.state.settings && KS.state.settings.gemini_anahtar);
  KS.openUrl = url => KS.api('/api/open_url', { url }).catch(() => window.open(url, '_blank'));
  KS.copy = async text => {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { }
    const t = document.createElement('textarea'); t.value = text; t.style.position = 'fixed'; t.style.opacity = '0';
    document.body.appendChild(t); t.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e) { } t.remove(); return ok;
  };

  /* ================================================================ ASİSTAN */
  const fab = $('#aiNav');
  const dr = document.createElement('aside');
  dr.className = 'ai-drawer'; dr.id = 'aiDrawer';
  dr.innerHTML = `<div class="ai-head"><div><b>✨ Asistan</b><small>Yaz, ben yapayım</small></div>
      <button class="btn ghost sm" id="aiNew" title="Yeni sohbet">Yeni</button><button class="icon-btn" id="aiClose">${KS.icon.x}</button></div>
    <div class="ai-msgs" id="aiMsgs"></div>
    <div class="ai-sugg" id="aiSugg"></div>
    <form class="ai-in" id="aiForm"><textarea id="aiText" rows="1" placeholder="Örn: Açık videoyu anime modeliyle 4K yap"></textarea><button class="btn primary" id="aiSend" title="Gönder">➤</button></form>`;
  document.body.appendChild(dr);
  const msgs = $('#aiMsgs', dr), txt = $('#aiText', dr);
  const SUGG = ['Açık videonun kalitesini artır', 'Bu videoyu anime modeliyle 4K yap', 'Son kaydedilen dosyaları göster', 'Dönüştür sayfasını aç'];
  const md = s => KS.esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\n/g, '<br>');
  A.render = () => {
    if (!hasKey()) {
      msgs.innerHTML = `<div class="ai-setup"><b>Asistanı açmak için ücretsiz bir Gemini anahtarı gerekiyor</b>
        <ol><li><a href="#" id="aiGetKey">Google AI Studio</a>'yu aç, Google hesabınla gir</li><li><b>Create API key</b>'e bas, anahtarı kopyala</li><li>Aşağıya yapıştır, <b>Kaydet</b>'e bas</li></ol>
        <div class="ai-keyrow"><input class="inp" id="aiKey" type="password" placeholder="AIza..."><button class="btn primary sm" id="aiKeySave">Kaydet</button></div>
        <small>Ücretsiz sürümde gönderdiğin yazılar Google'ın modellerini geliştirmek için kullanılabilir. Anahtar sadece bu bilgisayarda saklanır.</small></div>`;
      $('#aiGetKey', msgs).onclick = e => { e.preventDefault(); KS.openUrl('https://aistudio.google.com/apikey'); };
      $('#aiKeySave', msgs).onclick = () => A.saveKey($('#aiKey', msgs).value, $('#aiKeySave', msgs));
      $('#aiSugg', dr).innerHTML = ''; return;
    }
    msgs.innerHTML = A.chat.length ? A.chat.map(m => m.rol === 'is' ? A.jobCard(m.id) : `<div class="ai-m ${m.rol === 'sen' ? 'me' : 'bot'}${m.err ? ' err' : ''}">${md(m.metin)}</div>`).join('')
      : `<div class="ai-hello"><b>Merhaba! 👋</b><span>Video ve fotoğraf kalitesini artırma, dosya dönüştürme gibi işleri benden isteyebilirsin.</span></div>`;
    if (A.busy) msgs.insertAdjacentHTML('beforeend', '<div class="ai-m bot typing"><i></i><i></i><i></i></div>');
    A.paintJobs();
    $('#aiSugg', dr).innerHTML = A.chat.length ? '' : SUGG.map(s => `<button class="chip">${s}</button>`).join('');
    $$('#aiSugg .chip', dr).forEach(b => b.onclick = () => { txt.value = b.textContent; A.send(); });
    msgs.scrollTop = msgs.scrollHeight;
  };
  A.saveKey = async (k, btn) => {
    k = (k || '').trim(); if (!k) return;
    if (btn) { btn.disabled = true; btn.textContent = 'Deneniyor...'; }
    try {
      const r = await KS.api('/api/ai/test', { key: k });
      KS.state.settings.gemini_anahtar = k;
      KS.toast('✨ Yapay zekâ bağlandı' + (r.model ? ` (${KS.esc(r.model)})` : ''), 'ok');
      A.render(); if (KS.page === 'settings') KS.renderSettings();
    } catch (e) { KS.toast(KS.esc(e.message), 'err'); }
    finally { if (btn) { btn.disabled = false; btn.textContent = 'Kaydet'; } }
  };
  A.open = async () => {
    dr.classList.add('show'); fab.classList.add('on');
    try { const r = await KS.api('/api/ai/chat'); A.chat = r.chat || []; } catch (e) { }
    A.render(); setTimeout(() => txt.focus(), 200);
  };
  A.close = () => { dr.classList.remove('show'); fab.classList.remove('on'); };
  fab.onclick = () => dr.classList.contains('show') ? A.close() : A.open(); $('#aiClose', dr).onclick = A.close;
  $('#aiNew', dr).onclick = async () => { await KS.api('/api/ai/reset', {}); A.chat = []; A.render(); };
  txt.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); A.send(); } });
  txt.addEventListener('input', () => { txt.style.height = 'auto'; txt.style.height = Math.min(120, txt.scrollHeight) + 'px'; });
  $('#aiForm', dr).onsubmit = e => { e.preventDefault(); A.send(); };
  A.ctx = () => ({ page: KS.page, project: null, kalite: KS.kalite && KS.kalite.src ? KS.kalite.src.path : null });
  A.send = async () => {
    const m = txt.value.trim(); if (!m || A.busy) return;
    txt.value = ''; txt.style.height = 'auto';
    A.chat.push({ rol: 'sen', metin: m }); A.busy = true; A.render();
    const bot = { rol: 'ai', metin: '' }; let bubble = null, status = '';
    const paint = () => {
      if (!bubble) { const t = msgs.querySelector('.typing'); if (t) t.remove(); bubble = document.createElement('div'); bubble.className = 'ai-m bot'; msgs.appendChild(bubble); }
      bubble.innerHTML = md(bot.metin) + (status ? `<div class="ai-st">${KS.esc(status)}…</div>` : '');
      msgs.scrollTop = msgs.scrollHeight;
    };
    const acts = [];
    try {
      const res = await fetch('/api/ai/stream', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: m, ctx: A.ctx() }) });
      if (!res.ok || !res.body) throw new Error('Sunucu hatası ' + res.status);
      const rd = res.body.getReader(), dec = new TextDecoder(); let buf = '';
      for (;;) {
        const { value, done } = await rd.read(); if (done) break;
        buf += dec.decode(value, { stream: true });
        let i;
        while ((i = buf.indexOf('\n\n')) >= 0) {
          const line = buf.slice(0, i).trim(); buf = buf.slice(i + 2);
          if (!line.startsWith('data:')) continue;
          const ev = JSON.parse(line.slice(5));
          if (ev.type === 'text') { bot.metin += ev.text; status = ''; paint(); }
          else if (ev.type === 'tool') { status = ev.label; paint(); }
          else if (ev.type === 'actions') { for (const a of ev.actions || []) { acts.push(a); if (a.type === 'job') { if (bot.metin.trim()) { A.chat.push({ ...bot }); bot.metin = ''; } bubble = null; } await A.act(a); } }
          else if (ev.type === 'error') { bot.metin = ev.message; bot.err = true; }
          else if (ev.type === 'done') { if (ev.reply && !bot.metin.trim()) bot.metin = ev.reply; for (const a of ev.actions || []) await A.act(a); }
        }
      }
      KS.kickJobs && KS.kickJobs();
    } catch (e) { bot.metin = e.message; bot.err = true; }
    finally { if (bot.metin.trim() || bot.err) A.chat.push(bot); A.busy = false; A.render(); }
  };
  /* sohbet içi iş kartı: yüzde, kalan süre, bitince düğme */
  const dur = s => { s = Math.max(0, Math.round(s || 0)); return s < 60 ? `${s} sn` : s < 3600 ? `${Math.floor(s / 60)} dk ${s % 60} sn` : `${Math.floor(s / 3600)} sa ${Math.floor(s % 3600 / 60)} dk`; };
  A.jobCard = id => {
    const j = (KS.state.jobs || []).find(x => x.id === id);
    if (!j) return `<div class="ai-job" data-job="${id}"><b>İş</b><span>bekleniyor…</span></div>`;
    const p = Math.round((j.progress || 0) * 100), ex = j.extra || {}, ok = j.status === 'bitti', bad = j.status === 'hata';
    const eta = ex.eta != null ? ` · kalan ~${dur(ex.eta)}` : (j.status === 'calisiyor' && p > 3 && ex.elapsed ? ` · kalan ~${dur(ex.elapsed * (100 - p) / p)}` : '');
    const r = j.result || {};
    const btn = ok && r.path ? `<button class="btn ghost sm" data-reveal="${KS.esc(r.path)}">Klasörde göster</button>` : '';
    return `<div class="ai-job ${ok ? 'ok' : bad ? 'bad' : ''}" data-job="${id}"><div class="ai-job-t"><b>${ok ? '✓ ' : bad ? '✕ ' : ''}${KS.esc(j.title)}</b><span>${ok ? 'Bitti' : bad ? 'Hata' : '%' + p + eta}</span></div>
      ${ok || bad ? '' : `<div class="kq-pbar"><i style="width:${p}%"></i></div>`}<small>${KS.esc(bad ? j.message : ok ? j.message : (ex.asama || j.message || ''))}</small>${btn ? `<div class="ai-job-b">${btn}</div>` : ''}</div>`;
  };
  A.paintJobs = () => {
    $$('.ai-job[data-job]', msgs).forEach(el => { const h = A.jobCard(el.dataset.job); if (el.outerHTML !== h) { const t = document.createElement('div'); t.innerHTML = h; el.replaceWith(t.firstElementChild); } });
    $$('[data-reveal]', msgs).forEach(b => b.onclick = () => KS.api('/api/reveal', { path: b.dataset.reveal }));
  };
  KS.hooks.jobTick.push(() => { if (dr.classList.contains('show')) A.paintJobs(); });
  A.act = async a => {
    try {
      if (a.type === 'job') { A.chat.push({ rol: 'is', id: a.id }); KS.trackJob(a.id); A.render(); return; }
      if (a.type === 'go') KS.go(a.page);
    } catch (e) { }
  };

  /* ================================================================ iş bitince */
  KS.hooks.jobDone.push(j => {
    const r = j.result || {};
    if (j.status !== 'bitti') return;
    if (j.kind === 'gorsel' && r.path) {
      if (KS.page === 'kalite' && KS.kalite) { KS.kalite.load(r.path); KS.toast('✓ ' + KS.esc(r.name), 'ok', [{ label: 'Klasörde göster', fn: () => KS.api('/api/reveal', { path: r.path }) }]); }
      else KS.toast('✓ Görsel hazır: ' + KS.esc(r.name), 'ok', [{ label: 'Klasörde göster', primary: true, fn: () => KS.api('/api/reveal', { path: r.path }) }]);
    }
  });

})();
