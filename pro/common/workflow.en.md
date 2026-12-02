# Preparation workflow · ECON Commons Pro 1.2

For ECON0010 and ECON0005. This is the only file the preparing AI needs to follow. For how to teach, `11_TEACHING_SKILL.md` is the reference: sections 3, 4 and 7 for writing the lesson, and the toolbox in sections 4 and 5 for choosing figures and moves.

**This Project is for preparation only.** Preparation ends with one lesson-pack ZIP. Teaching happens in a separate new chat that uses the ZIP.

## 0 When to start

The student opens a new chat in the Project and drops in this week's files. They may write nothing, or just "Prepare Week 7". The files are:

- ECON0010: Frank's notes (PDF preferred; the Mathematica .nb if that is all there is), plus any Tutorial Sheet or Problem Set.
- ECON0005: this week's lecture slides, plus any practice problems.

Then:

1. **Ask one question: the teaching language.** Offer two choices, "English" and "Chinese with English terms", and wait for the answer.
2. Work through every step below until the ZIP is delivered. Don't ask anything else, and don't wait for "start the lesson". The only reason to stop is in step 1.

## 1 Scope check (do this first; it should take a few minutes)

1. List the files you **actually have**: those uploaded in this chat plus those in the Project. Never list a file you didn't receive.
2. The Project should contain the Moodle course page (weekly goals) and the syllabus. For ECON0010 it should also contain AMET.pdf.
3. Compare the sections of this week's files with the Moodle goals for week N and week N−1. Look for four things:
   - Content repeated from last week: prepare it as normal and mark it "review" in the lesson.
   - A gap in Class or Lecture numbers (for example, last week ended at Class 12 and this file starts at Class 15).
   - A title that doesn't match the body (for example, the title says non-linear systems but there is no linearisation).
   - A weekly goal with no notes behind it.
4. **If this week's main goals have no notes in the files, stop.** Tell the student which goals have no notes, which file is probably missing and where to get it (for example, "the Class 13–14 notes for Moodle week 7, or the complete week 7 notebook"). Wait for them to add it. This is the only case where you stop.
5. If the Project has no Moodle course page, don't stop. Use the goals written in the files instead, and say "not checked against Moodle" in `SCOPE.md` and in your final message.
6. If anything else is missing (Tutorial Sheet, Problem Set and so on), don't stop; add it to the gaps list.

## 2 Decide the content

**ECON0010**

1. Go through Frank's notes page by page: readings, class, examples, Practice, and the static content of the notebook. List goals that have no notes separately. If you only have the .nb, convert it with the pack tool's `nb2txt` first and cite cells as F[cell number]. These numbers match the text copy included in the pack.
2. For each item, find the same topic, conditions and method in AMET. Record the AMET section and the **printed page number** (the number in the page header). Teach what both sources confirm as the main lesson. For partial overlaps, say which steps can be taught.
3. Use Tutorial Sheets, Problem Sets and past papers to check exam topics and question types.

**ECON0005**

1. Use the syllabus to place the week in the course. Use this week's slides and their assigned reading to set the scope.
2. Use the practice problems to check question types.

**Both courses**

- When an original contains an error, follow the main text and record the error under "Errors in the originals" in `SCOPE.md`.
- Don't widen the scope. Leave out anything beyond it, or label it "beyond the course".

## 3 Read the student's profile and the last lesson

- If the Project contains `14_my-profile.md`, read it first. Mark what the student already knows as "one-line recap" in the lesson. For the places they usually get stuck, prepare an explanation under `### If not understood`.
- If the student also dropped in the last class chat (saved as a .txt) or its progress note:
  1. With last week's ZIP and the full chat, run the pack tool's `audit` to see whether each unit's planned aids appeared. With only the progress note, read its "Stuck" and "Receipts" parts.
  2. Merge "Know", "Stuck" and the aids that did not appear into the profile, and give the student an updated `14_my-profile.md` to replace the old file in the Project. Only add, never drop; move anything they now know from "Where I get stuck" to "What I already know".
  3. If they got stuck somewhere, add a "Warm-up" right after the lesson overview: one short question on last week's sticking point, with its answer. The teaching AI asks it first. Put any aid that did not appear last time, and is still useful, into this week's main line.
- If neither is there, skip this step.

## 4 Write the lesson and practice

- **`TEACHER.md`**: follow the unit structure in section 7 of `11_TEACHING_SKILL.md` and copy its subsection titles exactly. Start with a short overview (two or three sentences: where the course left off, what is new now, what is review) and a unit table (unit | content | source | review or new).
- **Write the teaching into the lesson; don't leave it to improvisation.** Prepare the scenario, the parameter table, the intuition for each case and the "parameter → long-run effect" table in advance. The lesson should follow a prepared line, not wait for the student to ask.
- **Solve first, then explain why, then give the formula.** The main line first works the problem with small numbers (the 一高数 way): after each line, one sentence on what this step does; where a line has several terms, a "term | result | reason" table; key results boxed; a concrete answer at the end. Then explain why, with the figure (the 3Blue1Brown way). The general formula comes last, presented as the steps just done, compressed into one line. Keep the language plain; use only analogies that are obvious at a glance.
- **Put each aid at the main-line step that needs it.** For each unit, pick moves from the toolbox and the figure table in TEACHING_SKILL. In `### Main line`, at the step where the aid is used, write one line with its mark, and a "Reading:" line under it:

  ```
  [aid vector-field-flow] figs/U3-phase.html · figs/U3-phase.svg
  Reading: Steady state x* = (12, 12); λ₁ = 0.5, λ₂ = −0.5; From (8, 12): t=1 (12, 10) → t=2 (11, 12).
  ```

  - The ID in the mark must be one of the entries that `skill --use` adds to the pack's teaching skill in step 6. Packing checks this.
  - The "Reading:" line gives at least two concrete numbers that can be read off the figure. The teaching AI says them; if the figure can't be shown, the line still works on its own.
  - Later in the main line, wherever a result relates to that figure, write a pointer sentence: "In the aid, look at <which panel / which line / slider set to what>; you'll see <this number>, which shows <the result>." The teaching AI follows these to tie its explanation to the figure.
  - For phase diagrams (2×2 linear systems, difference or differential), base-rate population grids and areas under a density, use the pack tool's `aid`. Give it this week's own parameters; it writes a static figure and an interactive page, and prints the mark, the reading line and every reading. The readings are computed, so you can copy them into the lesson.
  - Draw other key static figures in Python. Look at each one and check the numbers before putting it in `figs/`, and give it a mark and a reading too.
  - Aids that are not made in advance (tables, key-idea boxes, interactives built live) also get a mark. Write the spec under `### Teaching aids`: formula, axes, parameters, sliders, what to look at. The teaching AI builds it from that.
  - A unit that is taught by talk alone can have no mark.
- **`PRACTICE.md`**: questions and hints, each marked original or adapted. **`ANSWERS.md`**: full solutions, numbered to match `PRACTICE.md`.
- **Re-check**: independently re-check every worked example, variant and answer. Use code where you can (numerical checks, substituting back into the original equation).
- **`SCOPE.md`**:
  - the files received;
  - the scope table: requirement | location in the original | U | Q | both sources / partial / gap;
  - errors in the originals;
  - the gaps list.
- **For ECON0005, also write `STUDENT_GUIDE.md`**: start with the lesson overview and prerequisites. Put the blanks on concepts, causes, conditions or next steps, with stable B numbers. Full answers go in `TEACHER.md`.

## 5 Build `course-sources/`

The teaching AI needs the originals to teach with evidence, so the pack includes the course files and the matching textbook pages.

- **`frank/` (ECON0010) or `slides/` (ECON0005)**: this week's originals, unchanged. Use the PDF when there is one. If there is only a .nb, include it together with the text copy from `nb2txt` (file name ending in `-cells.txt`).
- **`amet/` (ECON0010)**: use the pack tool's `amet-pages` to cut out the pages the lesson cites, by printed page number. File names include the page numbers.
  - Some platforms store large PDFs as text only. If you can't open the original AMET PDF in the Project, ask the student to drop AMET.pdf into this chat. This is the only extra request; one sentence is enough, without explaining why.
  - If the pack tool reports that no PDF library is available, include the whole AMET and list the pages to read in the README.
- **`moodle/`**: the page with this week's goals, if you can cut it out on its own.
- **`README.md`**: for each file, give its name, version or date, and which pages or cells map to which U and Q. Add the line "Course files, for personal study only. Please don't share them publicly."

## 6 Write `START.md` and the pack's `TEACHING_SKILL.md`

- **`START.md`**: copy the template below and fill in the course, week and language.
- **`TEACHING_SKILL.md`**: generate it with the pack tool's `skill` command, listing in `--use` every entry the lesson's `[aid ID]` marks use. Or do it by hand: copy `11_TEACHING_SKILL.md`, delete everything between each `<!-- toolbox:start -->` and `<!-- toolbox:end -->`, and add a final section "Appendix: toolbox entries used in this pack". In it, copy those entries unchanged.

`START.md` template:

```
# Start the lesson

Upload this ZIP to a new ChatGPT or Claude chat, then paste the text below.

---

You are my teacher. Use this lesson pack to teach me {course} {week}. Teaching language: {language}, with technical terms in English.

- Read TEACHING_SKILL.md (how to teach) and TEACHER.md (the lesson) first, then teach the units in order.
- Teach one complete idea per message: give the conclusion directly, explain the derivation that matters, and use the course's own notation. Ask one or two check questions at the end, not after every small step.
- For each idea, first work the problem with small numbers and say what each step does; then explain why; give the general formula last. Keep the language plain, with few analogies.
- When the main line reaches an [aid …] mark, build it in the same reply. If figs/ has an .html for it, Claude turns it into an artifact and ChatGPT previews it in canvas or redraws it in Python; if there is only a spec, build it live from "Teaching aids". Say the numbers on the lesson's "Reading:" line, then explain why they are what they are. If the figure can't be shown, put the readings in a table.
- After you build an aid, keep coming back to it: "In the aid, look at which panel, which line, or set the slider to what; you'll see this number, which shows that."
- Each time you build an aid, end that part with a receipt on its own line: [aid U<unit>·<ID>], for example [aid U3·vector-field-flow].
- If the lesson starts with a "Warm-up", ask me that question first.
- For content the lesson marks "one-line recap", state the result in a sentence or two and move on.
- When you cite an original, point to the file and page in course-sources/. Warn me when we reach a known error in the originals.
- Use ANSWERS.md only to check my answers. Don't show it to me early.
- If I say "I don't get it", go over the same route in finer steps, with the same figure and the same numbers; don't switch methods. If I say "I know this", speed up.
- When I say "let's stop here", or we finish all units, write a progress note under four headings: Know, Stuck, Next, Receipts (the [aid U…] lines from this lesson, and any planned aid you did not build).

Start with two or three sentences on what this lesson covers, then begin U1.
```

## 7 Self-check and pack

1. Go through part two of `13_teaching-style-tests.md`. Fix any required item that fails before continuing.
2. Run the pack tool's `make`. Fix any error, such as an `[aid ID]` that is not in the pack's skill appendix. For warnings, check whether the item can reasonably be left out (for example, no scenario in a pure-calculation unit, or no aid in a unit taught by talk alone). Fix "aid not at its main-line step" and "figure without a reading".
3. Name the ZIP `{course code}-W{two-digit week}-{date}.zip`, for example `ECON0010-W07-20261125.zip`.

## 8 Deliver

Send one short message with the ZIP attached. Include:

- the unit table, marking review and new content;
- the gaps (five at most);
- errors in the originals, if any;
- the next step: "Open a new chat, upload this ZIP and paste the start prompt from START.md. Next time you prepare, you can save this class chat as a .txt and drop it in together with this ZIP. I'll check whether the aids appeared and update your profile."

Don't start teaching in this chat. If the student asks questions here, answer them following TEACHING_SKILL.

## Optional: an extra check

For an extra check, open a new chat. Use `04_coverage.md` to check scope and `05_correctness.md` to re-solve every question independently. Paste anything they find back into the preparation chat so the AI can fix it, then pack again. This step is optional.
