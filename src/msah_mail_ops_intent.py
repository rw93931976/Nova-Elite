"""Unified MSAH mail / dig / deliverability voice turns (Ray Nov 20 — one section)."""
from __future__ import annotations

import re

from mail_deliverability_intent import is_mail_deliverability_intent
from mail_send_calendar_intent import (
    is_decision_ask,
    is_mail_send_calendar_intent,
    is_off_day_send_question,
    is_open_process_question,
)

_ROLE = re.compile(
    r"\b("
    r"who\s+digs|who\s+sends|do\s+you\s+dig|do\s+you\s+send|"
    r"does\s+kate\s+dig|grok\s+dig|outbound"
    r")\b",
    re.I,
)
_HELD = re.compile(
    r"\b("
    r"held\s+wednesday|hold\s+wednesday|"
    r"what\s+happened.{0,40}wednesday|"
    r"didn'?t\s+send\s+wednesday|"
    r"why\s+(?:no|didn'?t)\s+send\s+wednesday"
    r")\b",
    re.I,
)
_MAIL_BOARD = re.compile(
    r"\b(mail\s+board|what'?s\s+on\s+the\s+board|board\s+this\s+week)\b",
    re.I,
)
_BAND_MEANING = re.compile(
    r"\b("
    r"green|yellow|red|"
    r"what\s+does\s+that\s+mean|"
    r"next\s+week|affect\s+us|how\s+(?:will|does)\s+that"
    r")\b",
    re.I,
)


def is_msah_mail_ops_intent(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return False
    if _ROLE.search(t) or _HELD.search(t) or _MAIL_BOARD.search(t):
        return True
    if is_mail_send_calendar_intent(t) or is_mail_deliverability_intent(t):
        return True
    return False


def is_msah_mail_ops_direct_turn(text: str) -> bool:
    t = (text or "").strip()
    if not t or len(t.split()) > 40:
        return False
    from voice_grounding import (
        is_msah_live_business_partner_turn,
        needs_msah_live_business_lane,
    )

    if needs_msah_live_business_lane(t) or is_msah_live_business_partner_turn(t):
        return False
    # Nov 26: ANY decision ask goes to the brain (with mail facts injected), not the
    # canned fact line. Only a question about a locked-OFF day (Mon/Fri/weekend)
    # keeps its locked answer.
    if is_decision_ask(t) and not is_off_day_send_question(t):
        return False
    # Nov 27: an OPEN "how / what is the process" question is not a schedule lookup.
    # "How do we send our cold emails?" matched "do we send" and got the canned
    # "today is Friday, no mail" line twice. Canned lines answer time-anchored
    # lookups only; open process questions go to the brain with the standing reference.
    if is_open_process_question(t):
        return False
    from voice_grounding import is_partner_blast_whole_list_turn

    if is_partner_blast_whole_list_turn(t):
        return False
    if re.search(
        r"(?is)\b(day\s+brief|catch\s+me\s+up|whole\s+company)\b",
        t,
    ):
        return False
    return is_msah_mail_ops_intent(t)