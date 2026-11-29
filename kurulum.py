"""B.E.K kurulum yardımcısı: FFmpeg."""
import io
import warnings

warnings.filterwarnings("ignore")
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BIN = ROOT / "bin"
FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"


def step(t):
    print("\n" + "=" * 60 + f"\n  {t}\n" + "=" * 60, flush=True)


def ffmpeg():
    step("1/1  FFmpeg (video motoru)")
    BIN.mkdir(exist_ok=True)
    if (BIN / "ffmpeg.exe").exists() and (BIN / "ffprobe.exe").exists():
        print("  Zaten kurulu.")
        return True
    try:
        print("  Indiriliyor (~200 MB)...")
        with urllib.request.urlopen(FFMPEG_URL, timeout=60) as r:
            total = int(r.headers.get("Content-Length") or 0)
            buf = io.BytesIO()
            done = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                buf.write(chunk)
                done += len(chunk)
                if total:
                    print(f"\r  %{done * 100 // total}  ({done >> 20} / {total >> 20} MB)", end="", flush=True)
        print()
        with zipfile.ZipFile(buf) as z:
            for n in z.namelist():
                name = n.rsplit("/", 1)[-1]
                if name in ("ffmpeg.exe", "ffprobe.exe"):
                    (BIN / name).write_bytes(z.read(n))
        print("  FFmpeg hazir.")
        return True
    except Exception as e:
        print("  HATA: FFmpeg indirilemedi:", e)
        print("  Internet baglantini kontrol edip KUR.bat'i tekrar calistir.")
        return False


if __name__ == "__main__":
    ok = ffmpeg()
    print("\n" + ("KURULUM TAMAM!" if ok else "Kurulum eksik kaldi, yukaridaki hatalara bak."))
