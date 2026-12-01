# Scoring

`scripts/grade.py` is deterministic and uses no judge model.

## Strict pass

A run passes strict only when all of these hold:
- every deliverable exists and parses, with the contract's columns;
- rows match the ground truth on the key column, with none missing, extra or duplicated;
- every value is within its tolerance (absolute, relative, or whichever is larger);
- polygons are in the asked-for CRS and reach the IoU threshold;
- geocodes have the right matched flag and lie within 5 m of an accepted address point;
- ID sets are exact, apart from an excused band of borderline cases.

**Strict pass is the headline number.**

## Closeness

Closeness is the mean of whichever of these components apply: key F1 (row coverage),
numeric 1 − sMAPE over matched values, categorical weighted F1, and spatial agreement (IoU,
or the share of points within distance). It follows the spirit of the paper's QCS, but it
isn't the paper's exact formula.

**Closeness is not on one scale across task types.**
- A table with every value in the wrong units still scores about 0.5, because its keys
  match. A single-value task with the same mistake scores close to 0.
- A polygon in the wrong CRS fails strict but scores 1.0 on IoU after reprojection.

So closeness is reported per task, beside the strict result, never as one average per model.

## Grader self-test

`python scripts/grade.py --selftest` checks that ground truth scores 1.0 against itself. It
also checks that each of these perturbed copies fails strict: a dropped row, a value ×1.1, a
units swap, a 30 m or 500 m shift, and the wrong CRS.

## What the numbers can't say

- Thirteen tasks, each run once, can't rank models. One run can move a count by 1 in 13.
- The tasks are public, so future models may have seen them.
- The numbers can't be compared with GISAgentBench's: the tasks are different and fewer, the
  harnesses are different, and the caps and sampling differ.
