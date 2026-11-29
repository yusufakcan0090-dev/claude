/* B.E.K — Araçlar: Konuşmayı Temizle, Ağır Çekim, Toplu Kalite */
(() => {
  const A = KS.araclar = { job: {}, f: {}, o: { guc: 'tam', kat: 4, ses: 'yok' }, files: [] };
  const host = $('#arHost');
  const esc = KS.esc;
  const seg = (k, list) => `<div class="seg kq-seg ar-seg" data-k="${k}">${list.map(([v, n]) => `<button data-v="${v}" class="${String(A.o[k]) === String(v) ? 'on' : ''}">${n}</button>`).join('')}</div>`;
  const fmtDur = s => s == null ? '' : `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  const findJob = id => id && (KS.state.jobs || []).find(x => x.id === id);
  const running = j => j && (j.status === 'calisiyor' || j.status === 'bekliyor');

  const jobHtml = j => {
    if (!j) return '';
    const p = Math.round((j.progress || 0) * 100), run = running(j), ex = j.extra || {};
    const eta = ex.eta != null && run ? ` · kalan ~${ex.eta < 60 ? Math.max(1, Math.round(ex.eta)) + ' sn' : Math.round(ex.eta / 60) + ' dk'}` : '';
    const r = j.result || {};
    return `<div class="ar-job ${j.status === 'hata' ? 'bad' : j.status === 'bitti' ? 'ok' : ''}">
      <div class="ar-job-t"><b>${run ? esc(j.message || 'Hazırlanıyor...') : j.status === 'bitti' ? '✓ ' + esc(j.message) : '✕ ' + esc(j.message)}</b><span>${run ? '%' + p + eta : ''}</span></div>
      ${run ? `<div class="kq-pbar big"><i style="width:${p}%"></i></div><button class="btn sm" data-iptal="${j.id}">İptal</button>` : ''}
      ${j.status === 'bitti' && r.path ? `<div class="ar-job-b"><button class="btn sm primary" data-oynat="${esc(r.path)}">▶ Oynat</button><button class="btn sm" data-klasor="${esc(r.path)}">Klasörde göster</button></div>` : ''}
    </div>`;
  };
  const fileRow = (id, f, kinds) => f
    ? `<div class="ar-file"><span class="ar-fi">${f.kind === 'audio' ? '🎵' : f.kind === 'image' ? '🖼' : '🎬'}</span><div><b>${esc(f.name)}</b><small>${f.duration ? fmtDur(f.duration) : ''}</small></div><button class="btn sm" data-sec="${id}" data-kinds="${kinds}">Değiştir</button></div>`
    : `<button class="ar-drop" data-sec="${id}" data-kinds="${kinds}"><b>Dosya seç</b><small>${kinds.includes('audio') ? 'Video ya da ses dosyası' : 'Video dosyası'}</small></button>`;

  const TOOLS = [
    { id: 'konusma', icon: '🎙️', c: '#22c55e', t: 'Konuşmayı Temizle', d: 'Yapay zekâ konuşmayı ayırır; uğultu, fan, rüzgâr, klavye ve kalabalık sesini siler. Ekran kartı gerekmez.',
      body: () => `${fileRow('konusma', A.f.konusma, 'video,audio')}
        <div class="kq-h">Temizleme gücü</div>${seg('guc', [['hafif', 'Hafif'], ['orta', 'Orta'], ['tam', 'Tam']])}
        <p class="ar-note">Konuşma videoları için. Arkada müzik varsa müzik de kısılır; o zaman "Hafif" seç.</p>` },
    { id: 'agir', icon: '🐢', c: '#38bdf8', t: 'Ağır Çekim', d: 'Yapay zekâ kareler arasına yeni kareler çizer; takılmayan, akıcı ağır çekim.',
      body: () => `${fileRow('agir', A.f.agir, 'video')}
        <div class="kq-h">Ne kadar yavaş</div>${seg('kat', [['2', '2x'], ['4', '4x'], ['8', '8x']])}
        <div class="kq-h">Ses</div>${seg('ses', [['yok', 'Sessiz'], ['yavas', 'Yavaşlatılmış ses']])}
        <p class="ar-note">Video ${A.o.kat} kat uzun olur${A.f.agir && A.f.agir.duration ? ` (${fmtDur(A.f.agir.duration)} → ${fmtDur(A.f.agir.duration * A.o.kat)})` : ''}. Kısa parçalarda en güzel sonucu verir.</p>` },
    { id: 'toplu', icon: '📚', c: '#a78bfa', t: 'Toplu Kalite Artırma', d: 'Birden fazla video ve fotoğrafı Kalite sayfasındaki ayarlarla sırayla işler.',
      body: () => `${A.files.length ? `<div class="ar-list">${A.files.map((f, i) => `<div class="ar-li"><span>${f.kind === 'image' ? '🖼' : '🎬'}</span><b>${esc(f.name)}</b><small>${f.dur ? fmtDur(f.dur) : ''}</small><button class="ar-x" data-sil="${i}" title="Listeden çıkar">✕</button></div>`).join('')}</div>` : ''}
        <button class="ar-drop" data-coklu><b>${A.files.length ? '+ Dosya ekle' : 'Dosyaları seç'}</b><small>Birden fazla seçebilirsin</small></button>
        <p class="ar-note">Kalite sayfasında en son kullandığın ayarlar kullanılır (model, büyütme, renk, FPS...). Biri hata verirse diğerlerine devam eder.</p>` },
  ];

  A.render = () => {
    host.innerHTML = TOOLS.map(x => {
      const j = findJob(A.job[x.id]);
      const ready = x.id === 'toplu' ? A.files.length : A.f[x.id];
      return `<section class="ar-tool" style="--c:${x.c}" data-tool="${x.id}">
        <div class="ar-th"><span class="ar-ic">${x.icon}</span><div><b>${x.t}</b><small>${x.d}</small></div></div>
        <div class="ar-tb">${x.body()}</div>
        <div class="ar-tf">${jobHtml(j)}${running(j) ? '' : `<button class="btn primary ar-go" data-basla="${x.id}" ${ready ? '' : 'disabled'}>${x.id === 'konusma' ? 'Temizle' : x.id === 'agir' ? 'Ağır çekim yap' : `${A.files.length || ''} dosyayı işle`}</button>`}</div>
      </section>`;
    }).join('');
    bind();
  };

  const pickOne = async kinds => {
    const f = await KS.api('/api/pick_any', {});
    if (!f || !f.path) return null;
    if (f.error) { KS.toast(esc(f.error), 'err'); return null; }
    if (!kinds.split(',').includes(f.kind)) { KS.toast(kinds.includes('audio') ? 'Bir video ya da ses dosyası seç' : 'Bir video dosyası seç', 'err'); return null; }
    return f;
  };
  function bind() {
    $$('.ar-seg', host).forEach(g => $$('button', g).forEach(b => b.onclick = () => { A.o[g.dataset.k] = isNaN(+b.dataset.v) ? b.dataset.v : +b.dataset.v; A.render(); }));
    $$('[data-sec]', host).forEach(b => b.onclick = async () => { try { const f = await pickOne(b.dataset.kinds); if (f) { A.f[b.dataset.sec] = f; A.render(); } } catch (e) { KS.toast(esc(e.message), 'err'); } });
    const ck = $('[data-coklu]', host);
    if (ck) ck.onclick = async () => {
      try {
        const r = await KS.api('/api/donustur/pick', {});
        const add = (r.files || []).filter(f => !f.error && (f.kind === 'video' || f.kind === 'image'));
        if ((r.files || []).length && !add.length) KS.toast('Video ya da fotoğraf seç', 'err');
        add.forEach(f => { if (!A.files.some(x => x.path === f.path)) A.files.push(f); });
        A.render();
      } catch (e) { KS.toast(esc(e.message), 'err'); }
    };
    $$('[data-sil]', host).forEach(b => b.onclick = () => { A.files.splice(+b.dataset.sil, 1); A.render(); });
    $$('[data-iptal]', host).forEach(b => b.onclick = () => KS.api('/api/jobs/' + b.dataset.iptal + '/cancel', {}).catch(() => { }));
    $$('[data-oynat]', host).forEach(b => b.onclick = () => KS.api('/api/play', { path: b.dataset.oynat }));
    $$('[data-klasor]', host).forEach(b => b.onclick = () => KS.api('/api/reveal', { path: b.dataset.klasor }));
    $$('[data-basla]', host).forEach(b => b.onclick = async () => {
      const id = b.dataset.basla;
      try {
        let r;
        if (id === 'konusma') r = await KS.api('/api/arac/konusma', { path: A.f.konusma.path, guc: A.o.guc });
        else if (id === 'agir') r = await KS.api('/api/arac/agir', { path: A.f.agir.path, kat: A.o.kat, ses: A.o.ses });
        else {
          const son = (KS.state.settings || {}).kalite_son || {};
          r = await KS.api('/api/arac/toplu', { paths: A.files.map(f => f.path), opts: (KS.kalite && KS.kalite.opts) || son.opts || null });
        }
        if (r.error) throw new Error(r.error);
        A.job[id] = r.job; KS.trackJob(r.job); A.render();
      } catch (e) { KS.toast(esc(e.message), 'err'); }
    });
  }

  // iş durumu: Araçlar açıkken canlı yenilenir
  KS.hooks.jobTick.push(() => { if (KS.page === 'araclar' && Object.values(A.job).some(id => id)) A.render(); });
  KS.hooks.page = KS.hooks.page || [];
  KS.hooks.page.push(p => { if (p === 'araclar') A.render(); });
  A.render();
})();
