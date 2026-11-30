/* Kesit Stüdyosu — Kalite Artır (yapay zekâ ile netleştirme, önce/sonra önizleme) */
(() => {
  const Q = KS.kalite = { src: null, opts: null, split: .5, zoom: 1, pan: { x: 0, y: 0 } };
  const view = $('#kqView'), stage = $('#kqStage'), aImg = $('#kqAfter'), bImg = $('#kqBefore'), bWrap = $('#kqBeforeWrap'), handle = $('#kqHandle');
  /* sade model listesi: 4 seçenek yeter */
  const MODELS = [
    ['anime_pro', '🎌', 'Anime', 'Anime ve çizgi film. Çizgiler temiz, renkler pürüzsüz.', 'Önerilen', 'Orta hız'],
    ['ultra', '🎥', 'Gerçek görüntü', 'Yayın, kamera, oyun. En keskin ve detaylı sonuç.', 'En kaliteli', 'Yavaş'],
    ['hizli', '⚡', 'Hızlı', 'Çabuk biter, yine de iyi görünür. Uzun videolar için.', '', 'Hızlı'],
    ['klasik', '🔧', 'Yapay zekâsız', 'Sadece büyütür, detay eklemez. Ekran kartı gerekmez.', '', 'Çok hızlı']];
  const MODEL_ESKI = { gercek: 'ultra', dogal: 'ultra', hifi: 'ultra', anime: 'anime_pro' };  // eski kayıtlı ayarlar
  const modelCards = cur => `<div class="kq-seg kq-models2" data-k="model">${MODELS.map(([v, ic, n, d, tag, sp]) => `<button data-v="${v}" class="${cur === v ? 'on' : ''}"><span class="km-ic">${ic}</span><span class="km-t"><b>${n}</b>${tag ? `<em>${tag}</em>` : ''}</span><small>${d}</small><i>${sp}</i></button>`).join('')}</div>`;
  const ICON = { boyut: '📐', ai: '🧠', yuz: '🙂', net: '🔍', renk: '🎨', fps: '🎞️', cikti: '💾', uzman: '⚙️', koruma: '🛡️' };
  /* tek tıkla en iyi sonuç */
  const PRESETS = {
    anime: ['🎌 Anime', 'Anime / çizgi film için en iyi', { model: 'anime_pro', supersample: true, keskin: 35, detay: 0, gurultu: 35, yumusat: 25, blok: true, bant: true, yuz: false, doygun: 8, kontrast: 4, oto_renk: false, ai_guc: 100, gren: 0, titreme: 0, kayipsiz: false, kalite: 'yuksek' }],
    gercek: ['🎥 Gerçek video', 'Yayın, vlog, film için en iyi', { supersample: false, model: 'ultra', keskin: 60, detay: 25, gurultu: 25, yumusat: 0, blok: true, bant: false, yuz: true, yuz_guc: 60, doygun: 5, kontrast: 0, oto_renk: false, ai_guc: 85, gren: 0, titreme: 0, kayipsiz: false, kalite: 'yuksek', yuz_model: 'codeformer' }],
    eski: ['📼 Düşük kalite', 'Eski, bulanık, çok sıkıştırılmış videolar', { supersample: false, model: 'ultra', keskin: 55, detay: 15, gurultu: 55, yumusat: 15, blok: true, bant: true, yuz: true, yuz_guc: 75, doygun: 10, kontrast: 5, oto_renk: true, ai_guc: 100, gren: 0, titreme: 20, kayipsiz: false, kalite: 'yuksek', yuz_model: 'codeformer' }],
    ust: ['💎 Üst Düzey', 'Gerçek video, en yüksek kalite (yavaş)', { model: 'ultra', supersample: true, keskin: 55, detay: 20, gurultu: 20, yumusat: 0, blok: true, bant: true, yuz: true, yuz_model: 'codeformer', yuz_guc: 70, doygun: 5, kontrast: 0, oto_renk: false, ai_guc: 100, gren: 0, titreme: 40, kayipsiz: true, kalite: 'ust', codec: 'h265' }],
    anime_ust: ['💎 Anime Üst Düzey', 'Anime, en yüksek kalite (yavaş)', { model: 'anime_pro', supersample: true, keskin: 40, detay: 0, gurultu: 35, yumusat: 25, blok: true, bant: true, yuz: false, doygun: 8, kontrast: 4, oto_renk: false, ai_guc: 100, gren: 0, titreme: 30, kayipsiz: true, kalite: 'ust', codec: 'h265' }],
    hizli: ['⚡ Hızlı', 'Çabuk bitsin, yine iyi görünsün', { supersample: false, model: 'hizli', keskin: 50, detay: 10, gurultu: 25, yumusat: 0, blok: true, bant: false, yuz: false, doygun: 0, kontrast: 0, oto_renk: false, ai_guc: 100, gren: 0, titreme: 0, kayipsiz: false, kalite: 'yuksek' }],
  };
  const TARGETS = [['kaynak', 'Aynı'], ['720', '720p'], ['1080', '1080p'], ['1440', '2K'], ['2160', '4K'], ['ozel', 'Özel']];
  const FPS = [['kaynak', 'Aynı'], ['30', '30'], ['60', '60'], ['90', '90'], ['120', '120'], ['ozel', 'Özel']];
  const fmt = s => { s = Math.max(0, s || 0); return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`; };

  Q.load = async (path, opts, quiet) => {
    try {
      const r = await KS.api('/api/kalite/info?path=' + encodeURIComponent(path));
      if (Q.done && Q.done.src !== r.path) { Q.done = null; const jb = $('#kqJob'); if (jb) jb.dataset.mode = ''; }  // başka dosya açıldı: önceki sonucun kutusu kalmasın
      Q.stopPlay(); Q.src = r; Q.opts = Object.assign({}, DEF, r.opts, opts || {}, opts ? {} : { bas: 0, bit: 0 }); delete Q.opts.yavas; delete Q.opts.yavas_ses;  // ağır çekim ayarı Kalite'ye taşınmasın
      $('#page-kalite').classList.toggle('kq-photo', !!r.image);
      $('#kqName').textContent = r.image ? `${r.name} · ${r.width}×${r.height} · Fotoğraf` : `${r.name} · ${r.width}×${r.height} · ${Math.round(r.fps)} FPS · ${fmt(r.duration)}`;
      Q.playBtn();
      const t = $('#kqT'); t.max = Math.max(.1, r.duration - .05).toFixed(2); t.value = Math.min(r.duration / 3, r.duration).toFixed(2); KS.paintRange(t);
      $('#kqDur').textContent = fmt(r.duration);
      $('#kqEmpty').hidden = true;
      Q.renderSide(); Q.preview(); Q.remember();
    } catch (e) { if (!quiet) KS.toast(KS.esc(e.message), 'err'); }
  };
  // son açılan video/fotoğraf ve ayarları: program kapanıp açılınca geri gelir
  let remT;
  Q.remember = () => { clearTimeout(remT); remT = setTimeout(() => { if (Q.src && Q.src.path) KS.api('/api/settings', { kalite_son: { path: Q.src.path, opts: Q.opts } }).then(r => { KS.state.settings = r; }).catch(() => { }); }, 600); };
  Q.restore = () => {
    if (Q._restored || Q.src) return; Q._restored = true;
    const s = (KS.state.settings || {}).kalite_son; if (s && s.path) Q.load(s.path, s.opts, true);
  };
  // ▶ Oynat: iş bittiyse sonucu (orijinalle karşılaştırmalı), yoksa açık dosyayı oynatır
  /* --- önizleme alanında oynatma: ▶ basınca video tam burada oynar --- */
  const vid = $('#kqVid'), PLAY_SVG = '<svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>', PAUSE_SVG = '<svg viewBox="0 0 24 24"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg>';
  Q.playing = null;  // {path, off}: oynayan dosya ve kaydırıcıya göre zaman farkı
  const vidUrl = async (path, zorla) => (await KS.api('/api/oynat', { path, zorla: !!zorla }));
  const showVid = on => {
    const cmp = on && Q.playing && Q.playing.cmp;
    vid.hidden = !on; $('#kqCnv').hidden = !cmp; $('#kqVTag').hidden = !on || cmp;
    if (Q.w) { stage.hidden = on; handle.hidden = on && !cmp; $('#kqTagL').hidden = on && !cmp; $('#kqTagR').hidden = on && !cmp; }
    if (cmp) { $('#kqTagL').textContent = 'ÖNCE'; $('#kqTagR').textContent = 'SONRA'; }
    vid.classList.toggle('cmp', !!cmp); $('#kqCnv').classList.toggle('cmp', !!cmp);
    $('#kqPlay').innerHTML = on && !vid.paused ? PAUSE_SVG : PLAY_SVG;
    Q.layout();
  };
  Q.stopPlay = () => {
    if (!Q.playing) return;
    vid.pause(); Q.playing = null;
    vid.removeAttribute('src'); vid.load(); vid.removeAttribute('style'); $('#kqCnv').removeAttribute('style');
    showVid(false);
  };
  // önce/sonra: sunucu ikisini TEK videoda yan yana birleştirir (solda önce, sağda sonra); burada çizgiye göre çizilir.
  // tek video = iki taraf her karede aynı an, asla kaymaz / gidip gelmez
  const cnv = $('#kqCnv'), cx = cnv.getContext('2d');
  let drawRaf = 0;
  const draw = () => {
    drawRaf = 0;
    if (!Q.playing || !Q.playing.cmp) return;
    const cw = Q.playing.cw, ch = Q.playing.ch;
    if (vid.readyState >= 2 && cw) {
      if (cnv.width !== cw || cnv.height !== ch) { cnv.width = cw; cnv.height = ch; }
      const box = cnv.getBoundingClientRect(), vr = view.getBoundingClientRect();
      const lx = Math.max(0, Math.min(cw, (vr.left + vr.width * Q.split - box.left) / (box.width || 1) * cw));
      cx.drawImage(vid, cw, 0, cw, ch, 0, 0, cw, ch);                      // sonra (sağ yarı) tamamı
      if (lx > 0) cx.drawImage(vid, 0, 0, lx, ch, 0, 0, lx, ch);           // önce (sol yarı), çizginin soluna
    }
    drawRaf = requestAnimationFrame(draw);
  };
  const syncB = () => { if (!drawRaf && Q.playing && Q.playing.cmp) drawRaf = requestAnimationFrame(draw); };
  // iki videoyu aynı kareye getirip birlikte başlatır (karşılaştırmada iki taraf hep aynı an)
  const seekTo = (v, t) => new Promise(res => {
    if (Math.abs(v.currentTime - t) < 0.001 && v.readyState >= 2) return res();
    const done = () => { v.removeEventListener('seeked', done); clearTimeout(to); res(); };
    const to = setTimeout(done, 3000);
    v.addEventListener('seeked', done); v.currentTime = t;
  });
  const ready = v => new Promise(res => { if (v.readyState >= 1) return res(); const f = () => { v.removeEventListener('loadedmetadata', f); res(); }; v.addEventListener('loadedmetadata', f); setTimeout(res, 5000); });
  Q.syncStart = async (start, play = true) => {
    if (!Q.playing) return;
    Q._syncing = true;
    vid.pause();
    await ready(vid);
    await seekTo(vid, Math.max(0, start));
    Q._syncing = false;
    syncB();
    if (!Q.playing || !play) return;
    await vid.play().catch(() => { });
  };
  // önizleme videosu: işlem yapılmadıysa bulunduğun yerden 4 sn tüm ayarlarla işlenir, sonra önce/sonra oynar
  Q.klip = null;  // {job, t}
  const klipCancel = () => { if (Q.klip && Q.klip.job) KS.api(`/api/jobs/${Q.klip.job}/cancel`, {}).catch(() => { }); Q.klip = null; clearInterval(Q._klipT); $('#kqLoad').hidden = true; $('#kqLoadX').hidden = true; };
  $('#kqLoadX').onclick = e => { e.stopPropagation(); klipCancel(); };
  const klipStart = async () => {
    const sure = +($('#kqKlipS').value || 5), cur = +tIn.value, oj = JSON.stringify(Q.opts);
    const L = Q.lastKlip;
    if (L && L.src === Q.src.path && L.oj === oj && L.sure === sure && cur >= L.t - 0.05 && cur < L.t + sure - 0.3) return Q.togglePlay({ path: L.path, src: Q.src.path, off: L.t, at: cur - L.t });
    const r = await KS.api('/api/kalite/klip', { path: Q.src.path, t: +tIn.value, opts: Q.opts, sure });
    if (r.ready) { Q.lastKlip = { path: r.path, t: r.t, sure, oj, src: Q.src.path }; return Q.togglePlay({ path: r.path, src: Q.src.path, off: r.t }); }
    Q.klip = { job: r.job, t: r.t, sure, oj };
    $('#kqLoad').hidden = false; $('#kqLoadT').textContent = `Önizleme videosu hazırlanıyor (${sure} sn)...`; $('#kqLoadX').hidden = false;
    KS.trackJob(r.job);
    clearInterval(Q._klipT);
    Q._klipT = setInterval(() => {
      if (!Q.klip) return clearInterval(Q._klipT);
      const j = (KS.state.jobs || []).find(x => x.id === Q.klip.job);
      if (!j) return;
      if (j.status === 'bitti' && j.result && j.result.path) { const t = Q.klip.t; Q.lastKlip = { path: j.result.path, t, sure: Q.klip.sure, oj: Q.klip.oj, src: Q.src.path }; Q.klip = null; clearInterval(Q._klipT); $('#kqLoad').hidden = true; $('#kqLoadX').hidden = true; if (KS.page === 'kalite') Q.togglePlay({ path: j.result.path, src: Q.src.path, off: t }); else KS.toast('Önizleme videosu hazır: Kalite sayfasında ▶ ile oynat.', 'ok'); }
      else if (j.status === 'hata') { Q.klip = null; clearInterval(Q._klipT); $('#kqLoad').hidden = true; $('#kqLoadX').hidden = true; }
      else $('#kqLoadT').textContent = j.status === 'bekliyor' ? 'Önizleme videosu sırada bekliyor...' : `Önizleme videosu hazırlanıyor %${Math.round((j.progress || 0) * 100)}`;
    }, 400);
  };
  Q.togglePlay = async (klip) => {
    if (Q.klip) { KS.toast('Önizleme hazırlanıyor, bitince kendiliğinden oynayacak.'); return; }  // hazırlanırken basmak bir şeyi bozmasın
    if (Q.playing) { if (vid.paused) Q.syncStart(vid.ended || vid.currentTime >= (vid.duration || 1e9) - 0.05 ? 0 : vid.currentTime); else vid.pause(); return; }
    const res = klip && klip.path ? klip : (Q.done && Q.done.path ? Q.done : null), path = res ? res.path : (Q.src && Q.src.path);
    if (!path || (Q.src && Q.src.image && !res)) return;
    if (!res && Q.src && !Q.src.image) { try { await klipStart(); } catch (e) { KS.toast(KS.esc(e.message), 'err'); } return; }
    const off = res ? (res.off != null ? +res.off : +(Q.opts.bas || 0)) : 0;  // sonuç videosu seçilen aralığın başından başlar
    $('#kqLoad').hidden = false; $('#kqLoadT').textContent = 'Oynatma hazırlanıyor...';
    try {
      let r = null;
      // bitmiş sonuç + aynı ekran şekli: önce/sonra yan yana (çizgiyle) oynar
      const cmp = !!(res && Q.src && Q.w && (!Q.opts.bicim || Q.opts.bicim === 'kaynak') && Q.zoom >= 1);
      let rb = null;
      if (cmp) { try { rb = await KS.api('/api/oynat_cmp', { a: path, b: Q.src.path, off }); r = rb; } catch (e) { rb = null; } }
      if (!r) r = await vidUrl(path);
      Q.playing = { path, off, dene: !rb && r.dene, cmp: !!rb, cw: rb ? rb.w : 0, ch: rb ? rb.h : 0, klip: !!(klip && klip.path) };
      $('#kqVTag').textContent = res ? 'SONUÇ' : 'ORİJİNAL'; $('#kqVTag').classList.toggle('src', !res);
      const start = Q.playing.klip ? Math.max(0, +(klip.at || 0)) : Math.max(0, +tIn.value - off);
      vid.src = r.url;
      showVid(true);
      await Q.syncStart(start);
    } catch (e) { Q.playing = null; KS.toast(KS.esc(e.message), 'err'); }
    finally { $('#kqLoad').hidden = true; }
  };
  vid.onerror = async () => {
    if (!Q.playing) return;
    if (Q.playing.dene) {  // H.265 bu bilgisayarda açılmadı: oynatılabilir kopya
      Q.playing.dene = false; $('#kqLoad').hidden = false; $('#kqLoadT').textContent = 'Oynatma hazırlanıyor...';
      try { const r = await vidUrl(Q.playing.path, true); const t = vid.currentTime; vid.src = r.url; vid.currentTime = t; vid.play().catch(() => { }); } catch (e) { Q.stopPlay(); }
      finally { $('#kqLoad').hidden = true; }
      return;
    }
    Q.stopPlay(); KS.toast('Bu video burada oynatılamadı.', 'err');
  };
  vid.onplay = vid.onpause = () => { if (Q.playing) { $('#kqPlay').innerHTML = vid.paused ? PLAY_SVG : PAUSE_SVG; if (!Q._syncing) syncB(); } };
  vid.onratechange = () => syncB();
  vid.ontimeupdate = () => {
    if (!Q.playing || !Q.src) return;
    const t = Math.min(+tIn.max, vid.currentTime + Q.playing.off);
    tIn.value = t.toFixed(2); $('#kqTime').textContent = fmt(t); KS.paintRange(tIn);
    syncB();
  };
  vid.onended = () => { if (Q.playing) $('#kqPlay').innerHTML = PLAY_SVG; };  // sonda durur, başa sarıp tekrar tekrar oynamaz
  $('#kqPlay').onclick = () => Q.togglePlay();
  addEventListener('keydown', e => {
    if (Q.klip && e.key === 'Escape' && KS.page === 'kalite') { klipCancel(); e.preventDefault(); return; }
    if (!Q.playing || KS.page !== 'kalite' || /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) || KS.modalOpen()) return;
    const sf = (Q.src && Q.src.fps) || 30, of = Q.opts.fps === 'kaynak' ? sf : Q.opts.fps === 'ozel' ? (+Q.opts.ozel_fps || sf) : (+Q.opts.fps || sf);
    const fps = Q.playing.path === (Q.src && Q.src.path) ? sf : of;  // sonuçta kare adımı çıkış FPS'iyle
    if (e.key === ' ') { Q.togglePlay(); } else if (e.key === 'ArrowLeft') { vid.pause(); vid.currentTime = Math.max(0, vid.currentTime - 1 / fps); }
    else if (e.key === 'ArrowRight') { vid.pause(); vid.currentTime += 1 / fps; } else if (e.key === 'Escape') { Q.stopPlay(); Q.preview(); } else return;
    e.preventDefault(); e.stopPropagation();
  }, true);
  Q.playBtn = () => {
    const b = $('#kqPlay'); if (!b) return;
    const res = !!(Q.done && Q.done.path), vidSrc = !!(Q.src && !Q.src.image);
    b.hidden = !(vidSrc || res);
    b.title = res ? 'Sonucu oynat: solda orijinal, sağda sonuç' : 'Önizleme: seçili süre tüm ayarlarla işlenir, sonra önce/sonra oynar';
    b.classList.toggle('done', res);
    const ks = $('#kqKlipS'); if (ks) ks.hidden = !vidSrc || res;
  };
  $('#kqPick').onclick = async () => { try { const f = await KS.api('/api/pick_any', {}); if (f && f.path) { if (f.kind && f.kind !== 'video' && f.kind !== 'image') return KS.toast('Bir video ya da fotoğraf seç', 'err'); Q.load(f.path); } } catch (e) { KS.toast(KS.esc(e.message), 'err'); } };

  /* --- ayarlar --- */
  // "Ad · açıklama" ya da "Ad (açıklama)": açıklama küçük ikinci satıra
  const segLab = n => { const m = String(n).match(/^(.+?)\s*(?:·\s*(.+)|\((.+)\))$/); return m ? [m[1], m[2] || m[3]] : [String(n), '']; };
  const seg = (key, list, cur) => {
    const labs = list.map(x => segLab(x[1])), sub = labs.some(l => l[1]), n = list.length;
    const cols = labs.every(l => l[0].length <= (sub ? 4 : 7)) ? Math.min(n, 6) : n <= 3 ? n : n === 4 ? 2 : 3;
    return `<div class="seg kq-seg${sub ? ' kq-seg2' : ''}${sub && cols >= 3 ? ' kq-narrow' : ''}" data-k="${key}" style="--c:${cols}">${list.map(([v, , tip], i) => `<button data-v="${v}" class="${String(cur) === String(v) ? 'on' : ''}" ${tip ? `title="${tip}"` : ''}><b>${labs[i][0]}</b>${labs[i][1] ? `<small>${labs[i][1]}</small>` : ''}</button>`).join('')}</div>`;
  };
  const sl = (key, label, min, max, cur, hint) => `<div class="kq-sl"><div><span>${label}</span><b id="kqv_${key}">${cur}</b></div><input type="range" min="${min}" max="${max}" value="${cur}" data-r="${key}">${hint ? `<small>${hint}</small>` : ''}</div>`;
  const DEF = { model: 'hizli', olcek: 2, hedef: 'x2', keskin: 65, gurultu: 25, blok: true, parlak: 0, kontrast: 0, doygun: 0, fps: 'kaynak', fps_ai: true,
    yuz: false, yuz_guc: 70, yuz_model: 'gfpgan', titreme: 30, kayipsiz: false, ai_guc: 100, detay: 35, yumusat: 25, bant: false, sicaklik: 0, golge: 0, parlak_alan: 0, gamma: 0, vinyet: 0, gren: 0, oto_renk: false,
    kalite: 'yuksek', codec: 'h264', bicim: 'kaynak', bas: 0, bit: 0, ses: true, ses_temizle: false, ses_dengele: false,
    supersample: true, ozel_w: 1920, ozel_h: 0, ozel_fps: 60, crf_ozel: false, crf: 16, enc_hiz: '', ses_kbps: 192, tile: 0, bit10: false, anime_motor: '', gercek_motor: '' };
  Q.DEF = DEF;
  const NOPV = new Set(['crf_ozel', 'crf', 'enc_hiz', 'ses_kbps', 'tile', 'bit10', 'ozel_fps', 'titreme', 'kayipsiz', 'fps', 'fps_ai', 'kalite', 'codec', 'bas', 'bit', 'ses', 'ses_temizle', 'ses_dengele']);
  const chk = (key, label) => `<label class="ae-chk kq-chk"><input type="checkbox" data-c="${key}" ${Q.opts[key] ? 'checked' : ''}>${label}</label>`;
  Q.open = Q.open || {};  // sayfa açılınca bütün gruplar kapalı
  /* her grubun kendi ayarları: "Sıfırla" sadece o grubu varsayılana döndürür */
  // hazır renkler: sadece renk değerlerini değiştirir (keskinlik vb. dokunulmaz); seçmek zorunlu değil
  const RK_KEYS = ['parlak', 'kontrast', 'doygun', 'sicaklik', 'gamma', 'golge', 'parlak_alan'];
  const RENK = {
    anime: ['Canlı anime', { parlak: 5, kontrast: 12, doygun: 35, sicaklik: 15, gamma: 0, golge: 10, parlak_alan: -10 }],
    dogal: ['Doğal', { parlak: 0, kontrast: 5, doygun: 10, sicaklik: 0, gamma: 0, golge: 5, parlak_alan: -5 }],
    sinema: ['Sinematik', { parlak: -4, kontrast: 18, doygun: -10, sicaklik: -10, gamma: -5, golge: -10, parlak_alan: -15 }],
    sicak: ['Sıcak', { parlak: 3, kontrast: 6, doygun: 15, sicaklik: 35, gamma: 0, golge: 5, parlak_alan: -5 }],
    soguk: ['Soğuk', { parlak: 0, kontrast: 8, doygun: 5, sicaklik: -35, gamma: 0, golge: 0, parlak_alan: -5 }],
    soluk: ['Soluk film', { parlak: 4, kontrast: -12, doygun: -25, sicaklik: 8, gamma: 5, golge: 25, parlak_alan: -20 }],
    sb: ['Siyah-beyaz', { parlak: 0, kontrast: 15, doygun: -100, sicaklik: 0, gamma: 0, golge: 0, parlak_alan: -5 }],
  };
  const RENK_RENK = { anime: 'linear-gradient(135deg,#ff7a59,#ffd36b)', dogal: 'linear-gradient(135deg,#6fbf73,#9fd3ff)', sinema: 'linear-gradient(135deg,#1f6f7a,#e0a25a)',
    sicak: 'linear-gradient(135deg,#ff9248,#ffcf70)', soguk: 'linear-gradient(135deg,#4f8dff,#9fe3ff)', soluk: 'linear-gradient(135deg,#b9a68f,#d9cdbb)', sb: 'linear-gradient(135deg,#111,#eee)' };
  const rkOn = v => RK_KEYS.every(k => (+Q.opts[k] || 0) === v[k]);
  const GKEYS = { boyut: ['hedef', 'ozel_w', 'ozel_h'], ai: ['model', 'ai_guc', 'bicim'], yuz: ['yuz', 'yuz_model', 'yuz_guc'],
    net: ['supersample', 'keskin', 'detay', 'gurultu', 'yumusat', 'titreme', 'blok', 'bant'],
    renk: ['oto_renk', 'parlak', 'kontrast', 'doygun', 'sicaklik', 'gamma', 'golge', 'parlak_alan', 'vinyet', 'gren'],
    fps: ['fps', 'fps_ai', 'ozel_fps'], cikti: ['kalite', 'kayipsiz', 'codec', 'ses', 'ses_temizle', 'ses_dengele', 'foto_bicim'],
    uzman: ['crf_ozel', 'crf', 'enc_hiz', 'ses_kbps', 'tile', 'bit10', 'anime_motor', 'gercek_motor'] };
  const changed = id => id === 'koruma' ? !!(Q.kor && (Q.kor.mod !== 'dengeli' || Q.kor.gpu_limit !== 80)) : (GKEYS[id] || []).some(k => Q.opts && DEF[k] !== undefined && String(Q.opts[k]) !== String(DEF[k]));
  const grp = (id, title, body) => `<details class="kq-g" data-g="${id}" ${Q.open[id] ? 'open' : ''}><summary><span class="kq-gi">${(typeof ICON !== 'undefined' && ICON[id]) || '•'}</span>${title}${GKEYS[id] || id === 'koruma' ? `<button class="kq-reset ${changed(id) ? '' : 'off'}" data-reset="${id}" title="Bu bölümü varsayılana döndür">↺ Sıfırla</button>` : ''}<span class="kq-chev"></span></summary><div class="kq-gb">${body}</div></details>`;

  /* --- kendi kaydettiğim ayarlar --- */
  const mine = () => (KS.state.settings && KS.state.settings.kalite_benim) || [];
  const mineHtml = () => mine().length ? `<div class="kq-mine"><span>⭐ Benim ayarlarım</span>${mine().map((m, i) => `<button data-mine="${i}" title="Uygula">${KS.esc(m.ad)}<i data-mdel="${i}" title="Sil">✕</i></button>`).join('')}</div>` : '';
  const saveMine = async list => { KS.state.settings = await KS.api('/api/settings', { kalite_benim: list }); };
  /* --- donanım koruması --- */
  Q.kor = Q.kor || null;
  const KMODES = [['sessiz', '🌙 Sessiz', 'En az yük: aralıklarla mola verir, işlemcinin yarısını kullanır. En yavaş ama en serin.'], ['dengeli', '⚖️ Dengeli', 'Önerilen: ekran kartı 80°C olunca dinlenir, bilgisayar donmaz.'], ['tam', '🚀 Tam güç', 'En hızlı: sadece çok ısınırsa (86°C) durur.']];
  const korumaHtml = () => {
    const k = Q.kor || {}, mod = k.mod || 'dengeli', d = KMODES.find(x => x[0] === mod);
    const lim = k.gpu_limit || 80, col = t0 => t0 >= lim ? '#ff6b6b' : t0 >= lim - 8 ? '#ffb347' : '#7ee2a0';
    const t = [k.gpu_temp != null ? `<span class="kq-live"></span>Ekran kartı: <b style="color:${col(k.gpu_temp)}">${Math.round(k.gpu_temp)}°C</b>${k.gpu_util != null ? ` · %${Math.round(k.gpu_util)} kullanım` : ''}` : '', k.cpu_temp != null ? `İşlemci: <b style="color:${col(k.cpu_temp - 10)}">${k.cpu_temp}°C</b>` : '', k.soguma ? '🌡 soğuması bekleniyor' : k.dinlenme ? '😌 mola' : ''].filter(Boolean).join(' · ');
    return `<div class="seg kq-kor">${KMODES.map(([v, n]) => `<button data-kor="${v}" class="${mod === v ? 'on' : ''}">${n}</button>`).join('')}</div>
      <small class="kq-note">${d[2]}</small>
      <div class="kq-sl"><div><span>Ekran kartı sıcaklık sınırı</span><b id="kqKorV">${k.gpu_limit || 80}°C</b></div><input type="range" min="60" max="90" value="${k.gpu_limit || 80}" id="kqKorLim"></div>
      <div class="kq-sl"><div><span>Ekran kartı kullanım sınırı</span><b id="kqUseV">%${k.gpu_kullanim || 100}</b></div><input type="range" min="50" max="100" step="5" value="${k.gpu_kullanim || 100}" id="kqUse"></div>
      <div class="kq-kor-live" id="kqKorLive">${t || 'Sıcaklık okunamıyor (NVIDIA olmayan kartlarda). Yine de düşük öncelik ve molalar çalışır.'}</div>
      <small class="kq-note">İşler bilgisayarı yormayacak şekilde düşük öncelikte çalışır. Sınır aşılırsa iş kendiliğinden durur, soğuyunca kaldığı yerden devam eder. (Ekran kartları ve işlemciler kendini de korur; bu ek bir güvenlik.)</small>`;
  };
  const korSave = async patch => { const cur = (KS.state.settings && KS.state.settings.koruma) || {}; KS.state.settings = await KS.api('/api/settings', { koruma: { ...cur, ...patch } }); Q.kor = await KS.api('/api/koruma'); };
  Q.korTick = async () => { try { Q.kor = await KS.api('/api/koruma'); const el = $('#kqKorLive'); if (el) { const tmp = document.createElement('div'); tmp.innerHTML = korumaHtml(); el.innerHTML = $('#kqKorLive', tmp).innerHTML; } } catch (e) { } };

  setInterval(() => { if (KS.page === 'kalite' && Q.open.koruma && Q.opts && !document.hidden) Q.korTick(); }, 2000);
  KS.api('/api/koruma').then(r => { Q.kor = r; }).catch(() => { });

  /* --- büyütme ve çözünürlük: kullanıcı kendi seçer, hazır ayarlar değiştirmez --- */
  const UPS = [['kaynak', '1x', 'aynı boyut'], ['x2', '2x', 'önerilen'], ['x3', '3x', ''], ['x4', '4x', ''], ['ozel', 'Özel', 'kendin yaz']];
  const RES = [['720', 'HD', '720p'], ['1080', 'Full HD', '1080p'], ['1440', '2K', '1440p'], ['2160', '4K', '2160p'], ['4320', '8K', '4320p'], ['ozel', 'Özel', 'kendin yaz']];
  const outDims = o => {
    if (!Q.src || !Q.src.width) return null;
    const w = Q.src.width, h = Q.src.height, hd = String(o.hedef), ev = v => v - v % 2;
    if (hd === 'ozel') { let ow = +o.ozel_w || 0, oh = +o.ozel_h || 0; if (!ow && !oh) return [w, h]; if (!ow) ow = Math.round(w * oh / h); if (!oh) oh = Math.round(h * ow / w); return [ev(ow), ev(oh)]; }
    if (hd === 'kaynak') return [ev(w), ev(h)];
    if (/^x\d$/.test(hd)) { const k = +hd[1]; return [ev(w * k), ev(h * k)]; }
    const sh = +hd || 1080; return w >= h ? [ev(Math.round(w * sh / h)), sh] : [sh, ev(Math.round(h * sh / w))];
  };
  const kName = d => { const m = Math.min(...d); return m >= 4320 ? '8K' : m >= 2160 ? '4K' : m >= 1440 ? '2K' : m >= 1080 ? 'Full HD' : m >= 720 ? 'HD' : 'düşük'; };
  const boyutHtml = (o, img) => {
    const d = outDims(o), k = d && Q.src ? Math.max(d[0] / Q.src.width, d[1] / Q.src.height) : 0;
    const tile = ([v, n, sub]) => `<button data-v="${v}" class="${String(o.hedef) === v ? 'on' : ''}"><b>${n}</b>${sub ? `<small>${sub}</small>` : ''}</button>`;
    return `<div class="kq-h">Kaç kat büyüsün?</div><div class="seg kq-seg kq-ups kq-seg2 kq-narrow" data-k="hedef" style="--c:5">${UPS.map(tile).join('')}</div>
      ${o.hedef === 'ozel' ? `<div class="kq-nums"><label class="kq-num"><span>Genişlik</span><input type="number" class="inp" data-n="ozel_w" min="64" max="16384" placeholder="otomatik" value="${o.ozel_w || ''}"></label><b>×</b><label class="kq-num"><span>Yükseklik</span><input type="number" class="inp" data-n="ozel_h" min="64" max="16384" placeholder="otomatik" value="${o.ozel_h || ''}"></label></div><small class="kq-note">Birini boş bırakırsan oran korunur (ör. genişlik 2560, yükseklik boş).</small>` : ''}
      ${d ? `<div class="kq-outd"><span>${Q.src.width}×${Q.src.height}</span><i>→</i><b>${d[0]}×${d[1]}</b><em>${kName(d)}${k > 1.01 ? ' · ' + k.toFixed(1).replace('.', ',') + ' kat büyütme' : k < 0.99 ? ' · küçültme' : ' · aynı boyut'}</em></div>` : ''}
      ${o.bicim && o.bicim !== 'kaynak' ? `<small class="kq-note">Biçim ${o.bicim.slice(0, -1)} seçili: çözünürlük o şekle göre ayarlanır.</small>` : ''}
      ${d && Math.min(...d) > 2160 ? '<small class="kq-note">ℹ️ 4K\'dan büyük: YouTube ve Reels bunu 4K gösterir, dosya çok büyük olur ve uzun sürer. Genelde 2x yeter.</small>' : ''}
      <small class="kq-note">Yapay zekâ seçtiğin boyuta göre kendisi 2x, 3x ya da 4x çalışır.</small>`;
  };
  Q.renderSide = () => {
    if (Q.remember) Q.remember();
    const o = Q.opts, el = $('#kqSide');
    if (!o) { el.innerHTML = ''; return; }
    Object.keys(DEF).forEach(k => { if (o[k] === undefined) o[k] = DEF[k]; });
    if (MODEL_ESKI[o.model]) o.model = MODEL_ESKI[o.model];
    if (!UPS.some(u => u[0] === String(o.hedef))) o.hedef = 'x2';  // eski 2K/4K/8K seçimleri
    const m = MODELS.find(x => x[0] === o.model) || MODELS[0], dur = Q.src ? Q.src.duration : 0, keep = el.scrollTop, img = !!(Q.src && Q.src.image);
    const what = img ? 'Fotoğrafın' : 'Videonun', TG = img ? [['kaynak', 'Aynı'], ['x2', '2 kat'], ['x4', '4 kat'], ['1080', '1080p'], ['2160', '4K'], ['ozel', 'Özel']] : TARGETS;
    const curP = Object.keys(PRESETS).find(k => Object.entries(PRESETS[k][2]).every(([a, b]) => o[a] === b));
    el.innerHTML = `<div class="kq-scroll">
      ${mine().length ? `<div class="kq-presets">${mineHtml()}</div>` : ''}
      ${grp('boyut', 'Büyütme', boyutHtml(o, img))}
      ${grp('ai', 'Yapay zekâ modeli ve biçim', `<div class="kq-h">Yapay zekâ modeli</div>${modelCards(o.model)}
        ${o.model !== 'klasik' ? sl('ai_guc', 'Yapay zekâ gücü (azaltınca daha doğal)', 0, 100, o.ai_guc) : ''}
        <div class="kq-h">Biçim (ekran şekli)</div>${seg('bicim', [['kaynak', what + ' kendisi'], ['9:16k', 'Reels 9:16 (doldur)'], ['9:16b', 'Reels 9:16 (bulanık arka)'], ['4:5k', '4:5 gönderi'], ['1:1k', 'Kare']], o.bicim)}
        <small class="kq-note">${Q.src ? `${img ? 'Fotoğrafın' : 'Videon'} ${Q.src.width}×${Q.src.height} (${Q.ratio()}). ` : ''}Reels/TikTok için 9:16 seç: "doldur" kenarlardan biraz kırpar, "bulanık arka" hiçbir şeyi kesmez.</small>`)}
      ${grp('yuz', 'Yüz netleştirme', `${chk('yuz', 'Yüzleri yapay zekâ ile netleştir')}${o.yuz ? `<div class="kq-h">Yüz modeli</div>${seg('yuz_model', [['codeformer', 'CodeFormer (daha gerçekçi)'], ['gfpgan', 'GFPGAN']], o.yuz_model)}` + sl('yuz_guc', 'Yüz netleştirme gücü', 0, 100, o.yuz_guc) : ''}<small class="kq-note">Bulanık yüzleri (yayıncı, kamera) netleştirir. İlk kullanımda model indirilir (~350 MB).</small>`)}
      ${grp('net', 'Netlik', `${chk('supersample', 'Süper örnekleme: çizgiler pürüzsüz, kırık/basamaklı olmaz (biraz yavaş)')}${sl('keskin', 'Keskinlik / çizgi netliği', 0, 100, o.keskin)}${sl('detay', 'Detay / doku güçlendirme', 0, 100, o.detay)}
        ${sl('gurultu', 'Gürültü / karıncalanma azaltma', 0, 100, o.gurultu)}${sl('yumusat', 'Kenar yumuşatma (tırtıkları azaltır)', 0, 100, o.yumusat)}
        ${img ? '' : sl('titreme', 'Titreme azaltma (kareler arası kıpırtı)', 0, 100, o.titreme)}${chk('blok', 'Pikselleşme ve kare kare bozulmayı gider')}${chk('bant', 'Renk bantlarını gider (gökyüzü, karanlık sahneler)')}`)}
      ${grp('renk', 'Renk ve görüntü', `<div class="kq-h">Hazır renk <span>istersen seç, tekrar basınca kalkar</span></div><div class="kq-rk">${Object.entries(RENK).map(([id, [ad, v]]) => `<button data-rk="${id}" class="${rkOn(v) ? 'on' : ''}"><i style="background:${RENK_RENK[id]}"></i>${ad}</button>`).join('')}</div>${chk('oto_renk', 'Otomatik renk ve ışık düzelt')}
        ${sl('parlak', 'Parlaklık', -50, 50, o.parlak)}${sl('kontrast', 'Kontrast', -50, 50, o.kontrast)}${sl('doygun', 'Renk canlılığı', -100, 100, o.doygun)}
        ${sl('sicaklik', 'Sıcaklık (soğuk ↔ sıcak)', -100, 100, o.sicaklik)}${sl('gamma', 'Gamma (orta tonlar)', -50, 50, o.gamma)}
        ${sl('golge', 'Gölgeler (karanlık alanlar)', -100, 100, o.golge)}${sl('parlak_alan', 'Parlak alanlar', -100, 100, o.parlak_alan)}
        ${sl('vinyet', 'Vinyet (kenar karartma)', 0, 100, o.vinyet)}${sl('gren', 'Film greni', 0, 100, o.gren)}`)}
      ${img ? grp('cikti', 'Kayıt', `<div class="kq-h">Dosya biçimi</div>${seg('foto_bicim', [['png', 'PNG (kayıpsız)'], ['jpg', 'JPG (küçük)'], ['webp', 'WebP']], o.foto_bicim || 'png')}`) : ''}
      ${img ? '' : grp('fps', 'Akıcılık (FPS)', `${seg('fps', FPS, o.fps)}${o.fps === 'ozel' ? `<div class="kq-nums"><label class="kq-num"><span>Kare hızı (FPS)</span><input type="number" class="inp" data-n="ozel_fps" min="1" max="240" placeholder="60" value="${o.ozel_fps || ''}"></label></div>` : ''}${chk('fps_ai', 'Ara kareleri yapay zekâ ile üret (daha doğal)')}`)}
      ${img ? '' : grp('cikti', 'Çıktı ve ses', `<div class="kq-h">Dosya kalitesi</div>${seg('kalite', [['ust', 'Üst düzey'], ['yuksek', 'Yüksek'], ['normal', 'Normal'], ['kucuk', 'Küçük dosya']], o.kalite)}${o.kalite === 'ust' ? '<small class="kq-note">Çok düşük sıkıştırma, özenli kodlama. H.265 seçersen 10-bit kaydeder (renk geçişlerinde bant olmaz).</small>' : ''}
        ${chk('kayipsiz', 'Kayıpsız işle (ara kareler PNG: hiç kalite kaybı olmaz, diskte çok yer ister)')}
        <div class="kq-h">Video formatı</div>${seg('codec', [['h264', 'H.264 (her yerde açılır)'], ['h265', 'H.265 (yarı boyut)']], o.codec)}
        <div class="kq-h">Sadece bir aralığı işle</div>
        <div class="kq-range"><div><span>Başlangıç</span><b>${fmt(o.bas)}</b><button class="btn ghost sm" data-set="bas">Şu anki kare</button></div>
          <div><span>Bitiş</span><b>${o.bit > o.bas ? fmt(o.bit) : 'Sonuna kadar'}</b><button class="btn ghost sm" data-set="bit">Şu anki kare</button></div>
          ${o.bas || o.bit ? '<button class="btn ghost sm" data-set="tum">Tüm videoyu işle</button>' : ''}</div>
        <div class="kq-h">Ses</div>${chk('ses', 'Sesi koru')}${o.ses ? chk('ses_temizle', 'Sesteki uğultu ve cızırtıyı temizle') + chk('ses_dengele', 'Ses seviyesini dengele / yükselt') : ''}`)}
      ${grp('uzman', 'Serbest ayar (uzman)', `<small class="kq-note">İnce ayarlar. Bilmiyorsan dokunma, otomatik zaten iyisini seçer.</small>
        <div class="kq-h">Anime motoru <span>Anime modelinde</span></div>${seg('anime_motor', [['', 'Otomatik'], ['hfa2k', 'HFA2k · çok keskin, çok yavaş']], o.anime_motor || '')}
        <div class="kq-h">Gerçek görüntü motoru <span>Gerçek görüntü modelinde</span></div>${seg('gercek_motor', [['', 'UltraSharp'], ['nomos', 'Nomos8k · en doğal'], ['siax', 'Siax · eski video onarır'], ['lsdir', 'LSDIR+ · temiz']], o.gercek_motor || '')}
        <small class="kq-note">Önizlemede dene, en iyi görüneni seç. Her biri ilk kullanımda bir kere iner (33-67 MB).</small>
        ${img ? '' : chk('crf_ozel', 'Sıkıştırmayı kendim seçeyim (CRF)')}${!img && o.crf_ozel ? sl('crf', 'CRF: düşük = daha kaliteli, büyük dosya (0 = kayıpsız)', 0, 40, o.crf) : ''}
        ${img ? '' : `<div class="kq-h">Kodlama hızı</div>${seg('enc_hiz', [['', 'Otomatik'], ['hizli', 'Hızlı'], ['orta', 'Orta'], ['yavas', 'Yavaş (daha iyi)'], ['cok_yavas', 'Çok yavaş (en iyi)']], o.enc_hiz)}`}
        ${!img && o.codec === 'h265' ? chk('bit10', '10-bit renk (renk geçişleri daha pürüzsüz)') : ''}
        ${img ? '' : `<div class="kq-h">Ses kalitesi</div>${seg('ses_kbps', [['128', '128k'], ['192', '192k'], ['256', '256k'], ['320', '320k (en iyi)']], o.ses_kbps)}`}
        <div class="kq-h">Yapay zekâ parça boyutu</div>${seg('tile', [['0', 'Otomatik'], ['400', 'Büyük'], ['200', 'Orta'], ['100', 'Küçük (az bellek)']], o.tile)}
        <small class="kq-note">Ekran kartı belleği az ise ya da "bellek yetmedi" hatası alırsan küçült. Sonuç aynı, sadece biraz yavaşlar.</small>
        <div class="kq-tools"><button class="btn ghost sm" id="kqSaveMine">⭐ Bu ayarları kaydet</button></div>`)}
      ${grp('koruma', 'Donanım koruması', korumaHtml())}
      </div>
      <div class="kq-foot">${Q.src ? `<div class="kq-est">⏱ ${Q.estimate()}</div>` : ''}<button class="btn primary glow kq-go" id="kqGo">✨ ${img ? 'Fotoğrafı İyileştir' : 'Kaliteyi Artır'}</button><button class="btn ghost sm" id="kqReset">Varsayılana döndür</button></div>`;
    // Kaliteyi Artır düğmesi önizlemenin altında (iş durumu kutusuyla aynı yerde)
    const ft = $('.kq-foot', el), slot = $('#kqFoot'); if (ft && slot) { slot.innerHTML = ''; slot.appendChild(ft); }
    $('.kq-scroll', el).scrollTop = keep;
    $$('.kq-g', el).forEach(d => d.addEventListener('toggle', () => { Q.open[d.dataset.g] = d.open; }));
    $$('[data-rk]', el).forEach(b => b.onclick = () => {
      const v = RENK[b.dataset.rk][1], sc = $('.kq-scroll').scrollTop;
      if (b.classList.contains('on')) { const back = Q.rkBefore || {}; RK_KEYS.forEach(k => { Q.opts[k] = back[k] ?? DEF[k]; }); Q.rkBefore = null; }
      else { if (!Object.values(RENK).some(([, x]) => rkOn(x))) Q.rkBefore = Object.fromEntries(RK_KEYS.map(k => [k, Q.opts[k]])); RK_KEYS.forEach(k => { Q.opts[k] = v[k]; }); }
      Q.renderSide(); $('.kq-scroll').scrollTop = sc; Q.previewSoon && Q.previewSoon();
    });
    $$('[data-pre]', el).forEach(b => b.onclick = () => { if (b.classList.contains('on')) { Object.assign(Q.opts, Q.before || DEF, { hedef: Q.opts.hedef, ozel_w: Q.opts.ozel_w, ozel_h: Q.opts.ozel_h }); Q.before = null; } else { if (!curP) Q.before = { ...Q.opts }; Object.assign(Q.opts, PRESETS[b.dataset.pre][2]); } const sc = $('.kq-scroll').scrollTop; Q.renderSide(); $('.kq-scroll').scrollTop = sc; Q.previewSoon(); });
    $$('.kq-seg', el).forEach(g => $$('button', g).forEach(b => b.onclick = () => { const k = g.dataset.k; Q.opts[k] = b.dataset.v; const sc = $('.kq-scroll').scrollTop; Q.renderSide(); $('.kq-scroll').scrollTop = sc; if (!NOPV.has(k)) Q.previewSoon(); }));
    $$('[data-r]', el).forEach(r => { KS.paintRange(r); r.oninput = () => { Q.opts[r.dataset.r] = +r.value; $('#kqv_' + r.dataset.r).textContent = r.value; KS.paintRange(r); }; r.onchange = () => Q.previewSoon(); });
    $$('[data-c]', el).forEach(c => c.onchange = () => { const k = c.dataset.c; Q.opts[k] = c.checked; const sc = $('.kq-scroll').scrollTop; Q.renderSide(); $('.kq-scroll').scrollTop = sc; if (!NOPV.has(k)) Q.previewSoon(); });
    $$('[data-set]', el).forEach(b => b.onclick = () => { const k = b.dataset.set, t = +$('#kqT').value; if (k === 'tum') { Q.opts.bas = 0; Q.opts.bit = 0; } else Q.opts[k] = +t.toFixed(2); if (Q.opts.bit && Q.opts.bit <= Q.opts.bas) Q.opts.bit = 0; const sc = $('.kq-scroll').scrollTop; Q.renderSide(); $('.kq-scroll').scrollTop = sc; });
    $$('[data-n]', el).forEach(i => { i.addEventListener('keydown', e => e.stopPropagation()); i.onchange = () => { const v = parseInt(i.value); Q.opts[i.dataset.n] = isNaN(v) ? 0 : Math.max(+i.min, Math.min(+i.max, v)); if (!NOPV.has(i.dataset.n)) Q.previewSoon(); Q.renderSide(); }; });
    $$('[data-kor]', el).forEach(b => b.onclick = async () => { const m = b.dataset.kor; await korSave({ mod: m, gpu_limit: { sessiz: 72, dengeli: 80, tam: 86 }[m] }); Q.renderSide(); });
    const kl = $('#kqKorLim', el); if (kl) { KS.paintRange(kl); kl.oninput = () => { $('#kqKorV').textContent = kl.value + '°C'; KS.paintRange(kl); }; kl.onchange = () => korSave({ gpu_limit: +kl.value }); }
    const ku = $('#kqUse', el); if (ku) { KS.paintRange(ku); ku.oninput = () => { $('#kqUseV').textContent = '%' + ku.value; KS.paintRange(ku); }; ku.onchange = () => korSave({ gpu_kullanim: +ku.value }); }
    $$('[data-mine]', el).forEach(b => b.onclick = async e => {
      const i = +b.dataset.mine;
      if (e.target.dataset.mdel != null) { if (!confirm('"' + mine()[i].ad + '" silinsin mi?')) return; const l = mine().slice(); l.splice(i, 1); await saveMine(l); return Q.renderSide(); }
      Object.assign(Q.opts, mine()[i].o); Q.renderSide(); Q.previewSoon(); KS.toast('⭐ ' + KS.esc(mine()[i].ad) + ' uygulandı', 'ok');
    });
    const sm = $('#kqSaveMine', el); if (sm) sm.onclick = async () => {
      const ad = (prompt('Bu ayara bir isim ver:', 'Benim ayarım ' + (mine().length + 1)) || '').trim().slice(0, 30); if (!ad) return;
      const o = { ...Q.opts }; delete o.bas; delete o.bit;
      const l = mine().filter(m => m.ad !== ad); l.push({ ad, o }); await saveMine(l.slice(-12)); Q.renderSide(); KS.toast('⭐ Kaydedildi: ' + KS.esc(ad), 'ok');
    };
    $$('[data-reset]', el).forEach(b => b.onclick = async e => {
      e.preventDefault(); e.stopPropagation();
      const id = b.dataset.reset;
      if (id === 'koruma') { await korSave({ mod: 'dengeli', gpu_limit: 80 }); }
      else (GKEYS[id] || []).forEach(k => { if (DEF[k] !== undefined) Q.opts[k] = DEF[k]; });
      const sc = $('.kq-scroll').scrollTop; Q.renderSide(); $('.kq-scroll').scrollTop = sc; if (id !== 'koruma' && id !== 'uzman') Q.previewSoon();
    });
    $('#kqGo').onclick = Q.start; Q.status();
    $('#kqReset').onclick = () => { Q.opts = Object.assign({}, DEF); Q.renderSide(); Q.previewSoon(); };
  };
  Q.ratio = () => { const w = Q.src.width, h = Q.src.height, r = w / h; const known = [[9 / 16, '9:16 dikey'], [3 / 4, '3:4'], [4 / 5, '4:5'], [1, '1:1 kare'], [16 / 9, '16:9 yatay'], [4 / 3, '4:3']]; const k = known.reduce((b, x) => Math.abs(x[0] - r) < Math.abs(b[0] - r) ? x : b); return Math.abs(k[0] - r) < .03 ? k[1] : r.toFixed(2); };
  Q.estimate = () => {
    if (Q.src.image) { const o = Q.opts; return o.model === 'klasik' && !o.yuz ? 'Birkaç saniyede biter.' : 'Ekran kartına göre birkaç saniye ile 1 dakika arası sürer.'; }
    const s = Q.src, o = Q.opts, d = (o.bit > o.bas ? o.bit : s.duration) - (o.bas || 0), fr = d * s.fps;
    if (o.model === 'klasik' && !o.yuz && (o.fps === 'kaynak' || !o.fps_ai)) return `İşlenecek: ${fmt(d)} · Tahmini süre: ${Math.max(1, Math.round(d / 40))} dk civarı.`;
    // süre: yapay zekânın ürettiği piksel (model kendi ölçeğinde üretir: 4x modeller 2x istense de 4 kat yapar) + çıkış karelerinin
    // filtre/ara kare/kodlama yükü. Katsayılar gerçek ölçümden (1080p→4K 60 FPS: Otomatik ~28 dk, HFA2k ~3.5 sa)
    const dm = outDims(o) || [s.width, s.height], smp = s.width * s.height / 1e6, omp = dm[0] * dm[1] / 1e6;
    const k = Math.max(dm[0] / s.width, dm[1] / s.height), tf = o.fps === 'kaynak' ? s.fps : o.fps === 'ozel' ? (+o.ozel_fps || s.fps) : (+o.fps || s.fps);
    const mult = Math.max(1, tf / s.fps), ofr = fr * mult;
    const esr = ['ultra', 'gercek', 'anime', 'dogal', 'hifi'].includes(o.model) || (o.model === 'anime_pro' && o.anime_motor === 'hfa2k');
    const [sc, c] = o.model === 'klasik' ? [0, 0] : esr ? [4, .19] : o.model === 'anime_pro' ? [k <= 2.05 ? 2 : 3, .08] : [k <= 2.05 ? 2 : k <= 3.05 ? 3 : 4, .02];
    const aiFr = (o.fps_ai && mult > 1.01 && dm[0] * dm[1] > 3840 * 2160) ? ofr : fr;  // 4K üstünde ara kareler de yapay zekâdan geçer
    const sec = aiFr * smp * sc * sc * c + ofr * omp * .012 * (mult > 1.01 && !o.fps_ai ? 3 : 1) + fr * (o.yuz ? (o.yuz_model === 'codeformer' ? .12 : .08) : 0);
    const min = Math.max(1, Math.round(sec * (o.kayipsiz ? 1.3 : 1) * (o.kalite === 'ust' ? 1.1 : 1) / 60));
    return `İşlenecek: ${fmt(d)} · Tahmini süre: ~${min < 120 ? min + ' dk' : (min / 60).toFixed(1).replace('.', ',') + ' saat'} (ekran kartına göre değişir). Uzun videolarda önce kısa bir aralık dene.`;
  };

  /* --- önizleme --- */
  let pvT = null, pvN = 0;
  Q.previewSoon = () => { clearTimeout(pvT); pvT = setTimeout(Q.preview, 450); Q.remember(); };
  Q.preview = async () => {
    if (!Q.src) return;
    Q.stopPlay(); if (Q.klip) klipCancel();
    const n = ++pvN, t = Q.src.image ? 0 : +$('#kqT').value;
    $('#kqLoad').hidden = false; $('#kqLoadT').textContent = Q.src.ai_tools || Q.opts.model === 'klasik' ? 'Önizleme hazırlanıyor...' : 'İlk seferde yapay zekâ aracı indiriliyor (~50 MB)...';
    try {
      const r = await KS.api('/api/kalite/preview', { path: Q.src.path, t, opts: Q.opts });
      if (n !== pvN) return;
      Q.src.ai_tools = true;
      const v = Date.now();
      await Promise.all([[aImg, 'sonra'], [bImg, 'once']].map(([img, nm]) => new Promise(res => { img.onload = img.onerror = res; img.src = `/media/kalite/${r.key}/${nm}.jpg?v=${v}`; })));
      Q.w = r.w; Q.h = r.h;
      stage.hidden = false; handle.hidden = false; $('#kqTagL').hidden = false; $('#kqTagR').hidden = false;
      $('#kqTagR').textContent = r.ai ? 'SONRA (yapay zekâ)' : (Q.opts.model === 'klasik' ? 'SONRA (klasik)' : 'SONRA (klasik — ekran kartında yapay zekâ çalışmadı)');
      Q.layout();
    } catch (e) { if (n === pvN) KS.toast(KS.esc(e.message), 'err'); }
    finally { if (n === pvN) $('#kqLoad').hidden = true; }
  };
  const tIn = $('#kqT');
  tIn.oninput = () => {
    $('#kqTime').textContent = fmt(+tIn.value); KS.paintRange(tIn);
    if (!Q.playing) return;
    const lt = +tIn.value - Q.playing.off;
    if (Q.playing.klip && (lt < 0 || lt > (vid.duration || 5))) { Q.stopPlay(); return; }  // klibin dışı: önizlemeye dön
    vid.currentTime = Math.max(0, lt);
  };
  tIn.onchange = () => { if (!Q.playing) Q.preview(); };
  KS.kalite_klipCancel = klipCancel;
  // önizleme süresi hatırlanır
  { const ks = $('#kqKlipS'); try { const v = localStorage.getItem('bek_klip_sure'); if (v) ks.value = v; } catch (e) { } ks.onchange = () => { try { localStorage.setItem('bek_klip_sure', ks.value); } catch (e) { } }; ks.addEventListener('keydown', e => e.stopPropagation()); }

  /* --- karşılaştırma görünümü: kaydırma çizgisi, yakınlaştırma, sürükleme --- */
  Q.layout = () => {
    if (!Q.w) return;
    const vw = view.clientWidth, vh = view.clientHeight, fit = Math.min(vw / Q.w, vh / Q.h), s = fit * Q.zoom;
    const w = Q.w * s, h = Q.h * s;
    const maxX = Math.max(0, (w - vw) / 2), maxY = Math.max(0, (h - vh) / 2);
    Q.pan.x = KS.clamp(Q.pan.x, -maxX, maxX); Q.pan.y = KS.clamp(Q.pan.y, -maxY, maxY);
    const left = (vw - w) / 2 + Q.pan.x, top = (vh - h) / 2 + Q.pan.y;
    Object.assign(stage.style, { width: w + 'px', height: h + 'px', left: left + 'px', top: top + 'px' });
    [aImg, bImg].forEach(i => { i.style.width = w + 'px'; i.style.height = h + 'px'; });
    // çizgi ekranda sabit; "önce" tarafı çizginin solu
    const lx = vw * Q.split;
    bWrap.style.width = Math.max(0, lx - left) + 'px';
    handle.style.left = lx + 'px';
    if (Q.playing && Q.playing.cmp) {
      const box = { left: left + 'px', top: top + 'px', width: w + 'px', height: h + 'px' };
      Object.assign(vid.style, box); Object.assign($('#kqCnv').style, box);
    }
    aImg.style.imageRendering = bImg.style.imageRendering = Q.pix && Q.zoom > 1 ? 'pixelated' : 'auto';
  };
  new ResizeObserver(() => Q.layout()).observe(view);
  const pxb = $('#kqPix'); if (pxb) pxb.onclick = () => { Q.pix = !Q.pix; pxb.classList.toggle('on', Q.pix); Q.layout(); };
  $$('#kqZoom button').forEach(b => b.onclick = () => { Q.zoom = +b.dataset.z; Q.pan = { x: 0, y: 0 }; $$('#kqZoom button').forEach(x => x.classList.toggle('on', x === b)); Q.layout(); });
  view.addEventListener('wheel', e => {
    if (!Q.w) return; e.preventDefault();
    const r = view.getBoundingClientRect(), cx = e.clientX - r.left - r.width / 2, cy = e.clientY - r.top - r.height / 2, old = Q.zoom;
    Q.zoom = KS.clamp(Q.zoom * (e.deltaY < 0 ? 1.25 : .8), 1, 8);
    Q.pan.x = cx - (cx - Q.pan.x) * Q.zoom / old; Q.pan.y = cy - (cy - Q.pan.y) * Q.zoom / old;
    $$('#kqZoom button').forEach(x => x.classList.toggle('on', +x.dataset.z === Q.zoom)); Q.layout();
  }, { passive: false });
  view.addEventListener('mousedown', e => {
    if (!Q.w) return; e.preventDefault();
    const r = view.getBoundingClientRect(), onHandle = Math.abs(e.clientX - r.left - r.width * Q.split) < 14 || e.target.closest('#kqHandle');
    const sx = e.clientX, sy = e.clientY, p0 = { ...Q.pan };
    const mv = ev => {
      if (onHandle || Q.zoom === 1 || e.button === 0 && !e.shiftKey && Q.zoom === 1) { Q.split = KS.clamp((ev.clientX - r.left) / r.width, 0, 1); }
      else { Q.pan.x = p0.x + ev.clientX - sx; Q.pan.y = p0.y + ev.clientY - sy; }
      Q.layout();
    };
    const up = () => { removeEventListener('mousemove', mv); removeEventListener('mouseup', up); };
    addEventListener('mousemove', mv); addEventListener('mouseup', up);
    if (onHandle || Q.zoom === 1) mv(e);
  });

  /* --- tüm videoyu işle --- */
  Q.start = async () => {
    if (!Q.src) return KS.toast('Önce bir video ya da fotoğraf seç', 'err');
    if (Q.job()) return;
    try {
      const r = await KS.api('/api/kalite/start', { path: Q.src.path, opts: Q.opts });
      KS.trackJob(r.job); Q.status();
    } catch (e) { KS.toast(KS.esc(e.message), 'err'); }
  };

  /* --- çalışan iş kartı: yüzde, kalan süre, bitiş saati, duraklat / iptal --- */
  const dur = s => {
    s = Math.max(0, Math.round(s || 0));
    if (s < 60) return `${s} sn`;
    const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), sec = s % 60;
    return h ? `${h} sa ${m} dk` : `${m} dk ${String(sec).padStart(2, '0')} sn`;
  };
  const clock = s => { const d = new Date(Date.now() + s * 1000); return d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' }); };
  Q.job = () => (KS.state.jobs || []).find(x => x.kind === 'kalite' && (x.status === 'calisiyor' || x.status === 'bekliyor'));
  Q.yarim = [];
  Q.loadYarim = async () => { try { Q.yarim = await KS.api('/api/kalite/yarim'); } catch (e) { Q.yarim = []; } Q.status(); };
  Q.status = () => {
    const box = $('#kqJob'); if (!box) return;
    const j = Q.job(), go = $('#kqGo');
    if (go) go.hidden = !!j;
    const slot = $('#kqFoot'); if (slot) slot.hidden = !!j || (!j && !!Q.done);
    if (!j && Q.done) {
      box.hidden = false;
      if (box.dataset.mode !== 'done') {
        const res = Q.done; box.dataset.mode = 'done'; box.dataset.html = ''; box.classList.remove('paused');
        box.innerHTML = `<div class="kq-y kq-done"><div class="kq-y-t"><b>✓ Bitti</b><span>${KS.esc(res.name)}</span></div><div class="kq-pbar"><i style="width:100%;background:#3fb56b"></i></div>
          <div class="kq-run-btns"><button class="btn primary" id="kqDAdd">▶ Oynat</button><button class="btn ghost" id="kqDShow">Klasörde göster</button></div>
          <button class="btn ghost sm" id="kqDOk">Tamam</button></div>`;
        $('#kqDShow', box).onclick = () => KS.api('/api/reveal', { path: res.path });
        $('#kqDAdd', box).onclick = () => { Q.stopPlay(); Q.togglePlay(); };
        $('#kqDOk', box).onclick = () => { Q.done = null; Q.status(); Q.playBtn(); };
      }
      return;
    }
    if (!j) {
      box.classList.remove('paused');
      if (!Q.yarim.length) { box.hidden = true; box.innerHTML = ''; box.dataset.mode = ''; return; }
      box.hidden = false;
      const html = Q.yarim.map(u => `<div class="kq-y"><div class="kq-y-t"><b>⏸ Yarım kaldı</b><span>${KS.esc(u.name)}</span></div>
        <div class="kq-pbar"><i style="width:${Math.round(u.progress * 100)}%"></i></div>
        <div class="kq-y-i">%${Math.round(u.progress * 100)} bitti${u.total > 1 ? ` · ${u.done}/${u.total} parça hazır` : ''} · kaldığı yerden devam eder</div>
        <div class="kq-run-btns"><button class="btn primary" data-devam="${u.id}">▶ Devam et</button><button class="btn ghost" data-sil="${u.id}">Sil</button></div></div>`).join('');
      if (box.dataset.html !== html) {
        box.innerHTML = html; box.dataset.html = html; box.dataset.mode = 'y';
        $$('[data-devam]', box).forEach(b => b.onclick = async () => { try { const u = Q.yarim.find(x => x.id === b.dataset.devam); const r = await KS.api('/api/kalite/devam', { id: b.dataset.devam }); if (u) { Q._auto = u.path; Q.load(u.path, u.opts); } Q.yarim = Q.yarim.filter(x => x.id !== b.dataset.devam); KS.trackJob(r.job); box.dataset.html = ''; Q.status(); } catch (e) { KS.toast(KS.esc(e.message), 'err'); } });
        $$('[data-sil]', box).forEach(b => b.onclick = async () => { if (!await KS.confirm('Yarım kalan işi sil?', 'Şimdiye kadar işlenen kısım silinir, baştan başlaman gerekir.', 'Sil', true)) return; await KS.api('/api/kalite/sil', { id: b.dataset.sil }); Q.yarim = Q.yarim.filter(x => x.id !== b.dataset.sil); box.dataset.html = ''; Q.status(); });
      }
      return;
    }
    box.hidden = false;
    // süren iş varken video açık değilse (ör. devam edince) o videoyu göster
    const jp = (j.extra || {}).path;
    if (jp && Q._auto !== jp && (!Q.src || !Q.src.path)) { Q._auto = jp; Q.load(jp); }
    if (box.dataset.mode !== 'run' || box.dataset.jid !== j.id) {
      box.dataset.mode = 'run'; box.dataset.jid = j.id; box.dataset.html = '';
      box.innerHTML = `<div class="kq-run">
        <div class="kq-run-top"><div><span class="kq-run-t" id="kqRunT"></span><small id="kqRunN"></small></div><b class="kq-run-p" id="kqRunP">%0</b></div>
        <div class="kq-pbar big"><i id="kqProg"></i></div>
        <div class="kq-run-grid"><div><small>Kalan süre</small><b id="kqEta">hesaplanıyor…</b></div><div><small>Bitiş saati</small><b id="kqEnd">—</b></div>
          <div><small>Geçen süre</small><b id="kqEl">0 sn</b></div><div><small>Parça</small><b id="kqPart">—</b></div></div>
        <div class="kq-run-msg" id="kqMsg"></div>
        <div class="kq-run-btns"><button class="btn ghost" id="kqPause"></button><button class="btn ghost kq-x" id="kqCancel">✕ İptal</button></div>
        <small class="kq-run-note">Uygulamayı kapatırsan iş duraklar; tekrar açınca kaldığı yerden devam edebilirsin.</small></div>`;
      $('#kqPause', box).onclick = async () => { const jj = Q.job(); if (!jj) return; jj.paused = !jj.paused; Q.status(); await KS.api(`/api/jobs/${jj.id}/pause`, { pause: jj.paused }); };
      $('#kqCancel', box).onclick = async () => { const jj = Q.job(); if (!jj) return; if (!await KS.confirm('Kalite artırma iptal edilsin mi?', 'Şimdiye kadar işlenen kısım silinir.', 'İptal et', true)) return; await KS.api(`/api/jobs/${jj.id}/cancel`, {}); };
    }
    const ex = j.extra || {}, p = Math.round((j.progress || 0) * 1000) / 10, wait = j.status === 'bekliyor';
    box.classList.toggle('paused', !!j.paused);
    $('#kqRunT').textContent = j.guard ? '🛡️ Donanım koruması' : j.paused ? '⏸ Duraklatıldı' : wait ? 'Sırada bekliyor' : /^Fotoğraf: /.test(j.title) ? 'Fotoğraf iyileştiriliyor' : 'Kalite artırılıyor';
    $('#kqRunN').textContent = j.title.replace(/^[^:]+: /, '');
    $('#kqRunP').textContent = `%${p.toFixed(p < 10 ? 1 : 0)}`;
    $('#kqProg').style.width = p + '%';
    const eta = ex.eta;
    $('#kqEta').textContent = j.guard ? 'soğuyor' : j.paused ? 'duraklatıldı' : eta != null ? '~' + dur(eta) : 'hesaplanıyor…';
    $('#kqEnd').textContent = !j.paused && eta != null ? clock(eta) : '—';
    $('#kqEl').textContent = dur(ex.elapsed);
    $('#kqPart').textContent = ex.parca || '—';
    $('#kqMsg').textContent = j.guard ? j.message : j.paused ? 'Ekran kartı serbest. Devam ettiğinde kaldığı yerden sürer.' : (ex.asama || j.message || '');
    $('#kqPause').textContent = j.paused ? '▶ Devam et' : '⏸ Duraklat';
    $('#kqPause').classList.toggle('primary', !!j.paused); $('#kqPause').classList.toggle('ghost', !j.paused);
  };
  KS.hooks.jobTick.push(() => Q.status());
  KS.hooks.jobDone.push(j => {
    if (j.kind !== 'kalite' || j.status !== 'bitti' || !j.result) return;
    const res = j.result;
    Q.done = res; Q.status(); Q.playBtn();
    if (KS.page === 'kalite') return;
    KS.toast(`Kalite artırıldı: <b>${KS.esc(res.name)}</b>`, 'ok', [
      { label: 'Klasörde göster', fn: () => KS.api('/api/reveal', { path: res.path }) },
      { label: '▶ Oynat', primary: true, fn: () => KS.player(res.path, res.src) },
    ], 0);
  });
  KS.hooks.state.push(() => { if (!Q.opts && KS.state.settings) Q.opts = Object.assign({}, DEF, KS.state.settings.kalite_ayar || {}); });
  KS.hooks.jobDone.push(j => { if (j.kind === 'kalite') Q.loadYarim(); });
  Q.loadYarim();
})();
