"""Stanford AI Lab (SAIL) 7-bit Character Set & Glyph Translation.

The SAIL Data Disc and III display terminals mapped ASCII control positions
(octal 001..037) and special positions (136, 137, 175..177) to mathematical
and ALGOL/SAIL/LISP glyphs: ↓ α β ∧ ¬ ε π λ γ δ ∫ ± ⊕ ∞ ∂ ⊂ ⊃ ∩ ∪ ∀ ∃ ⊗ ↔ _ → ~ ≠ ≤ ≥ ≡ ∨.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class SAILGlyph:
    octal: int
    glyph: str
    name: str
    ascii_fallback: str


SAIL_CONTROL_GLYPHS: List[SAILGlyph] = [
    SAILGlyph(0o00, "·", "NUL", " "),
    SAILGlyph(0o01, "↓", "DOWN ARROW", "v"),
    SAILGlyph(0o02, "α", "ALPHA", "ALPHA"),
    SAILGlyph(0o03, "β", "BETA", "BETA"),
    SAILGlyph(0o04, "∧", "LOGICAL AND", "&"),
    SAILGlyph(0o05, "¬", "LOGICAL NOT", "~"),
    SAILGlyph(0o06, "ε", "EPSILON", "EPS"),
    SAILGlyph(0o07, "π", "PI", "PI"),
    SAILGlyph(0o10, "λ", "LAMBDA", "LAMBDA"),
    SAILGlyph(0o11, "γ", "GAMMA", "GAMMA"),
    SAILGlyph(0o12, "δ", "DELTA", "DELTA"),
    SAILGlyph(0o13, "∫", "INTEGRAL", "INT"),
    SAILGlyph(0o14, "±", "PLUS-MINUS", "+/-"),
    SAILGlyph(0o15, "⊕", "CIRCLE PLUS", "(+)"),
    SAILGlyph(0o16, "∞", "INFINITY", "INF"),
    SAILGlyph(0o17, "∂", "PARTIAL DERIV", "d/d"),
    SAILGlyph(0o20, "⊂", "SUBSET OF", "<="),
    SAILGlyph(0o21, "⊃", "SUPERSET OF", ">="),
    SAILGlyph(0o22, "∩", "INTERSECTION", "AND"),
    SAILGlyph(0o23, "∪", "UNION", "OR"),
    SAILGlyph(0o24, "∀", "FOR ALL", "FORALL"),
    SAILGlyph(0o25, "∃", "THERE EXISTS", "EXISTS"),
    SAILGlyph(0o26, "⊗", "CIRCLE TIMES", "^"),
    SAILGlyph(0o27, "↔", "DOUBLE ARROW", "<->"),
    SAILGlyph(0o30, "_", "UNDERSCORE", "_"),
    SAILGlyph(0o31, "→", "RIGHT ARROW", "->"),
    SAILGlyph(0o32, "~", "TILDE", "~"),
    SAILGlyph(0o33, "≠", "NOT EQUAL", "!="),
    SAILGlyph(0o34, "≤", "LESS OR EQUAL", "<="),
    SAILGlyph(0o35, "≥", "GREATER OR EQUAL", ">="),
    SAILGlyph(0o36, "≡", "EQUIVALENCE", "=="),
    SAILGlyph(0o37, "∨", "LOGICAL OR", "|"),
]

SAIL_EXTRA_GLYPHS: List[SAILGlyph] = [
    SAILGlyph(0o136, "↑", "UP ARROW", "^"),
    SAILGlyph(0o137, "←", "LEFT ARROW (ASSIGN)", ":="),
    SAILGlyph(0o175, "◊", "ALTMODE (ESC)", "$"),
]

GLYPH_BY_CHAR: Dict[str, SAILGlyph] = {
    g.glyph: g for g in (SAIL_CONTROL_GLYPHS[1:] + SAIL_EXTRA_GLYPHS)
}

GLYPH_BY_OCTAL: Dict[int, SAILGlyph] = {
    g.octal: g for g in (SAIL_CONTROL_GLYPHS + SAIL_EXTRA_GLYPHS)
}


def normalize_sail_ascii(text: str) -> str:
    """Normalize SAIL Unicode glyphs into standard ASCII equivalents for parsers."""
    replacements = {
        "←": ":=",
        "→": "->",
        "≠": "!=",
        "≤": "<=",
        "≥": ">=",
        "≡": "==",
        "∧": " AND ",
        "∨": " OR ",
        "¬": " NOT ",
        "⊗": " ^ ",
        "↑": "^",
        "λ": "LAMBDA",
        "π": "PI",
    }
    out = text
    for glyph, ascii_eq in replacements.items():
        if glyph in out:
            out = out.replace(glyph, ascii_eq)
    return out


def render_for_terminal(text: str, use_unicode: bool = True) -> str:
    """Render SAIL glyphs either as Unicode or pure ASCII fallbacks."""
    if use_unicode:
        return text
    out = text
    for glyph, info in GLYPH_BY_CHAR.items():
        if glyph in out:
            out = out.replace(glyph, info.ascii_fallback)
    return out


def format_sail_table() -> str:
    """Return a formatted reference chart of the SAIL 7-bit character set."""
    lines = [
        "STANFORD AI LAB (SAIL) 7-BIT CHARACTER SET (DATA DISC / III)",
        "OCT   GLYPH  NAME                  ASCII FALLBACK",
        "---   -----  --------------------  --------------",
    ]
    for g in SAIL_CONTROL_GLYPHS[1:] + SAIL_EXTRA_GLYPHS:
        lines.append(f"{g.octal:03o}   {g.glyph}      {g.name:<20}  {g.ascii_fallback}")
    lines.append("")
    lines.append("Bucky bits (SAIL Space-Cadet / Knight keyboard):")
    lines.append("  CONTROL (α), META (β), CONTROL-META (ε / TOP) — used in E editor.")
    return "\n".join(lines)
