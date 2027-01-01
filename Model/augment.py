"""
augment.py - (YENİ) Eğitim verisi için rastgele mutasyonlar.
Norm örneklere saldırı işareti (--, /**/ ...) EKLENMEZ (etiket gürültüsü olmasın); yalnızca saldırılara uygulanır.
"""
import random
from urllib.parse import quote

SAFE_OPS = [
    lambda s, r: "".join(c.upper() if r.random() < .5 else c.lower() for c in s),   # sElEcT
    lambda s, r: quote(s, safe=""),                                                  # URL kodlama
    lambda s, r: quote(quote(s, safe=""), safe=""),                                  # çift kodlama
    lambda s, r: r.choice(["hello ", "id=", "q=", "x "]) + s,                        # önek
    lambda s, r: s + r.choice([" ok", " thanks", "&a=1"]),                           # kuyruk
]
ATTACK_OPS = SAFE_OPS + [
    lambda s, r: s.replace(" ", r.choice(["/**/", "%09", "+", "\t", "%0a"])),        # boşluk yerine atlatma
    lambda s, r: s + r.choice([" --", ";", "#"]),
]


def mutate(p, rng: random.Random, is_attack: bool):
    ops = ATTACK_OPS if is_attack else SAFE_OPS
    for op in rng.sample(ops, rng.randint(1, 2)):
        p = op(p, rng)
    return p