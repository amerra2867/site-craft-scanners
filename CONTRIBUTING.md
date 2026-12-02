# Contributing

The most useful thing you can send is a **counterexample**: a site that scores badly and is excellent, or
scores 95 and is awful. That tells us the ruler is bent, which is worth more than a star.

## Ground rules

- Every point in the score must be re-checkable by a stranger with `view-source` on the date shown. No
  vibes, no model judgement, no taste.
- A check that can fire on a correct site is a bug. We already had to fix one: soft-404 pages answer
  `200` with HTML for every path, so the leak check now validates content type and magic bytes before it
  reports anything.
- If you change a dimension's points, say what the total becomes and why the new weighting is better.

## Good first contributions

1. **More dimensions, honestly scored** — colour contrast, tap-target size, form labels, reading order.
   Each needs a rule and, ideally, a threshold that comes from a published standard.
2. **False-positive catalogue** — hosts that answer `200` for anything, CDNs that strip headers, sites
   that serve a different page to a Python user-agent.
3. **Non-English markets** — the rubric assumes English-language markup conventions. A Japanese or German
   site may be penalised for something that is not a defect. Bring the example.

## How to run

    python3 craft.py example.com
    python3 hygiene.py example.com

No dependencies beyond Python 3 and `dig`.

## Licence

MIT. By contributing you agree to license your contribution the same way.
