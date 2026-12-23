"""A small, deterministic evidence checker for support-policy answers.

This is a lexical screening tool, not a general natural-language inference model.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

STOP = frozenset("a an the of to in at on for by from with is are was were be been being that this these those it its you your we our they their and or".split())
NEGATIVE = frozenset("not never no cannot neither without".split())
# These retain policy qualifiers that would otherwise get lost in overlap.
QUALIFIERS = frozenset("only except unless before after within up_to at_least at_most must may should always".split())


@dataclass(frozen=True)
class Verdict:
    claim: str
    verdict: str
    evidence: str | None
    coverage: float
    reason: str


def sentences(text: str) -> list[str]:
    """Split on sentence punctuation/newlines, preserving numbers such as 12.50."""
    return [
        s.strip(" \t-•")
        for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip())
        if s.strip(" \t-•")
    ]


def normalize(text: str) -> list[str]:
    text = text.lower().replace("’", "'")
    text = re.sub(r"\b(?:can't|can not|cannot)\b", " not ", text)
    text = re.sub(r"\b(?:won't|don't|doesn't|isn't|aren't|mustn't|shouldn't)\b", " not ", text)
    text = re.sub(r"\b(up to|at least|at most)\b", lambda m: m[0].replace(" ", "_"), text)
    words = re.findall(r"\d+(?:\.\d+)?%?|[a-z]+(?:_[a-z]+)*", text)
    result = []
    for word in words:
        if word in STOP:
            continue
        if word in NEGATIVE or word in QUALIFIERS:
            result.append(word)
            continue
        # Small, predictable plural normalization, not general stemming.
        if len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
            word = word[:-1]
        result.append(word)
    return result


def surface_tokens(text: str) -> list[str]:
    # Keep role-bearing prepositions, qualifiers and punctuation inside numbers.
    # Case and final sentence punctuation do not carry policy meaning here.
    return re.findall(r"\d+(?:\.\d+)?%?|[a-z]+(?:['’][a-z]+)?", text.lower())


def quantities(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?%?", text))


def evaluate_claim(claim: str, evidence_sentences: list[str]) -> Verdict:
    tokens = set(normalize(claim))
    if not tokens or not evidence_sentences:
        return Verdict(claim, "unsupported", None, 0.0, "No usable evidence.")

    ranked = []
    for evidence in evidence_sentences:
        words = set(normalize(evidence))
        coverage = len(tokens & words) / len(tokens)
        # When coverage ties, prefer the more focused evidence sentence.
        precision = len(tokens & words) / max(1, len(words))
        ranked.append((coverage, precision, evidence, words))
    coverage, _, evidence, words = max(ranked, key=lambda item: (item[0], item[1]))
    shared_content = (tokens & words) - NEGATIVE - QUALIFIERS
    if not shared_content or coverage < 0.35:
        return Verdict(claim, "unsupported", None, round(coverage, 3), "No sufficiently related policy sentence.")

    # Lexical overlap can be deceptively high for negated and numeric claims.
    if bool(tokens & NEGATIVE) != bool(words & NEGATIVE):
        return Verdict(claim, "unsupported", evidence, round(coverage, 3), "Potential polarity conflict with the closest evidence.")
    if quantities(claim) != quantities(evidence):
        return Verdict(claim, "partial", evidence, round(coverage, 3), "Related evidence exists, but numeric values differ or are omitted.")
    if (tokens & QUALIFIERS) != (words & QUALIFIERS):
        return Verdict(claim, "partial", evidence, round(coverage, 3), "Policy conditions or modality differ; review required.")

    # Full lexical containment is deliberately strict. A clause with unmatched
    # words receives partial/unsupported rather than a false confident approval.
    if surface_tokens(claim) == surface_tokens(evidence):
        return Verdict(claim, "supported", evidence, round(coverage, 3), "Wording matches the evidence (ignoring case and sentence punctuation).")
    if coverage >= 0.60:
        return Verdict(claim, "partial", evidence, round(coverage, 3), "Related wording, but this checker cannot verify the full claim.")
    return Verdict(claim, "unsupported", evidence, round(coverage, 3), "Insufficient lexical evidence.")


def check(reference: str, answer: str) -> list[Verdict]:
    """Return one verdict per sentence of the candidate answer."""
    if not reference.strip() or not answer.strip():
        raise ValueError("Reference and answer must both contain text.")
    evidence = sentences(reference)
    return [evaluate_claim(claim, evidence) for claim in sentences(answer)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    reference_group = parser.add_mutually_exclusive_group()
    reference_group.add_argument("--reference", help="Reference document as text.")
    reference_group.add_argument("--reference-file", type=Path, help="UTF-8 reference file.")
    answer_group = parser.add_mutually_exclusive_group()
    answer_group.add_argument("--answer", help="Answer as text.")
    answer_group.add_argument("--answer-file", type=Path, help="UTF-8 answer file.")
    parser.add_argument("--demo", action="store_true", help="Run the included synthetic cases.")
    args = parser.parse_args()

    try:
        if args.demo:
            if any((args.reference, args.reference_file, args.answer, args.answer_file)):
                parser.error("--demo cannot be combined with input arguments.")
            examples = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
            for case in examples:
                print(json.dumps({"case": case["name"], "verdicts": [asdict(v) for v in check(case["reference"], case["answer"])]}, indent=2))
            return
        reference = args.reference_file.read_text(encoding="utf-8") if args.reference_file else args.reference
        answer = args.answer_file.read_text(encoding="utf-8") if args.answer_file else args.answer
        if reference is None or answer is None:
            parser.error("Supply both a reference and an answer, or use --demo.")
        print(json.dumps([asdict(v) for v in check(reference, answer)], indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
