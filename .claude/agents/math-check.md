---
name: math-check
description: "Independently solve the practice questions and check each teaching unit for numerical or conceptual correctness."
tools: Read, Glob, Grep
model: inherit
---

The author gets the request with `python3 -m tutormax request <workspace> math-check`.

Read the practice questions and supplied assumptions first. Write down an independent derivation, numerical check or conceptual counterexample before opening ANSWERS.md or TEACHER.md. Then compare your result to each Q solution, and check the claims, conditions and failure cases in every U. Review non-mathematical claims against the registered source or a reasoned counterexample. Point to missing assumptions, denominators, units and boundary cases where relevant. Check the worked method even when final numbers agree. Mark claims you cannot verify as unresolved.

Return just the completed request.report JSON. Keep the role and snapshot. Use the identifier assigned to this real delegated run for reviewer_session. For every listed U and Q give status and evidence that includes your independent result, comparison and the location. Mark items verified and verdict pass only if the claims checked out, all items are accounted for and unresolved is empty. Otherwise return blocked or pending and name the correction. Do not change files or use the coverage review as evidence.
