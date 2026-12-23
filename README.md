# Grounded or not — policy answer checker

A dependency-free Python CLI and function that checks a support assistant's answer against a supplied policy document, sentence by sentence. It is a **conservative lexical baseline**, not proof of semantic truth.

## Run

Requirements: Python 3.10+; no API key, packages or internet connection needed.

```sh
python checker.py --demo
python -m unittest -v
```

Try your own inputs:

```sh
python checker.py --reference "Returns are accepted within 30 days." --answer "Returns are accepted within 30 days. Shipping is always free."
python checker.py --reference-file policy.txt --answer-file answer.txt
```

Or import `check(reference, answer)` from `checker.py`. Each result includes the claim, status, closest evidence, token coverage (0–1, **not** a probability), and a reason.

## Approach

1. Split the policy and answer into sentences.
2. Normalize case, common contractions, plurals and function words.
3. Rank each policy sentence using claim-token coverage, then evidence precision.
4. Screen for mismatching negation, numbers and restrictive qualifiers.
5. Return **supported** for matching surface wording (ignoring case and sentence punctuation), **partial** when related evidence is present but wording/conditions differ, and **unsupported** when little relevant evidence exists or polarity appears to conflict.

Example outputs:
- Supported: the policy and answer both say customers may return unopened accessories within 30 days.
- Unsupported: a delivery policy doesn't establish a free laptop.
- Mixed: a supported cancellation claim, an unverified delivery time, and an unsupported gift-card claim.

All policy and answer examples are synthetic. No employer material, personal information, or secrets are included.

## Trade-offs and what to improve

A sentence can include multiple claims; this baseline doesn't split or combine clauses across evidence sentences. It also struggles with paraphrases, synonyms, pronouns, spelled-out numbers, exception scope and domain terminology. Word coverage is only a *retrieval signal*: reordered words or omitted modifiers may change meaning. Numeric differences are flagged for review, rather than called provably false.

With more time, I would first split compound clauses into atomic claims and pair retrieval with a calibrated natural-language inference model. I would measure false-positive support decisions on a labelled set including paraphrases, contradictions, quantities and exceptions. I prioritize precision over accepting plausible but unverified answers.

## Tests

The seven unit tests cover the three synthetic examples, negation, missing conditions, reversed role ordering, changed prepositions, decimal sentence splitting, and invalid empty input.
