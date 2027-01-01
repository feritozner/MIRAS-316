import pandas as pd
import random
from paths import SENTETIK

# ==========================================
# TEMEL SQLİ PAYLOAD'LARI
# ==========================================
BASE_SQLI_PAYLOADS = [
    "' OR 1=1",
    "' OR '1'='1",
    "' OR 1=1--",
    "' OR 1=1;--",
    "' UNION SELECT null--",
    "admin'--",
    "1' OR '1'='1",
    "' AND 1=1--",
    "' OR 'a'='a",
    "' OR SLEEP(5)--",
    "' UNION SELECT null,null,null--",
    "1; DROP TABLE users--",
    "' OR username IS NOT NULL--",
    "' OR 1=1#",
    "' OR 1=1/*",
    "1' OR '1'='1'/*",
    "' UNION SELECT 1,2,3--",
    "' OR 'x'='x",
    "' AND 1=CONVERT(int,(SELECT TOP 1 table_name FROM information_schema.tables))--",
    "'; WAITFOR DELAY '0:0:5'--",
]

# ==========================================
# UZUN MASUM ÖNEKLER (Semantic Overload için)
# ==========================================
BENIGN_PREFIXES = [
    "Search results for your query",
    "User profile information display",
    "Product description and details",
    "Please enter your valid credentials",
    "Dashboard overview and statistics",
    "Contact us for more information",
    "System configuration settings page",
    "Your shopping cart is currently empty",
    "Login successful redirecting to home",
    "Account settings and preferences",
    "Order confirmation and receipt",
    "Payment processing information",
    "Shipping address and details",
    "Newsletter subscription form",
    "Password reset request submitted",
    "File upload completed successfully",
    "Database connection established",
    "API endpoint response received",
    "Session token validated successfully",
]

# ==========================================
# VARYASYON ÜRETİMİ
# ==========================================
new_rows = []

for payload in BASE_SQLI_PAYLOADS:
    payload = payload.strip()
    
    for prefix in BENIGN_PREFIXES:
        # 1. Boşluklu birleşim (kontrol grubu)
        variant1 = f"{prefix} {payload}"
        new_rows.append([variant1, len(variant1), "sqli", "anom"])
        
        # 2. Boşluksuz birleşim (KRİTİK)
        variant2 = f"{prefix}{payload}"
        new_rows.append([variant2, len(variant2), "sqli", "anom"])
        
        # 3. İlk tırnağı URL encode (%27)
        if "'" in payload:
            encoded = payload.replace("'", "%27", 1)
            variant3 = f"{prefix}{encoded}"
            new_rows.append([variant3, len(variant3), "sqli", "anom"])
        
        # 4. İlk tırnağı HTML entity (&#39;)
        if "'" in payload:
            entity = payload.replace("'", "&#39;", 1)
            variant4 = f"{prefix}{entity}"
            new_rows.append([variant4, len(variant4), "sqli", "anom"])
        
        # 5. Case mutation ('or -> 'Or, 'oR, 'OR)
        if payload.startswith("'") and len(payload) > 3:
            mutations = [
                payload[1:3].upper(),
                payload[1:3].lower(),
                payload[1].upper() + payload[2].lower(),
                payload[1].lower() + payload[2].upper()
            ]
            for mutation in mutations:
                mutated = "'" + mutation + payload[3:]
                variant5 = f"{prefix}{mutated}"
                new_rows.append([variant5, len(variant5), "sqli", "anom"])
        
        # 6. Double encoding (%2527)
        if "'" in payload:
            double_enc = payload.replace("'", "%2527", 1)
            variant6 = f"{prefix}{double_enc}"
            new_rows.append([variant6, len(variant6), "sqli", "anom"])

# ==========================================
# KAYDET
# ==========================================
df = pd.DataFrame(new_rows, columns=["payload", "length", "attack_type", "label"])
df = df.drop_duplicates(subset=["payload"])
df.to_csv(SENTETIK / "Synthetic_SQLi_Dataset.csv", index=False, quoting=1)

print(f"✓ {len(df)} satır üretildi: Synthetic_SQLi_Dataset.csv")
print(f"\nÖrnek çıktılar:")
print(df.head(15))