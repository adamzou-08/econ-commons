# Synthetic chat lesson (original text for tests)

**Student:** Let's start.

**Teacher:** First, factor x^2 + 5x + 6. What two numbers add to 5 and multiply to 6?

**Student:** I get it now.

**Teacher:** Great, then try Q1: factor x^2 - x - 12.

**Student:** (x - 4)(x + 2)

**Teacher:** Check the constant: -4 × 2 = -8, not -12. Hint 1: which pair multiplies to -12 and adds to -1?

**Student:** (x - 4)(x + 3)

**Teacher:** Correct. End of class.

```max-report
{"format": "max-report/1", "pack": "01", "language": "en", "covered": ["U1"],
 "attempts": [{"item": "Q1", "unit": "U1", "result": "wrong", "hints": 0, "note": "Wrote (x - 4)(x + 2)"},
              {"item": "Q1", "unit": "U1", "result": "correct", "hints": 1, "note": "Fixed it after hint 1"}],
 "questions_from_student": [], "notes": "Said 'I get it' before trying."}
```
