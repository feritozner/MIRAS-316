"""Etiket sabitleri. Modeli yüklemeden (ana süreçte) kullanılabilsin diye model.py'den ayrıdır."""
from .rules import RULE_LABELS

BENIGN = "norm"
MODEL_LABELS = [BENIGN, "sqli", "xss", "cmdi", "path-traversal", "xxe", "ssti-csti", "nosqli"]
LABELS = [*MODEL_LABELS, *RULE_LABELS]
