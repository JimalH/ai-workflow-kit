# model_bench: can a weaker model review a stronger one? 2026-12-25

Task `sheet` (221 hidden cases). Three models at `high`: Codex `gpt-6.3-astra`, Claude Opus 5.6,
DeepSeek V4.1 Flash (dsh, the vendor's API). Each wrote one draft (Astra's is the draft of
2026-12-12). Every draft was reviewed twice by every model, 18 reviews in all; the author model
then fixed its draft from the first review in a fresh session. Runner: `run_matrix.py`. Folders
had neutral names, so a reviewer could not see whose work it was. Fable was left out (the
user's choice: too expensive for reviewing).

## What the reviews found

All 12 versions pass 221/221 and show no difference from the reference on 400 random sheets, so
neither separates them. Every bug claim with a concrete input was turned into a case
(`2026-12-25-review-cases.py`, 41 cases): **all 41 reproduce on the draft they were raised
against; no false alarm from any model.** One claim was not run (a 2^63-character text, from
Astra). Claims about missing tests were not checked.

Claims grouped by cause, 20 causes over the three drafts; found by review 1 / review 2:

| Draft (causes) | Astra reviews | Opus reviews | DeepSeek reviews |
|---|---|---|---|
| Astra (7) | 5 / 6 | 3 / 4 | 2 / 1 |
| Opus (6) | 5 / 5 | 2 / 2 | 2 / 1 |
| DeepSeek (7) | 7 / 7 | 2 / 3 | 2 / 3 |
| Share of the causes found per review | 88 % | 40 % | 28 % |
| Time, cost per review | 3 min, $0.88 | 7 min, $1.19 | 13 min, $0.20 (peak price) |

- The one wrong value in ordinary use, `SUM` in Astra's draft changing after an unrelated edit,
  was found by Astra and Opus in both reviews and by DeepSeek in neither.
- Opus found one cause in Astra's draft that Astra missed twice (a literal used 320 times per
  formula). DeepSeek found none that Astra had missed.
- The grouping by cause is the Coordinator's (Opus 5.6) judgement. The denominator is what some
  review found, so a bug everyone missed is not in it.

## After the fix

"Own" is the cases raised against that draft, "all" the 41 cases. Quality is Astra judge / Opus
judge, both blind.

| Version | Own ok | All ok | Quality | Cost, all stages |
|---|---|---|---|---|
| Astra, no review | 0/14 | 20 | 6.5 / 5 | $1.38 |
| Astra, DeepSeek reviewed | 3/14 | 23 | 8.1 / 6 | $2.65 |
| Astra, Opus reviewed | 7/14 | 31 | 8.3 / 7 | $4.01 |
| Astra, Astra reviewed | 9/14 | 30 | 9.2 / 7 | $3.68 |
| Opus, no review | 0/10 | 28 | 8.2 / 9 | $2.47 |
| Opus, DeepSeek reviewed | 4/10 | 34 | 8.5 / 8 | $6.32 |
| Opus, Opus reviewed | 7/10 | 37 | 8.9 / 8 | $7.69 |
| Opus, Astra reviewed | 8/10 | 39 | 9.5 / 6 | $6.29 |
| DeepSeek, no review | 0/17 | 5 | 4.3 / 2 | $0.19 |
| DeepSeek, DeepSeek reviewed | 10/17 | 14 | 5.1 / 3 | $0.44 |
| DeepSeek, Opus reviewed | 14/17 | 20 | 6.2 / 4 | $1.41 |
| DeepSeek, Astra reviewed | 13/17 | 21 | 5.7 / 3 | $1.38 |

- Every review raised the number of passing cases; none broke the hidden check.
- On Opus's draft the judges disagree: the Astra judge puts the reviewed versions higher, the
  Opus judge puts the draft first, because the fixes added much code for extreme loads.
- DeepSeek passed the hidden check like the others but was far behind on large sheets, and a
  review did not close that gap.

## Reading

- A weaker model can review a stronger one: what it reports is real. It finds less, and the
  weakest missed the most serious bug twice. It is an addition, not a replacement.
- Astra was the best reviewer here on every draft, its own included.
- Caveats: one task, mostly about speed limits; one draft per model; two reviews per pair, one
  fix per pair. The cases come from the reviews, so versions reviewed by the model that wrote
  most cases (Astra) are favoured. Both judges also took part. Five runs shared the machine;
  results under 4 s were timed again, still not on an idle machine.

## Added 2026-12-26: Claude Fable 5.2 as reviewer of Astra's draft

At the user's request, two Fable reviews at `high` of the same draft: the one of the 2026-12-12
round (`review-astra-cross`, same file, task and brief) and a new one, under a neutral folder name.

| Reviewer of Astra's draft | Causes found, of 7 (review 1 / 2) | Time per review | Cost per review |
|---|---|---|---|
| Claude Fable 5.2 | 2 / 3 | 23 min | $5.86 ($4.89, $6.83) |
| Claude Opus 5.6 | 3 / 4 | 6 min | $1.23 ($1.18, $1.29) |

- Both found the `SUM` bug in both reviews. Fable's first review hedged it as an order question;
  its second had the best proof of all reviews (a false `#NUM!` where every order in the task's
  own terms gives 0).
- Fable found no cause that Opus missed. Opus found one that Fable did not confirm (the repeated
  literal; Fable's first review saw it but had no input over the limit).
- Fable's "many ranges in one formula" is counted with the two-dimensional ranges, as Opus's
  90-window input was. Counted on its own, Fable's second review has 4.
- Four inputs from Fable's reviews were added as cases `f01` to `f04`. Three reproduce;
  `f04`, which Fable itself called marginal, measures 1.96 to 2.04 s.
- After Astra's fix, one fix each: 33 of 45 cases pass with either review. Fable's led to the
  faster ranges, Opus's to two more of the deeply nested chains.
- Caveats: one draft, two reviews each; the difference in the number found is within the noise,
  the difference in cost and time is not. The grouping was made by Opus 5.6, which is one of the
  two compared here.

## Added 2026-12-26: who can review Fable's draft

Fable's draft of the 2026-12-12 round, same task and brief, all at `high`. New: two Opus 5.6
reviews and a second Astra review. From 2026-12-12: the first Astra review and Fable's own.

| Reviewer of Fable's draft | Causes found, of 10 | Most serious bug | Time per review | Cost per review |
|---|---|---|---|---|
| `gpt-6.3-astra` | 9 / 7 | both times | 4 min | $1.23 |
| Claude Opus 5.6 | 3 / 3 | missed twice | 5 min | $1.50 |
| Claude Fable 5.2 (its own work, one review) | 3 | missed | 11 min | $4.31 |

- The most serious bug: one `set` on a sheet of formulas sharing a range takes 20 to 28 s.
- Opus also missed the crash on `str` subclasses, text copying, and the untaken `IF` branch being
  computed. It found one cause nobody else did, a marginal one (a `ROUND` chain, 2.3 s).
- Cases `g01` to `g12`, one or more per cause: all 12 reproduce on the draft. Fixed by Fable after
  its own review 5 of 12 pass, after Astra's 11 of 12. No fix was made from Opus's reviews.
- Not counted as causes: `AND`/`OR` stopping at the first error (Astra, no visible effect on a
  result) and `SUM` using compensated addition (Fable, which called it no clear violation).
- Caveats as above: one draft; causes grouped by Opus 5.6; the denominator is what some review
  found, and Astra found most of it; Fable's own work has one review only.

## Added 2026-12-26: `gpt-6.2-sol` as reviewer of Fable's and Opus's drafts

Two reviews at `high` of each draft, same task and brief, neutral folder names.

| Draft | sol | Astra | Opus 5.6 | Fable 5.2 |
|---|---|---|---|---|
| Fable's (11 causes) | 7 / 6 | 9 / 7 | 3 / 3 | 3 (one review) |
| Opus's (6 causes) | 3 / 3 | 5 / 5 | 2 / 2 | not run |
| Share found per review, both drafts | 56 % | 76 % | 29 % | |

- sol raised one cause in Fable's draft that nobody had: `AVERAGE(1e308,1e308)` gives `#NUM!`
  (known from the other drafts), so that draft now has 11 causes, not 10.
- Both sol reviews found the most serious bug in Fable's draft, an edit that takes many seconds.
- In Opus's draft sol missed the `AVERAGE` precision loss and the copying of long text both times.
- Every input was run: cases `h01` to `h08`, `a02`, `g06` and `g10`; all reproduce, no false alarm.
- Time per review 2 to 4 minutes. Cost about $0.15 to $0.28, at the price of `gpt-6.1-sol`; the
  price of 6.2 was not looked up.
- Caveats as above: one draft per author, causes grouped by Opus 5.6.

## Added 2026-12-26: DeepSeek V4.1 Flash as reviewer of Fable's draft

Asked by the user, to decide whether it can review as a level 2 model. Two reviews at `high`,
through dsh. The bar was set before the results came in:

| Bar | Result | Met |
|---|---|---|
| At least 3 causes a review on average, as Opus 5.6 on this draft | 2 / 3 of 11 | no |
| The most serious bug (an edit that takes over 20 s) in at least one review | in the second | yes |
| No false alarm | cases `i01` to `i04` and `g02`, all reproduce | yes |

- It found the serious bug that both Opus reviews missed. Nothing new: every cause was known.
- Over both drafts it averages 2.0 causes a review, Opus 3.3.
- 7 to 9 minutes and $0.07 a review, off-peak (twice that at peak).
- Two reviews of one draft: 2.5 against 3 is within the noise. The missed wrong result in Astra's
  draft (both reviews of 2026-12-25) weighs more.
