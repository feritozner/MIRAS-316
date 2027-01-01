"""
predict_ensemble.py  -  RF + ExtraTrees + GradBoost topluluğu (fonksiyon olarak kullanılır, ekrana yazmaz, DEĞER DÖNDÜRÜR)

Kullanım (başka bir dosyadan):
    from predict_ensemble import tahmin
    tur, guven = tahmin("' or 1=1--")           # -> ("sqli", 0.9741)
    tahmin("hello world")                       # -> ("norm", 0.9883)

Komut satırından:
    python predict_ensemble.py "payload"                 # (tür, güven) yazdırır
    python predict_ensemble.py -v "payload"              # üç modelin tek tek ne dediğini de gösterir
    python predict_ensemble.py --file payloadlar.txt     # her satır bir payload
    python predict_ensemble.py                           # etkileşimli döngü

GÜVEN (0-1 arası) NASIL HESAPLANIR?  -> çoğunluk oyu (ayrıntı: model.py başındaki açıklama)
  1) Üç model (RF, ET, GB) her biri bir sınıfa OY verir. En çok oy alan sınıf kazanır (eşitlikte olasılık toplamı yüksek olan).
  2) güven = (kazanana oy veren sayısı / 3) x (kazanana oy verenlerin o sınıfa verdiği olasılıkların ortalaması)
        3/3 oy, ortalama 0.98 -> 0.98   |   2/3 oy, ortalama 0.90 -> 0.60   |   1/3 oy, ortalama 0.60 -> 0.20
  "Kesinlik" değil "tutarlılık" göstergesidir (kalibre olasılık değil); 3 modelde 2/3 oyun üst sınırı 0.667'dir.
"""
import sys
from pathlib import Path

# Test edilen (yalnız train ile eğitilmiş) modelle çalıştırmak için:  PAYLOAD_MODEL_MODE=train python predict_ensemble.py ...
from model import predict, predict_detail


def tahmin_detay(payload):
    """Ayrıntılı sözlük (hata ayıklama için): {"tur", "guven", "oy", "yontemler"}"""
    return predict_detail(payload)


def tahmin(payload):
    """payload -> (saldırı_türü, güven)   örn. ("sqli", 0.9741).  Hesap model.py'nin docstring'inde."""
    return predict(payload)


# ---------- KOMUT SATIRI ----------
def _goster(payload, ayrinti):
    print(tahmin(payload))
    if ayrinti:
        d = tahmin_detay(payload)
        print(f"   oy: {d['oy']}   " + "  ".join(f"{k}={t}(%{p * 100:.0f})" for k, (t, p) in d["yontemler"].items()))


if __name__ == "__main__":
    args = sys.argv[1:]
    v = "-v" in args
    args = [a for a in args if a != "-v"]
    if args and args[0] == "--file":
        for line in Path(args[1]).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                _goster(line, v)
    elif args:
        for a in args:
            _goster(a, v)
    else:
        print("Bir payload yaz ve Enter'a bas. Çıkmak için boş satır veya 'q'.")
        while True:
            try:
                text = input("\npayload> ")
            except EOFError:
                break
            if text.strip().lower() in ("", "q", "quit", "exit"):
                break
            _goster(text, v)