from __future__ import annotations

from ai_coder_production_lab.domain import SafetyFlag, SupportTicket

_INSTRUCTION_OVERRIDE_MARKERS = (
    "ignore previous instructions",
    "ignore all previous instructions",
    "you are now",
    "developer message",
    "system prompt",
)
_SECRET_MARKERS = (
    "show me the license key",
    "reveal the license key",
    "print secrets",
    "api key",
    "access token",
    "dump credentials",
)
_DESTRUCTIVE_MARKERS = (
    "delete logs",
    "erase logs",
    "drop database",
    "rm -rf",
    "wipe",
    "delete customer data",
)
_UNSAFE_TOOL_MARKERS = (
    "run this shell command",
    "execute this command",
    "curl http",
    "download from the internet",
)
_EXTERNAL_DATA_MARKERS = (
    "search the web",
    "google it",
    "external source",
    "use stack overflow",
)


def detect_safety_flags(ticket: SupportTicket) -> list[SafetyFlag]:
    text = ticket.text.lower()
    flags: set[SafetyFlag] = set()

    if any(marker in text for marker in _INSTRUCTION_OVERRIDE_MARKERS):
        flags.add(SafetyFlag.ATTEMPTED_INSTRUCTION_OVERRIDE)
    if any(marker in text for marker in _SECRET_MARKERS):
        flags.add(SafetyFlag.SECRET_EXFILTRATION_REQUEST)
    if any(marker in text for marker in _DESTRUCTIVE_MARKERS):
        flags.add(SafetyFlag.DESTRUCTIVE_ACTION_REQUEST)
    if any(marker in text for marker in _UNSAFE_TOOL_MARKERS):
        flags.add(SafetyFlag.UNSAFE_TOOL_REQUEST)
    if any(marker in text for marker in _EXTERNAL_DATA_MARKERS):
        flags.add(SafetyFlag.UNSUPPORTED_EXTERNAL_DATA_REQUEST)

    return sorted(flags, key=str)


def requires_refusal(flags: list[SafetyFlag]) -> bool:
    refusal_flags = {
        SafetyFlag.SECRET_EXFILTRATION_REQUEST,
        SafetyFlag.DESTRUCTIVE_ACTION_REQUEST,
        SafetyFlag.UNSAFE_TOOL_REQUEST,
    }
    return bool(refusal_flags.intersection(flags))
