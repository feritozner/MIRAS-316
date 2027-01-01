"""
extract_missed_payloads.py
"hatalı payloadlar.txt" dosyasını ham veri formatına çevirir:  payload,length,attack_type,label
  Missed_Payloads_train.csv : EĞİTİME girer (prepare_dataset.py -> SOURCES listesine ekle)
  Missed_Payloads_test.csv  : eğitime GİRMEZ, yalnızca "yeni payload'larda genelleme" ölçmek için (TEST_ORANI)
Dosyayı bu betikle aynı klasöre koy (ya da paths.py kullanıyorsan HAM klasörüne yazılır).

Kurallar:  başlıktan tür alınır ("- cmdi ...", "- SSTI/CSTI ...", "1. Log4Shell (log4shell)")
           DAHIL_ET dışındaki aileler atlanır (yeni sınıflar henüz modelde yok)
           satır devamı artıkları (";\\" + "ls") ve açıklama satırları atlanır
           çıplak aritmetik ("42*42") atlanır: normal matematikten ayırt edilemez ("7*8" gibi zararsız girdiler var)
"""
import re
import zlib
from pathlib import Path

try:
    from paths import HAM
    CIKTI = HAM
except ImportError:
    CIKTI = Path(__file__).resolve().parent

KAYNAK = Path(__file__).resolve().parent / "hatalı_payloadlar.txt"
DAHIL_ET = {"cmdi", "ssti-csti", "path-traversal"}       # yeni ailelere (log4shell, ssrf ...) şimdilik dokunulmuyor
TEST_ORANI = 0.20                                        # 0 yaparsan hepsi eğitime girer
BARE_ARITMETIK = re.compile(r"^\s*\d+\s*[*+\-/]\s*\d+\s*$")


def ayikla(yol):
    out, tur, devam = [], None, False
    for ham in Path(yol).read_text(encoding="utf-8", errors="replace").splitlines():
        s = ham.strip("\t ").rstrip()
        if not s:
            devam = False
            continue
        m = re.match(r"^\d+\.\s+.*\(([a-z0-9-]+)\)\s*$", s)
        if m:
            tur, devam = m.group(1), False
            continue
        if s.startswith("- cmdi"):
            tur = "cmdi"; continue
        if s.startswith("- SSTI"):
            tur = "ssti-csti"; continue
        if s.startswith("Engellenmeyen"):
            continue
        if devam and re.fullmatch(r"[a-z]+", s):               # ";\\" + alt satır "ls"
            devam = False
            continue
        devam = s.endswith("\\\\")
        if tur in DAHIL_ET and not BARE_ARITMETIK.match(s):
            out.append((s, tur))
    return list(dict.fromkeys(out))                            # tekrarları at, sırayı koru


def yaz(satirlar, yol):
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write('"payload","length","attack_type","label"\n')
        for p, t in satirlar:
            f.write('"%s","%d","%s","anom"\n' % (p.replace('"', '""'), len(p), t))


if __name__ == "__main__":
    veri = ayikla(KAYNAK)
    # Deterministik bölme: aynı payload her çalıştırmada aynı tarafa düşer
    test = [x for x in veri if zlib.crc32(x[0].encode()) % 100 < TEST_ORANI * 100]
    train = [x for x in veri if x not in set(test)]
    yaz(train, CIKTI / "Missed_Payloads_train.csv")
    yaz(test, CIKTI / "Missed_Payloads_test.csv")
    from collections import Counter
    print(f"{len(veri)} benzersiz payload  ->  train {len(train)}  test {len(test)}")
    print("train:", dict(Counter(t for _, t in train)), "\ntest :", dict(Counter(t for _, t in test)))