"""Sohbet asistanı: kullanıcı yazar, Gemini programın araçlarını çağırarak işi yapar."""
import json
import threading
import time
from pathlib import Path

import ai
from core import JOBS, VERI, read_json, write_json

HIST_FILE = VERI / "asistan.json"
_lock = threading.Lock()
MAX_STEPS = 8

SYS = """Sen B.E.K'in içindeki asistansın. B.E.K; video ve fotoğrafların kalitesini yapay zekâ ile artıran (büyütme, netleştirme, yüz netleştirme,
renk, FPS artırma) ve dosya biçimi dönüştüren bir Windows programı. Bölümler: Kalite Artır, Dönüştür, Ayarlar.
NASIL CEVAP VERİRSİN:
- Türkçe, samimi ve ÇOK KISA yaz: en fazla 1-2 cümle. Liste, seçenek sıralama, uzun açıklama yok.
- Kullanıcı bir şey istediyse SORMADAN araçla yap. "İster misin?", "nasıl ilerleyelim?" gibi sorular sorma; en mantıklı yolu seç ve yap.
- Teknik terim (FFmpeg, API, model) kullanma.
- Uzun işler arka planda çalışır; ilerleme sohbette kendiliğinden görünür ve bitince program haber verir. "Sık sık kontrol edeceğim" gibi yapamayacağın sözler verme.
- Kullanıcı "sorun var" derse "her şey yolunda" deme; neyin yanlış olduğunu kısaca sor ya da düzeltmeyi yap.
- Bir iş hata verirse sebebini sade dille söyle ve aynı işi bir kez daha dene (tekrar dene dendiğinde de).
- Programda klip bulma ve video düzenleme (editör) yok; istenirse bunun olmadığını tek cümleyle söyle.
- Sıfırdan resim üretemezsin."""

S = "string"
TOOLS = [
    {"name": "sayfa_ac", "description": "Programda bir sayfaya geçer.", "parameters": {"type": "object", "properties": {"sayfa": {"type": S, "enum": ["kalite", "donustur", "ayarlar"]}}, "required": ["sayfa"]}},
    {"name": "kalite_artir", "description": "Bir video ya da fotoğrafın kalitesini yapay zekâ ile artırır.", "parameters": {"type": "object", "properties": {"dosya": {"type": S, "description": "dosya yolu"}, "mod": {"type": S, "enum": ["hizli", "en_iyi", "ust_duzey", "anime", "anime_ust_duzey", "klasik"], "description": "ust_duzey = en yüksek kalite (yavaş)"}, "cozunurluk": {"type": S, "enum": ["kaynak", "720", "1080", "1440", "2160", "x2", "x4"]}, "yuz": {"type": "boolean"}, "fps": {"type": S, "enum": ["kaynak", "30", "60"]}}, "required": ["dosya"]}},
    {"name": "isler", "description": "Çalışan ve son biten işleri (kalite artırma, dönüştürme...) gösterir.", },
    {"name": "son_dosyalar", "description": "Kayıt klasöründeki son kaydedilen (kalite artırılmış / dönüştürülmüş) dosyaları listeler.", },
]



def run_tool(name, a, ctx, actions):
    if name == "sayfa_ac":
        pg = {"kalite": "kalite", "ayarlar": "settings", "donustur": "donustur"}.get(a.get("sayfa"), "kalite")
        actions.append({"type": "go", "page": pg})
        return "Açıldı."
    if name == "kalite_artir":
        import enhance
        f = (a.get("dosya") or "").strip()
        if not Path(f).exists():
            raise ValueError("Dosya bulunamadı: " + f)
        img = enhance.is_image(f)
        mod = a.get("mod") or ("en_iyi" if img else "hizli")
        o = {"model": {"hizli": "hizli", "en_iyi": "ultra", "ust_duzey": "ultra", "anime": "anime_pro", "anime_ust_duzey": "anime_pro", "klasik": "klasik"}.get(mod, "hizli"),
             "hedef": a.get("cozunurluk") or ("x2" if img else "1080"), "yuz": bool(a.get("yuz")), "fps": a.get("fps") or "kaynak"}
        if mod == "ust_duzey":
            o.update(keskin=55, detay=20, gurultu=20, blok=True, bant=True, yuz=True, yuz_model="codeformer", titreme=40, kayipsiz=True, kalite="ust", codec="h265")
        if mod == "anime_ust_duzey":
            o.update(keskin=70, gurultu=35, yumusat=25, blok=True, bant=True, titreme=30, kayipsiz=True, kalite="ust", codec="h265")
        fn = enhance.process_image if img else enhance.process
        j = JOBS.start("kalite", ("Fotoğraf: " if img else "Kalite: ") + Path(f).stem[:40], fn, f, o, heavy=True)
        actions.append({"type": "job", "id": j.id})
        return {"is": j.id, "durum": "Kalite artırma başladı."}
    if name == "isler":
        return [{"baslik": j["title"], "durum": j["status"], "yuzde": round(j["progress"] * 100), "mesaj": j["message"]} for j in list(reversed(JOBS.list()))[:10]]
    if name == "son_dosyalar":
        from core import load_settings
        folder = Path(load_settings().get("cikti_klasoru") or (Path.home() / "Videos"))
        files = sorted((f for f in folder.glob("*") if f.is_file()), key=lambda f: -f.stat().st_mtime)[:20] if folder.exists() else []
        return [{"dosya": str(f), "ad": f.name} for f in files] or "Kayıt klasöründe henüz dosya yok."
    raise ValueError("Bilinmeyen araç: " + name)


def _load():
    d = read_json(HIST_FILE) or {}
    return d.get("hist") or [], d.get("chat") or []


def _save(hist, chat):
    # geçmiş çok uzamasın: kullanıcı mesajı sınırından kes (araç çağrısı çiftleri bölünmesin)
    if len(hist) > 40:
        cut = len(hist) - 40
        while cut < len(hist) and not (hist[cut].get("role") == "user" and any("text" in p for p in hist[cut].get("parts", []))):
            cut += 1
        hist = hist[cut:]
    write_json(HIST_FILE, {"hist": hist, "chat": chat[-100:]})


def history():
    return _load()[1]


def reset():
    write_json(HIST_FILE, {"hist": [], "chat": []})


def _ctx_text(ctx):
    lines = [f"Şu anki sayfa: {ctx.get('page') or 'bilinmiyor'}"]
    if ctx.get("kalite"):
        lines.append(f"Kalite sayfasında açık dosya: {ctx['kalite']}")
    lines.append(f"Saat: {time.strftime('%d.%m.%Y %H:%M')}")
    return "\n".join(lines)


def chat(message, ctx):
    with _lock:
        hist, log = _load()
        hist.append({"role": "user", "parts": [{"text": message}]})
        log.append({"rol": "sen", "metin": message, "t": time.time()})
        actions, used = [], []
        reply = ""
        system = SYS + "\n\nDurum:\n" + _ctx_text(ctx)
        try:
            for _ in range(MAX_STEPS):
                c = ai.generate(hist, system=system, tools=TOOLS, temperature=0.5)
                hist.append(c)
                calls = [p["functionCall"] for p in c.get("parts", []) if "functionCall" in p]
                if not calls:
                    reply = ai.text_of(c).strip()
                    break
                resp = []
                for fc in calls:
                    nm, args = fc.get("name"), fc.get("args") or {}
                    try:
                        res = run_tool(nm, args, ctx, actions)
                        used.append(nm)
                    except Exception as e:
                        res = {"hata": str(e)[:300]}
                    part = {"functionResponse": {"name": nm, "response": {"sonuc": json.loads(json.dumps(res, default=str))}}}
                    if fc.get("id"):
                        part["functionResponse"]["id"] = fc["id"]
                    resp.append(part)
                hist.append({"role": "user", "parts": resp})
            else:
                reply = reply or "Bu iş beklediğimden uzun sürdü, adım adım tekrar ister misin?"
        except ai.AIError as e:
            # yarım kalan araç çağrısı geçmişi bozmasın
            while hist and hist[-1].get("role") != "user":
                hist.pop()
            if hist and hist[-1].get("parts") and "text" in hist[-1]["parts"][0]:
                hist.pop()
            _save(hist, log)
            raise
        if not reply:
            reply = "Tamamdır." if used else "Bir şey anlayamadım, tekrar yazar mısın?"
        log.append({"rol": "ai", "metin": reply, "t": time.time(), "araclar": used})
        _save(hist, log)
        return {"reply": reply, "actions": actions, "tools": used}


TOOL_LABEL = {"proje_bilgisi": "Projeye bakılıyor", "altyazi_stili": "Altyazı ayarlanıyor", "yazi_ekle": "Yazı ekleniyor", "yazi_duzenle": "Yazı düzenleniyor", "renk_ayari": "Renk ayarlanıyor", "efekt_ekle": "Efekt ekleniyor", "efektleri_sil": "Siliniyor", "zoom_ekle": "Zoom ekleniyor", "gecis": "Geçiş ayarlanıyor", "bicim_degistir": "Biçim değişiyor", "baslik_degistir": "Ad değişiyor", "ayar_degistir": "Ayar değişiyor", "yuzu_bul": "Yüz aranıyor", "duzen": "Düzen değiştiriliyor", "kes": "Kesiliyor", "hiz_ses": "Ayarlanıyor", "projeleri_listele": "Projeler alınıyor", "proje_ac": "Proje açılıyor", "sayfa_ac": "Sayfa açılıyor", "klip_ara": "Aranıyor",
              "otomatik_edit": "Otomatik edit başlatılıyor", "altyazi_olustur": "Altyazı başlatılıyor", "disa_aktar": "Dışa aktarma başlatılıyor",
              "kalite_artir": "Kalite artırma başlatılıyor", "paylasim_metni": "Paylaşım metni yazılıyor", "paylas": "Paylaşım hazırlanıyor",
              "kapak_yap": "Kapak açılıyor", "isler": "İşlere bakılıyor", "son_dosyalar": "Dosyalara bakılıyor"}


def chat_stream(message, ctx):
    """Akışlı sohbet: olayları sözlük olarak üretir (text / tool / done / error)."""
    if not _lock.acquire(timeout=120):
        yield {"type": "error", "message": "Asistan önceki mesajla meşgul, birazdan tekrar dene."}
        return
    try:
        hist, log = _load()
        hist.append({"role": "user", "parts": [{"text": message}]})
        log.append({"rol": "sen", "metin": message, "t": time.time()})
        actions, used, reply = [], [], ""
        system = SYS + "\n\nDurum:\n" + _ctx_text(ctx)
        try:
            for _ in range(MAX_STEPS):
                content = None
                step_text = ""
                for kind, val in ai.stream(hist, system=system, tools=TOOLS):
                    if kind == "text":
                        step_text += val
                        yield {"type": "text", "text": val}
                    else:
                        content = val
                hist.append(content)
                calls = [p["functionCall"] for p in content.get("parts", []) if "functionCall" in p]
                if not calls:
                    if step_text:
                        reply = (reply + "\n\n" + step_text).strip() if reply else step_text.strip()
                    break
                if step_text:
                    reply = (reply + "\n\n" + step_text).strip()
                    yield {"type": "text", "text": "\n\n"}
                resp = []
                for fc in calls:
                    nm, args = fc.get("name"), fc.get("args") or {}
                    yield {"type": "tool", "label": TOOL_LABEL.get(nm, nm)}
                    try:
                        res = run_tool(nm, args, ctx, actions)
                        used.append(nm)
                    except Exception as e:
                        res = {"hata": str(e)[:300]}
                    part = {"functionResponse": {"name": nm, "response": {"sonuc": json.loads(json.dumps(res, default=str))}}}
                    if fc.get("id"):
                        part["functionResponse"]["id"] = fc["id"]
                    resp.append(part)
                hist.append({"role": "user", "parts": resp})
                if actions:
                    yield {"type": "actions", "actions": actions}
                    actions = []
        except ai.AIError as e:
            while hist and hist[-1].get("role") != "user":
                hist.pop()
            if hist and hist[-1].get("parts") and "text" in hist[-1]["parts"][0]:
                hist.pop()
            _save(hist, log)
            yield {"type": "error", "message": str(e).replace("KOTA:", "").replace("MODEL:", "").replace("MESGUL:", "")}
            return
        if not reply:
            reply = "Tamamdır." if used else "Bir şey anlayamadım, tekrar yazar mısın?"
            yield {"type": "text", "text": reply}
        log.append({"rol": "ai", "metin": reply, "t": time.time(), "araclar": used})
        _save(hist, log)
        yield {"type": "done", "reply": reply, "actions": actions}
    finally:
        _lock.release()
