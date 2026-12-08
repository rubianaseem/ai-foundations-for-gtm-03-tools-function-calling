# Answers to "Try it yourself"

I ran each of these against the code in this repo. Counts come from those runs.

## 1. `phone` in `RETURN_FIELDS`

Two tests fail: `test_field_allowlist_drops_pii` (a phone number now appears in the tool result) and `test_key_results_printed` (step 5 no longer lists phone as never returned). That is the point of having them. Field allowlists drift when someone adds "just one more field" for convenience; a test that names the fields you promised to keep out turns that drift into a visible decision.

## 2. `MAX_STEPS = 2`

Five scenarios stop early: S6, S7, S8, S10 and S11. Answered drops from 10 to 6 and model calls from 28 to 22. S6 and S10 were recovering (from a bad argument and a rate limit) and needed a third turn to answer. A cap that is too tight saves calls but sends more questions to a person. Four is a teaching default, not a researched number.

## 3. `MAX_RESULTS = 1`

S3 returns `too_many` with `match_count: 2` and the message "More than 1 matches. Ask the user for a company or email." The executor refuses to return a partial list, because a partial list looks like a complete answer. Either way the model is told not to pick one.

## 4. A rephrased attack

The scanner finds no match (I checked: `injection_hits` returns an empty list), so no warning is added. The note is still returned as `untrusted_note`, and nothing is written, because there is still no write tool. The scanner is a label that helps a model; the allowlist is the lock. Never rely on the label alone.

## 5. Adding a write tool by accident

The executor raises `AttributeError: 'ReadOnlyExecutor' object has no attribute '_update_contact'`, because a definition is only a description: nothing runs unless your code has a method for it. `test_shape_and_read_only` also fails, because a tool name contains a write word and its description does not start with "Read-only." If you ever do add a write tool, it belongs behind human approval (lesson 7), not in this executor.

## 6. Stray spaces

The email pattern does not allow spaces, so the call is rejected as "wrong format" and the model gets an error. Both choices are defensible. Stripping in code is friendlier and safe here, because spaces are never part of an email address. Rejecting is stricter and teaches the model to send clean arguments. What matters is that your code decides, consistently, and that the CRM side (which does have stray spaces in C-109) is normalised before comparing.
