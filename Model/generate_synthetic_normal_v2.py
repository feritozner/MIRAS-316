import csv
import random
from pathlib import Path

SEED = 42
SAMPLE_COUNT = 2000

from paths import SENTETIK
from real_text import REAL

OUTPUT_FILE = SENTETIK / "Synthetic_Normal_Payloads_v2.csv"

random.seed(SEED)

NORMAL_SYMBOLS = [
    "!", "?", ".", ",", ";", ":", "...", "!!", "???",
    "(", ")", "[", "]", "{", "}", "-", "_", "+", "=",
    "*", "&", "%", "$", "#", "@", "~", "^", "/", "\\",
    "'", '"', "`", "🙂", "😊"
]

NORMAL_MESSAGES = [
    "Hello", "Hello!", "Hello; how are you?",
    "How are you?", "Good morning!", "Good night.",
    "Thank you!", "Please help me.",
    "This is a normal message.",
    "I am learning Python.",
    "Random Forest is a machine learning algorithm.",
    "What is the weather today?",
    "Can you explain this code?",
    "The result is correct.",
    "I have a question!",
    "This sentence contains punctuation.",
    "Wait...", "Really?", "No problem!",
    "Merhaba!", "Nasılsın?",
    "Bugün hava çok güzel.",
    "Bu normal bir kullanıcı mesajıdır.",
    "Yardımcı olabilir misin?",
    "Teşekkür ederim.",
    "Bu kod neden çalışmıyor?"
]

PREFIXES = [
    "Hello", "Hi", "Test", "Note", "Message",
    "User input", "Example", "Result", "Status",
    "Merhaba", "Not", "Mesaj", "Sonuç", "Deneme"
]

SUFFIXES = [
    "please", "thank you", "is this correct",
    "I have a question", "just testing",
    "normal input", "hello again", "nasılsın",
    "yardım eder misin", "bu doğru mu"
]

PUNCTUATION = ["!", "?", ".", "...", "!!", "?!", ";", ":"]


def generate_normal_payloads():
    # Tekrarlanan örnekleri otomatik olarak engeller.
    payloads = set(NORMAL_SYMBOLS + NORMAL_MESSAGES)

    # Doğal metin kombinasyonları
    for prefix in PREFIXES:
        for suffix in SUFFIXES:
            for punctuation in PUNCTUATION:
                payloads.add(
                    f"{prefix} {suffix}{punctuation}"
                )

    # Farklı kısa mesajlar ve test girdileri
    # Sayısal son ekler benzersiz örnek üretimini kolaylaştırır.
    counter = 0

    while len(payloads) < SAMPLE_COUNT:
        counter += 1

        prefix = random.choice(PREFIXES)
        suffix = random.choice(SUFFIXES)
        punctuation = random.choice(PUNCTUATION)

        if REAL:                                   # sayaçlı şablon yerine gerçek cümle
            payload = random.choice(REAL).rstrip(".!?;: ") + punctuation
        else:
            payload = f"{prefix} {suffix} {counter}{punctuation}"

        payloads.add(payload)

    # Örnekleri karıştır ve istenen sayıya indir.
    payloads = list(payloads)
    random.shuffle(payloads)

    return payloads[:SAMPLE_COUNT]


def main():
    payloads = generate_normal_payloads()

    with OUTPUT_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "payload", "length", "attack_type", "label"
        ])

        for payload in payloads:
            writer.writerow([
                payload,
                len(payload),
                "norm",
                0
            ])

    print(f"Dosya: {OUTPUT_FILE}")
    print(f"Üretilen örnek sayısı: {len(payloads)}")
    print("İlk 10 örnek:")

    for payload in payloads[:10]:
        print(repr(payload))


if __name__ == "__main__":
    main()