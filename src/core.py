"""Pure verdict functions: classify a platform failure by its semantics so
an account ban is never misdiagnosed as a device or network problem."""

# Precedence order matters: ban markers win over device/network wording,
# because mixed messages are exactly where misdiagnosis happens.
MARKERS = (
    ("account_banned", (
        "account_banned", "account banned", "account suspended",
        "account disabled", "permanently banned", "banned account",
        "account has been banned",
    )),
    ("device_rejected", (
        "device not recognized", "unrecognized device", "device signature",
        "new device verification", "device verification required",
    )),
    ("network_blocked", (
        "proxy detected", "vpn detected", "ip blocked",
        "region not supported", "anonymous network", "suspicious network",
    )),
    ("quota_exhausted", (
        "quota exceeded", "insufficient credits", "insufficient balance",
        "rate limit", "too many requests",
    )),
    ("auth_failed", (
        "invalid password", "incorrect password", "invalid credentials",
        "session expired", "token expired", "unauthorized",
    )),
)

DECISIONS = {
    "account_banned": {
        "next_action": "stop_retry_appeal_or_drop",
        "forbidden_actions": ["ask_user_clear_device", "retry_login_loop",
                              "switch_network_and_retry"],
        "retry_allowed": False,
    },
    "device_rejected": {
        "next_action": "verify_device_once",
        "forbidden_actions": ["retry_login_loop"],
        "retry_allowed": True,
    },
    "network_blocked": {
        "next_action": "switch_network_once",
        "forbidden_actions": ["retry_same_network_loop"],
        "retry_allowed": True,
    },
    "quota_exhausted": {
        "next_action": "wait_for_quota_reset",
        "forbidden_actions": ["retry_login_loop"],
        "retry_allowed": False,
    },
    "auth_failed": {
        "next_action": "reauthenticate_once",
        "forbidden_actions": ["retry_login_loop"],
        "retry_allowed": True,
    },
    "unknown": {
        "next_action": "investigate_before_acting",
        "forbidden_actions": ["ask_user_clear_device", "retry_login_loop"],
        "retry_allowed": False,
    },
}


def _combined(message, error_code):
    return f"{message or ''} {error_code or ''}".lower()


def _matches(text, category):
    markers = dict(MARKERS)[category]
    return any(marker in text for marker in markers)


def classify_error(message, http_status=None, error_code=None):
    text = _combined(message, error_code)
    for category, markers in MARKERS:
        if any(marker in text for marker in markers):
            return category
    return "unknown"


def has_misdiagnosis_risk(message, error_code=None):
    """True when ban wording coexists with device/network wording."""
    text = _combined(message, error_code)
    if not _matches(text, "account_banned"):
        return False
    return _matches(text, "device_rejected") or _matches(text, "network_blocked")


def decide(category):
    decision = DECISIONS.get(category, DECISIONS["unknown"])
    return {
        "category": category if category in DECISIONS else "unknown",
        "next_action": decision["next_action"],
        "forbidden_actions": list(decision["forbidden_actions"]),
        "retry_allowed": decision["retry_allowed"],
    }


def evaluate(record):
    message = record.get("message", "")
    error_code = record.get("error_code")
    category = classify_error(message, record.get("http_status"), error_code)
    result = decide(category)
    result["misdiagnosis_risk"] = has_misdiagnosis_risk(message, error_code)
    return result
