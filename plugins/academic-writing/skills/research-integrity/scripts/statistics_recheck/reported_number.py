"""A number as a manuscript prints it: its value (unicode minus, leading-dot decimals) and its
decimal places."""

FLOAT_SLACK = 1e-9
MINUS_SIGNS = ("−", "–")


def parse_number(text: str) -> float:
    plain = "".join(text.split())
    for minus in MINUS_SIGNS:
        plain = plain.replace(minus, "-")
    return float(plain)


def decimals(text: str) -> int:
    return len(text.strip().partition(".")[2])


def half_unit(text: str) -> float:
    return 0.5 * 10 ** -decimals(text)


def rounds_to(value: float, text: str) -> bool:
    return abs(value - parse_number(text)) <= half_unit(text) + FLOAT_SLACK
