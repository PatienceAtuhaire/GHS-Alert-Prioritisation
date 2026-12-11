"""Pick-lists for the community form (plain-language label -> signal type used by the scoring model)."""
from __future__ import annotations

# (what the community member sees, signal_type stored)
SIGNAL_CHOICES = [
    ("Bleeding and high fever", "Viral haemorrhagic fever signal"),
    ("Diarrhoea and vomiting", "Suspected cholera"),
    ("Rash and fever", "Suspected measles"),
    ("Many people sick with fever", "Suspected fever outbreak"),
    ("Unusual deaths", "Unusual deaths"),
    ("Animals dying or sick", "Suspected anthrax"),
    ("Something else", "Other health concern"),
]

# Regions as listed on the public national reporting form
REGIONS = ["Acholi", "Ankole", "Arua", "Bugisu", "Bukedi", "Bunyoro", "Busoga", "Kampala", "Karamoja", "Kigezi", "Lango",
           "North Central", "South Central", "Teso", "Tooro", "West Nile", "Yumbe"]

SETTINGS = ["Community / village", "Health facility", "School", "Market", "Animal / wildlife", "Other"]
