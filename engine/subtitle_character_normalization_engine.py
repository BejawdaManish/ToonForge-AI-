import re


CURRENCY_SYMBOLS = {
    "\u20b9": "Rs.",
    "\u20ac": "EUR",
    "\u00a3": "GBP",
    "\u00a5": "JPY",
}


SYMBOL_REPLACEMENTS = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
    "\u2026": "...",
    "\u00d7": "x",
    "\u00f7": "/",
    "\u00b1": "+/-",
    "\u2264": "<=",
    "\u2265": ">=",
    "\u2260": "!=",
    "\u00b0": " deg ",
    "\u00a9": "(C)",
    "\u00ae": "(R)",
    "\u2122": "(TM)",
    "\u2022": "-",
    "\u00a0": " ",
    "\u202f": " ",
    "\u2009": " ",
}


def normalize_special_characters(text):

    if not isinstance(text, str):
        raise ValueError("Invalid dialogue type")

    result = text

    changes = []

    for symbol, replacement in CURRENCY_SYMBOLS.items():

        count = result.count(symbol)

        if count:

            result = re.sub(
                re.escape(symbol) + r"[ \t]*",
                replacement + " ",
                result
            )

            changes.append({
                "source": symbol,
                "replacement": replacement,
                "count": count
            })

    for symbol, replacement in SYMBOL_REPLACEMENTS.items():

        count = result.count(symbol)

        if count:

            result = result.replace(
                symbol,
                replacement
            )

            changes.append({
                "source": symbol,
                "replacement": replacement,
                "count": count
            })

    unsupported = sorted({
        char
        for char in result
        if not char.isascii()
        and not "\u0900" <= char <= "\u097F"
    })

    return {
        "source": text,
        "text": result,
        "changes": changes,
        "total_changes": sum(
            item["count"]
            for item in changes
        ),
        "unsupported_characters": unsupported,
        "review_required": bool(
            unsupported
        )
    }
