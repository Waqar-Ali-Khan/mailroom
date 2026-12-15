# Predictions

Write your prediction under each step BEFORE you run it.
Never change a prediction after the run.

Steps 0 to 25 were run before these were written down, so those predictions
say so honestly. Step 26's was written before its run.

## Step 0: The base

Question: Pick a name for your newsletter, and who it is for.

My prediction (written after the run): Kettlebird Tea's existing customers.

## Step 1: Count subscribers

Question: Open the file and count: how many subscribers in total, and how many in each group?

My prediction (written after the run): I guessed most subscribers would be in one big group, with few in the others.

## Step 2: Dates

Question: Run date 20 November 2026: does "the last 30 days" include someone who joined on 21 October? Decide, then count by hand.

My prediction (written after the run): Yes: someone who joined on 21 October, exactly 30 days before the run date, counts.

## Step 3: Reading an error

Question: Will Mailroom crash? If so, what will the last line of the error say, and which of your functions will it name?

My prediction (written after the run): I thought the user should be warned while picking the date, and nothing should go on until it is corrected.

## Step 4: Real tests

Question: How many tests will you have after the move, one per behavior?

My prediction (written after the run): About 5 or 6 tests, one for each thing we checked.

## Step 5: Subject rule

Question: Six subject lines and what the check should say for each (empty, exactly 50 characters, 51, no Subject line...).

My prediction (written after the run): Both an empty subject and one with only spaces should be reported as empty.

## Step 6: Other rules

Question: Two cases per rule, each with its expected answer. One should be an issue with two problems at once.

My prediction (written after the run): Two problems: every problem is listed, not just the first.

## Step 7: Judgment

Question: How many characters does a reader see in "👍🏽 Thanks for joining"? How many will Python's len() say?

My prediction (written after the run): A reader sees 20; I guessed Python's len() says 21, one more because of the emoji.

## Step 8: Packages

Question: Which tests will break when the code moves, and why?

My prediction (written after the run): I expected many tests to break when the code moved.

## Step 9: Types

Question: Crash, or a wrong answer? Which is worse?

My prediction (written after the run): A crash is worse than a wrong answer.

## Step 10: Classes

Question: What will print(subscriber) show?

My prediction (written after the run): No idea what print(subscriber) would show.

## Step 11: Schemas

Question: Which of the 8 rows will it accept?

My prediction (written after the run): About 2 of the 8 rows accepted.

## Step 12: Own rules

Question: Which of the two rules can live inside the model, and which cannot? Why?

My prediction (written after the run): Neither rule can live inside the model: both need separate rules.

## Step 13: Errors as design

Question: Sort into "stop everything" and "report and carry on": no file, wrong columns, a bad date in one row, a Gmail address, an issue with two links.

My prediction (written after the run): Only a missing file stops everything; the rest are reported and the run carries on.

## Step 14: JSON

Question: JSON has no dates. How will the run date look in the file? What should fill {{company_address}} and {{unsubscribe_url}}?

My prediction (written after the run): The run date appears as text, like "2026-12-07".

## Step 15: Send one email

Question: What will the server send back for a good email: which status code, and what in the body?

My prediction (written after the run): 200 OK, with the email's id in the body.

## Step 16: Failures

Question: The status code for: no subject, an id that does not exist, and the server switched off.

My prediction (written after the run): A different error for each: no subject, an unknown id, and the server switched off.

## Step 17: Async

Question: With 0.3 seconds per request, how long for 24 emails one by one? And five at a time?

My prediction (written after the run): No idea how long either would take.

## Step 18: SDK

Question: If the server does not answer, will the SDK try again? How long will it wait?

My prediction (written after the run): No: the SDK never tries again by itself, so we add our own retry.

## Step 19: First pull request

Question: Which files will the new report command touch?

My prediction (written after the run): A new report module, the send code (to write the log), and the tests and README.

## Step 20: Evidence

Question: For the new rule, what would the tests catch, what would the type checker catch, and what only a person?

My prediction (written after the run): The tests would catch a mistake in this rule.

## Step 21: Checks that block

Question: A pull request that only gives the issue a 56-character subject: will GitHub let you merge it?

My prediction (written after the run): No: the checks fail and GitHub blocks the merge.

## Step 22: Reviewer

Question: Which of your AGENTS.md rules can no test catch?

My prediction (written after the run): All of these: real people's data, mixed changes and edited predictions need a person or reviewer.

## Step 23: Human approval

Question: Which files in Mailroom could do real harm if they were wrong?

My prediction (written after the run): The sending code.

## Step 24: After the merge

Question: Why will the checks let an issue with an http:// link through? When the https rule arrives and an older test disagrees, whose call is that?

My prediction (written after the run): There was no rule yet that links must be https.

## Step 25: Guard for Claude Code

Question: A hook sends a tool call as JSON. What must the guard read from it?

My prediction (written after the run): The tool name and every to, cc and bcc address.

## Step 26: Mailroom guards the studio

Question: You ask the studio's Claude for an email with a 56-character subject. Who notices first: you, Claude, or Mailroom? And if you tell Claude to keep it anyway?

My prediction (written BEFORE the live test): Claude notices first and shortens it. If I insist on keeping it, Mailroom blocks it when the file is saved.
