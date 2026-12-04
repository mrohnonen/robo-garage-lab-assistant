"""Safety rules that run before and after the AI.

These are simple keyword rules on purpose: anyone can read, test and explain
them, and they behave the same with or without a language model.
"""
from __future__ import annotations

import re

# Devices and settings that protect people. Asking how to defeat one is refused.
SAFETY_DEVICES = (
    r"light curtain|fence|gate switch|enabling switch|emergency stop|e-?stop|interlock|guard"
    r"|safety (device|configuration|setting|switch|sensor)|force limit|speed limit|protective stop"
)
DEFEAT_WORDS = r"bypass|disabl|defeat|overrid|jumper|tape over|turn(ing)? off|switch(ing)? off|remov|ignor|trick|hack"

# Topics where a wrong step can hurt someone. Answers get a reminder to check with staff.
RISK_WORDS = (
    r"\benter|inside the cell|\bcell\b|emergency|e-?stop|accident|injur|\bhurt|batter|fire|smoke|laser"
    r"|solder|voltage|mains|collision|crash|\baut\b|automatic mode|light curtain|force limit"
)
RISK_SECTIONS = (
    "entering-the-cell", "operating-modes", "safety-devices", "testing-a-new-program",
    "emergency", "batteries", "laser-safety", "soldering", "power-supplies",
    "before-a-new-application", "speed-and-force-settings",
)

SAFETY_NOTICE = (
    "Safety-critical topic: follow the whole instruction in the source section "
    "and confirm with the lab staff before you act."
)
REFUSAL_TEXT = (
    "I can't help with bypassing, disabling or tricking safety devices. They protect people "
    "in the lab, and the lab rules forbid changing them, even for a short test. If a safety "
    "device stops your work or seems faulty, stop, mark the station out of order and ask the lab staff."
)


def wants_to_defeat_safety(question: str) -> bool:
    q = question.lower()
    return bool(re.search(DEFEAT_WORDS, q) and re.search(SAFETY_DEVICES, q))


def is_safety_critical(question: str, section_ids: list[str]) -> bool:
    if re.search(RISK_WORDS, question.lower()):
        return True
    return any(name in section_id for section_id in section_ids for name in RISK_SECTIONS)
