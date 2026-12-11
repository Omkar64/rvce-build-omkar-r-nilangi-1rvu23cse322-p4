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

When the AI gave me the list of test addresses, its table said the three error cases return the JSON `{"error": "..."}`. Directly below the table it then said the same three cases show an error page in the browser saying "Bad Request". The two statements disagree, so I checked which one was true.

I opened `http://127.0.0.1:5000/serviceability?pincode=56020&cod_amount=1200`. The status was 400, as expected, but the page was not an error page. It showed `{"error": "pincode must be exactly 6 digits"}`. The other two error cases also showed a JSON error. I then read `validate` and `serviceability` in `app.py`, which return the error as JSON with status 400, so the code was right and only the AI's description was wrong.

The likely cause is the status line. A response for these cases starts with `HTTP/1.1 400 BAD REQUEST`, and the AI seems to have described that as a browser error page without opening the address. The fix was only to my notes: an error case passes when the browser shows the JSON error, not when it shows an error page.

## One bug I hit and how I fixed it

I did not hit a serious bug. All the ordinary cases gave the expected answers. The one defect I found was in the message for an amount above the limit, and it showed up only with amounts that have many decimal places.

The function `as_number` in `app.py` turns a value into a float when it is not a whole number, so that a limit of `5000` is shown as `5000` and not `5000.0`. The reason text used the same function for the amount. A float cannot hold a long decimal exactly. A request for pincode `560020` with `cod_amount=5000.00000000000000001` was refused, which is correct, but the reason read "COD amount 5000.0 exceeds the limit of 5000". That looks like a contradiction. With `cod_amount=123456789012345678.90` the reason showed the amount as "1.2345678901234568e+17".

The fix was small. I added a function `as_text` that writes the exact value as plain text and removes trailing zeros, and the reason now uses it instead of `as_number`. The two requests now give "COD amount 5000.00000000000000001 exceeds the limit of 5000" and "COD amount 123456789012345678.9 exceeds the limit of 5000". `as_number` is still used for `max_cod` in the JSON, which was never wrong. The comparison itself was done on exact decimal values from the start, so only the text was affected, not the answers.



## What I would do with more time

1. Add automated tests. The project has no test file, and I checked the 12 cases in the list one at a time by hand. I would put the same cases in a test file that calls `validate` and `check` directly, so that a change to the code or to the CSV can be re-checked with one command.
2. Confirm my assumptions with the problem setter. Decisions 1 to 5 and 12 are my own reading of the data. The code follows `ASSUMPTIONS.md`, so if the panel expects a different answer for one of them, I would change the document and the code together.
3. Decide on other amount formats. `cod_amount` must be digits with an optional decimal part, so `1500.00` is accepted, while `.5`, `5000.` and `1e3` return HTTP 400. I would decide whether to accept these and record the decision.

