# Assumptions: P4 Pincode Serviceability API

These are the decisions I made on the open points in `p4_pincodes.csv`. The CSV has no row ID column, so "line" below means the line number in the file, with the header on line 1.

## 1. One pincode listed on more than one line

I apply the strictest row. `N` takes precedence over `Y` for both `serviceable` and `cod_allowed`. If more than one valid COD limit remains, I use the lowest one. If any limit is missing, COD is refused.

- Affected: line 27 (`411001,Pune,Y,Y,10000`) and line 28 (`411001,Pune,Y,N,0`).
- Result: pincode `411001` is serviceable and COD is not allowed.

## 2. `cod_allowed=N` with a `max_cod` value

I treat `cod_allowed` as the switch and `max_cod` as only the ceiling that applies when COD is allowed. A pincode with `cod_allowed=N` has no COD at any amount.

- Affected: lines 2 (`560014`, 25000), 4 (`560047`, 10000), 5 (`560082`, 5000), 6 (`560059`, 10000), 7 (`560091`, 25000), 9 (`560108`, 10000), 11 (`560094`, 10000), 13 (`560084`, 25000), 14 (`560035`, 25000), 19 (`560102`, 5000), 22 (`560042`, 10000) and 24 (`560012`, 5000). All are `serviceable=Y` and `cod_allowed=N`.
- Result: these 12 pincodes are serviceable, and COD is refused for every amount.

## 3. Blank `max_cod`

I treat a blank limit as "limit not recorded" and refuse COD for that pincode.

- Affected: line 29 (`411045,Pune,Y,Y,` with nothing after the last comma).
- Result: pincode `411045` is serviceable and COD is not allowed.

## 4. `max_cod=0`

I treat `0` as a limit of zero, not as "unlimited".

- Affected: line 28 (`411001,Pune,Y,N,0`).
- Result: this row on its own would mean no COD for pincode `411001`, which matches decision 1.

## 5. Pincode not serviceable but `cod_allowed=Y`

I check serviceability first. If a pincode is not serviceable, COD is not allowed, whatever the CSV says about COD.

- Affected: line 10 (`560023,Bengaluru,N,Y,25000`) and line 30 (`560999,Bengaluru,N,Y,5000`).
- Result: pincodes `560023` and `560999` are not serviceable and COD is not allowed.

## 6. COD limit boundary

The limit is inclusive: COD is allowed when the amount is less than or equal to `max_cod`.

- Example: line 8 (`560020,Bengaluru,Y,Y,5000`). Amount 5000 is allowed and 5000.01 is refused.

## 7. Pincode not in the CSV

I return HTTP 200 with serviceable false and COD not allowed, and give "pincode not found" as the reason.

- Example: `560034` from the problem statement is not in the CSV.

## 8. Invalid `pincode` parameter

I return HTTP 400 with an error message when `pincode` is missing or is not exactly 6 digits. I handle the pincode as text so that a leading zero is kept.

## 9. Invalid `cod_amount` parameter

I return HTTP 400 with an error message when `cod_amount` is missing, blank, not a number, zero or negative. It must be a number greater than 0. Decimals such as `1200.50` are accepted.

## 10. Reason in the response

The response carries one reason, taken from the first check that fails. The checks run in this order: pincode found, pincode serviceable, COD allowed at the pincode, COD limit recorded, amount within the limit. The reason is `null` when every check passes.

- Example: for line 10 (`560023`) and line 30 (`560999`) the reason is only that the pincode is not serviceable.

## 11. Value types in the response

`serviceable` and `cod_allowed` are JSON `true` or `false`, not `Y` or `N`. `pincode` is returned as a string. A validation error has an `error` field and HTTP 400, so it cannot be mistaken for an answer.

## 12. `max_cod` in the response

I return `max_cod` whenever the pincode has COD enabled in the CSV and a numeric limit is recorded, even when the requested amount is above that limit. I return `null` when COD is disabled or the limit is missing.

- Amount above limit: line 8 (`560020`, limit 5000). An amount of 5001 returns `max_cod` 5000 and COD not allowed.
- COD disabled: line 2 (`560014`) returns `null`.
- Limit missing: line 29 (`411045`) returns `null`.
- COD enabled but not serviceable: line 10 (`560023`) returns 25000 and line 30 (`560999`) returns 5000, with COD not allowed.
