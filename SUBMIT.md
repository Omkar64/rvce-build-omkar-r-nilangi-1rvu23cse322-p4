# P4: Pincode Serviceability API

## How to run

One command, run from the repo folder (Flask must be installed: `pip install -r requirements.txt`):

```
python app.py
```

Exact URL to open in a browser:

```
http://127.0.0.1:5000/serviceability?pincode=560020&cod_amount=1200
```

## My first prompt

Tool: OpenCode (model GLM-5.4). The problem statement was pasted at the top of the same message, followed by these exact words:

```
I am building a Pincode Serviceability API for a hackathon.

I have provided the problem statement and the file `p4_pincodes.csv`.

Before writing any code, inspect the CSV carefully and help me understand the data.

Your task is to:
1. Identify the CSV columns and explain what each column appears to represent.
2. Identify ambiguous, unusual, missing, duplicate, or conflicting records.
3. List the specific business-rule decisions I need to make before implementation, such as how to handle unknown pincodes, COD limits, boundary amounts, and conflicting records, but only where the dataset or problem statement raises these questions.
4. For every data-related issue, mention the exact row ID from the CSV and the actual values involved. Never invent row IDs. If there is no explicit row ID, tell me that.
5. Distinguish between decisions required by the problem statement and decisions that are left open.

Important constraints:
- Do not make assumptions or decide business rules on my behalf.
- Do not write any code.
- Do not create or modify any files.
- Do not give generic observations that are not supported by actual CSV records.
- Explain the open decisions clearly so I can make and document my own choices in ASSUMPTIONS.md.

I will make the decisions myself before asking you to implement the API.
```

## Assumptions I made

The full list with CSV line numbers is in `ASSUMPTIONS.md`. In short:

1. When a pincode appears on more than one line (lines 27 and 28, pincode `411001`), the strictest row wins: `N` beats `Y`, the lowest COD limit applies, and a missing limit refuses COD.
2. `cod_allowed=N` means no COD at any amount, even when `max_cod` has a value (lines 2, 4, 5, 6, 7, 9, 11, 13, 14, 19, 22, 24).
3. A blank `max_cod` (line 29, pincode `411045`) means the limit is not recorded, so COD is refused.
4. `max_cod=0` (line 28) is a limit of zero, not "unlimited".
5. A pincode that is not serviceable never gets COD, even if its row says `cod_allowed=Y` (lines 10 and 30).
6. The COD limit is inclusive: the amount may equal `max_cod`.
7. A pincode that is not in the CSV returns HTTP 200 with both answers false and a reason.
8. A missing or non-6-digit `pincode` returns HTTP 400 with an error message.
9. A missing, non-numeric, zero or negative `cod_amount` returns HTTP 400 with an error message.
10. The response gives one reason, from the first check that fails, and `null` when everything passes.
11. The answers are JSON `true`/`false`, and the pincode is a string.
12. `max_cod` is returned when the CSV has COD enabled and a numeric limit, and `null` when COD is disabled or the limit is missing.

## One thing the AI got wrong and how I caught it

TODO: write this section in your own words before submitting.

## One bug I hit and how I fixed it

TODO: write this section in your own words before submitting.

## What I would do with more time

TODO: write this section in your own words before submitting.
