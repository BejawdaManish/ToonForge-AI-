import re
import textwrap


def resolve_subtitle_text(line, language):

    spoken = line["text"]

    if "subtitle_text" not in line:
        return spoken

    display = line["subtitle_text"]

    if not isinstance(display, str) or not display.strip():
        raise ValueError("Empty or invalid subtitle text")

    display = " ".join(display.split())

    if not display.isascii():
        raise ValueError("Subtitle must use English letters")

    if not re.search(r"[A-Za-z]", display):
        raise ValueError("Subtitle must contain letters")

    if "<" in display or ">" in display:
        raise ValueError("Subtitle markup is not allowed")

    return display


def format_subtitle(text):

    for width in (34, 40):

        wrapped = textwrap.fill(
            text,
            width=width,
            break_long_words=False,
            break_on_hyphens=False
        )

        lines = wrapped.splitlines()

        if len(lines) <= 2 and all(
            len(line) <= width for line in lines
        ):
            return wrapped

    raise ValueError("Subtitle exceeds two-line limit")
