# Adding a task from a project

For the agent that turns a piece of real project work into a test task. The user decides whether a task is added;
your part is to pick well and to say which ability it tests.

## 1. Pick

A piece of work is a good task when all of these hold:

- **It is the user's kind of work**, and its area has few tasks (`README.md`, Ability areas).
- **It stands alone.** A stranger can do it from `TASK.md` and a few input files, without the project, the network, an
  account or special hardware, in about 5 to 30 minutes of model time.
- **Good and bad work can be told apart.** Best: a check a script can run. Otherwise: facts a good answer must
  contain, or known problems it must find.
- **It is hard enough.** Something went wrong the first time, a review found real bugs, or two models did it
  differently. Work every model gets right on the first try measures only cost.

Not suitable: anything whose right answer changes with time (news, prices, current versions), or that rests on the
user's taste alone.

## 2. Name the area

One main area from `areas.json`: the ability that decides whether the result is good, not the file type. A plotting
script whose difficulty is the statistics is `data-analysis`, not `spec-code`. Put a second ability in `also`. When
nothing fits, propose a new area to the user instead of forcing one.

## 3. Propose

Two or three lines to the user: what the task is, its area and why, how it will be checked, and whether it is
public or private. Build it after a yes. A request to add a particular piece of work is that yes.

**Private unless clearly not.** Code, data, names or methods of a project go in the private folder
(`README.md`, Private tasks and answers). Data about people, credentials and unpublished research data go in
neither: make synthetic data with the same difficulty. Rewriting a task with neutral names and made-up data can make it public;
the user confirms that.

## 4. Build

1. Copy `tasks/_template/` to `tasks/<short-name>/` (in the private folder for a private task) and fill it in.
2. `TASK.md` states every rule the work is held to. In `open-build` and `design` tasks the open decisions stay open:
   write in `CRITERIA.md` which ones there are and what a good choice considers.
3. The check, by kind of work:

   | Area | Check |
   |---|---|
   | `spec-code`, `hard-code` | `hidden_check.py` with the tricky cases, answers written from `TASK.md`, not copied from the code; `reference.py` |
   | `existing-code` | `input/` holds a cut-down project; `hidden_check.py` tests the change and that nothing else broke. `impl` is the main file changed |
   | `review` | `input/` holds the draft; the deliverable is `REVIEW.md`; `CRITERIA.md` lists the known problems, each reproduced |
   | `data-analysis` | Data with known traps in `input/`; `hidden_check.py` compares the numbers, `CRITERIA.md` the conclusions |
   | `ui` | One self-contained HTML file; `CRITERIA.md` says what must work and at which window sizes |
   | `writing`, `design` | `CRITERIA.md`: facts and traps the text must handle, reader, length |

4. Do not take the project's own solution as right without checking it. Look for what `TASK.md` leaves open: two
   honest readings with different results make a bad task.
5. `python check_tasks.py <short-name>` must pass. It runs the reference through the hidden check.
6. Try it once with a cheap model. When it misreads the task, mend `TASK.md`. When everything passes and
   the judges would see no difference, make it harder or drop it.
7. Add the task to the table in `README.md` (public) and commit, with the area in the message.

A task that has results is not changed any more: a changed task is a new one, under a new name.
