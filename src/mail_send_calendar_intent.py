"""Send-day calendar + sent-log counts — not pack-folder fiction (Ray Nov 20)."""
from __future__ import annotations

import re

# Phrases that are clearly about the send calendar (no bare weekday words here).
_SEND_CALENDAR = re.compile(
    r"\b("
    r"send\s+(?:mail|email)\s+today|"
    r"mail\s+today|"
    r"send\s+today|"
    r"do\s+we\s+send|"
    r"(?:are|do|will|can)\s+we\s+(?:be\s+)?(?:sending|mailing)\s+"
    r"(?:mail\s+|emails?\s+)?(?:today|tomorrow|tonight|this\s+week|next\s+week)|"
    r"is\s+today\s+a\s+send\s+day|"
    r"next\s+send\s+day|"
    r"when\s+do\s+we\s+send|"
    r"what\s+day\s+(?:do\s+we|can\s+we)\s+send|"
    r"how\s+many\s+(?:did\s+we\s+)?sent|"
    r"how\s+many\s+(?:emails?\s+)?(?:went\s+out|bounced)|"
    r"last\s+send\s+day|"
    r"send\s+days?\s+(?:of\s+the\s+week|this\s+week)"
    r")\b",
    re.I,
)

# A weekday only counts as a mail question when mail words ride with it
# ("I talked to Bob on Monday about his roof" is not a send-calendar question).
_WEEKDAY = re.compile(
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekend)\b", re.I
)
_MAILISH = re.compile(
    r"\b(mail|mailing|e-?mails?|pack|packs|bounce|bounces|"
    r"shops?|outreach|hello@|batch|letters?|arm|armed|paced|blast|"
    r"send\s+day|triage)\b",
    re.I,
)
# Days that are locked OFF for cold mail (Ray Nov 2): a question about sending then
# keeps the locked fact answer. Tue/Wed/Thu questions are judgment, not lookup.
_OFF_DAY = re.compile(r"\b(monday|friday|saturday|sunday|weekend)\b", re.I)

# One decision-ask detector for every mail handler (Nov 26): "should I", "would you",
# "is it smart/safe/ok", "what do you think", "talk me out", "worth it", "hold or go".
_DECISION_ASK = re.compile(
    r"\b("
    r"should\s+(?:i|we)|"
    r"go\s+ahead\s+and|"
    r"would\s+you|"
    r"what\s+would\s+you\s+do|"
    r"do\s+you\s+think|"
    r"what\s+do\s+you\s+think|"
    r"what'?s\s+your\s+(?:take|read|call|view|opinion)|"
    r"is\s+(?:it|that|this)\s+(?:a\s+)?(?:smart|safe|wise|ok(?:ay)?|good|bad|risky|worth)|"
    r"(?:is|are)\s+(?:\w+\s+){1,4}(?:safe|smart|wise|risky|worth\s+it)\b|"
    r"(?:is|are)\s+we\s+(?:ok(?:ay)?|safe|good)\s+to|"
    r"talk\s+me\s+out|"
    r"worth\s+(?:it|doing|the\s+risk)|"
    r"hold\s+(?:or|off)|"
    r"pull\s+the\s+trigger|"
    r"too\s+(?:risky|soon|much|many|early)|"
    r"(?:am\s+i|are\s+we)\s+(?:crazy|nuts|wrong|right)|"
    r"your\s+(?:advice|recommendation|judgment)|"
    r"(?:do|can)\s+you\s+(?:recommend|advise)"
    r")\b",
    re.I,
)


def is_mail_send_calendar_intent(text: str) -> bool:
    ql = (text or "").strip()
    if not ql:
        return False
    if _SEND_CALENDAR.search(ql):
        return True
    return bool(_WEEKDAY.search(ql) and _MAILISH.search(ql))


def is_decision_ask(text: str) -> bool:
    """Ray wants a judgment (take a side), not a fact read-back."""
    return bool(_DECISION_ASK.search((text or "").strip()))


def is_off_day_send_question(text: str) -> bool:
    """Send-calendar question that names a locked-off day (Mon/Fri/weekend)."""
    t = (text or "").strip()
    return bool(
        t and _OFF_DAY.search(t) and is_mail_send_calendar_intent(t)
    )


_OPEN_LEAD = re.compile(
    r"^(?:(?:and|so|well|but|okay|ok|now|alright|all right|yeah|then|also|um|uh|hey|kate)[,.]?\s+)*"
    r"(?:how|what|what's|why|walk me|explain|tell me|describe)\b",
    re.I,
)
_TIME_ANCHOR = re.compile(
    r"\b(today|tonight|tomorrow|yesterday|this\s+week|next\s+week|last\s+(?:week|send|night)|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekend|"
    r"how\s+many|bounce|bounc\w+|deliverab\w*|green|yellow|red|band|board|held|hold|"
    r"who\s+(?:digs|sends)|mean)\b",
    re.I,
)


_OPEN_AUX = re.compile(
    r"\b(?:how|what|what's)\s+(?:(?:do|does|did|is|are|would|should|can|will)\s+)?"
    r"(?:we|you|i|our|the|that|this|it)\b",
    re.I,
)


def is_open_process_question(text: str) -> bool:
    """Open how/what question with no time or number anchor: a brain question, not a canned lookup.

    Checked sentence by sentence and anywhere in the sentence, so a greeting or lead-in
    ("Hi, Kate." / "Okay. Thank you. But listen, I said, how do we...") cannot hide it.
    Nov 27: "How do we send our cold emails?" matched "do we send" and got the canned
    "today is Friday, no mail" line, three calls in a row.
    """
    t = (text or "").strip()
    if not t:
        return False
    for sent in re.split(r"(?<=[.?!])\s+", t):
        s = sent.strip()
        if not s:
            continue
        if _TIME_ANCHOR.search(s):
            continue
        if _OPEN_LEAD.search(s) or _OPEN_AUX.search(s):
            return True
    return False

def is_mail_send_calendar_direct_turn(text: str) -> bool:
    """Short send-calendar turns — scripted from sent-log + Chicago clock."""
    t = (text or "").strip()
    if not t or len(t.split()) > 36:
        return False
    if is_open_process_question(t):
        return False
    if re.search(r"\blast\s+.{0,24}send\s+day\b", t, re.I) and re.search(
        r"\b(how\s+many|went\s+out|bounce|what\s+date)\b", t, re.I
    ):
        return True
    if re.search(
        r"(?is)\b(day\s+brief|catch\s+me\s+up|whole\s+company|for\s+the\s+company\s+today)\b",
        t,
    ):
        return False
    # Bounce-only probes stay on deliverability lane
    if re.search(r"\bbounc|deliverability|reputation|2\s*%|4\s*%\b", t, re.I):
        if not re.search(r"\bsend\s+day|mail\s+today|how\s+many\s+sent\b", t, re.I):
            return False
    return is_mail_send_calendar_intent(t)
