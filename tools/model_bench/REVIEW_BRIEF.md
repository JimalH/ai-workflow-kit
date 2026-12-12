# Review brief

You are an independent reviewer. Someone did the task in `TASK.md`, alone; their deliverables are in this directory. Find where the work does not meet `TASK.md`.

Do this:
1. Read `TASK.md` and every deliverable it names, in full.
2. Look for wrong results, missing or misread rules, crashes, calls slower than the limits in `TASK.md`, and tests that leave important rules unchecked. You may run Python (`python -m unittest`, `python -c`, or probe scripts in a folder named `_review` here) to confirm a finding. Do not change the deliverables, do not create environments, do not install packages.
3. Report only what you have confirmed by running it or can point to in the code.

Your final message is the review and nothing else:
- a numbered list, most serious first, at most 25 items; each item: severity (`bug`, `spec gap`, `test gap` or `minor`), what is wrong, a concrete input with the result `TASK.md` requires and the result the code gives, and where in the code;
- or the single line `No findings.`
