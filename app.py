"""Pincode serviceability API (P4).

Reads p4_pincodes.csv from this folder and answers whether a pincode is
serviceable and whether cash on delivery (COD) is allowed for an order amount.

Run:     python app.py
Open:    http://127.0.0.1:5000/serviceability?pincode=560020&cod_amount=1200

The business rules are the 12 decisions listed in ASSUMPTIONS.md.
"""

import csv
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import Flask, jsonify, request

DATA_FILE = Path(__file__).resolve().parent / "p4_pincodes.csv"
PINCODE_PATTERN = re.compile(r"[0-9]{6}")
AMOUNT_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+)?")

REASON_NOT_FOUND = "Pincode not found in serviceability data"
REASON_NOT_SERVICEABLE = "Pincode is not serviceable"
REASON_COD_NOT_OFFERED = "COD is not offered at this pincode"
REASON_LIMIT_MISSING = "COD limit is not recorded for this pincode"

USAGE = "Use GET /serviceability?pincode=<6 digits>&cod_amount=<amount greater than 0>"

app = Flask(__name__)


def parse_limit(text):
    """Return the COD limit as a Decimal, or None when it is blank or not a number."""
    try:
        limit = Decimal(text)
    except InvalidOperation:
        return None
    return limit if limit.is_finite() else None


def load_rules(path):
    """Build one merged rule per pincode, keeping the strictest value in each column.

    A pincode is serviceable, and has COD enabled, only when every one of its
    rows says Y. The limits of all its rows are collected so the lowest can be
    used, and a blank limit on any row is remembered as a missing limit.
    """
    rules = {}
    with open(path, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            cells = {key.strip(): (value or "").strip() for key, value in row.items() if key}
            pincode = cells.get("pincode", "")
            if not pincode:
                continue
            rule = rules.setdefault(
                pincode, {"serviceable": True, "cod_enabled": True, "limits": [], "limit_missing": False}
            )
            rule["serviceable"] &= cells.get("serviceable", "").upper() == "Y"
            rule["cod_enabled"] &= cells.get("cod_allowed", "").upper() == "Y"
            limit = parse_limit(cells.get("max_cod", ""))
            if limit is None:
                rule["limit_missing"] = True
            else:
                rule["limits"].append(limit)
    return rules


def as_number(value):
    """Return a whole Decimal as an int, so JSON shows 5000 instead of 5000.0."""
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def as_text(value):
    """Return the exact value as plain text, without trailing zeros or an exponent."""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def answer(pincode, serviceable, cod_allowed, max_cod, reason):
    return {
        "pincode": pincode,
        "serviceable": serviceable,
        "cod_allowed": cod_allowed,
        "max_cod": None if max_cod is None else as_number(max_cod),
        "reason": reason,
    }


def check(pincode, amount):
    """Apply the checks in the order given in ASSUMPTIONS.md and build the answer."""
    rule = RULES.get(pincode)
    if rule is None:
        return answer(pincode, False, False, None, REASON_NOT_FOUND)

    # The limit is reported only when COD is enabled and every row recorded one.
    lowest = min(rule["limits"]) if rule["limits"] else None
    max_cod = lowest if rule["cod_enabled"] and not rule["limit_missing"] else None

    if not rule["serviceable"]:
        return answer(pincode, False, False, max_cod, REASON_NOT_SERVICEABLE)
    if not rule["cod_enabled"]:
        return answer(pincode, True, False, max_cod, REASON_COD_NOT_OFFERED)
    if rule["limit_missing"]:
        return answer(pincode, True, False, max_cod, REASON_LIMIT_MISSING)
    if amount > lowest:
        reason = f"COD amount {as_text(amount)} exceeds the limit of {as_text(lowest)}"
        return answer(pincode, True, False, max_cod, reason)
    return answer(pincode, True, True, max_cod, None)


def validate(params):
    """Return the pincode and amount, or raise ValueError with a message."""
    pincode = (params.get("pincode") or "").strip()
    if not pincode:
        raise ValueError("pincode is required")
    if not PINCODE_PATTERN.fullmatch(pincode):
        raise ValueError("pincode must be exactly 6 digits")

    amount_text = (params.get("cod_amount") or "").strip()
    if not amount_text:
        raise ValueError("cod_amount is required")
    if not AMOUNT_PATTERN.fullmatch(amount_text) or Decimal(amount_text) <= 0:
        raise ValueError("cod_amount must be a number greater than 0")
    return pincode, Decimal(amount_text)


@app.get("/")
def index():
    return jsonify({"service": "Pincode serviceability API", "usage": USAGE})


@app.get("/serviceability")
def serviceability():
    try:
        pincode, amount = validate(request.args)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    return jsonify(check(pincode, amount))


@app.errorhandler(404)
@app.errorhandler(405)
def route_error(error):
    return jsonify({"error": f"{error.name}. {USAGE}"}), error.code


try:
    RULES = load_rules(DATA_FILE)
except FileNotFoundError:
    raise SystemExit(f"Data file not found: {DATA_FILE}")

if __name__ == "__main__":
    print(f"Loaded {len(RULES)} pincodes from {DATA_FILE.name}")
    print(f"Open http://127.0.0.1:5000/serviceability?pincode=560020&cod_amount=1200")
    app.run(host="127.0.0.1", port=5000, debug=False)
