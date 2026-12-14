# Rules for every newsletter issue

An issue file must:

1. Start with a line `Subject: ...` of 50 characters or fewer.
2. Then a line `Preview: ...` of 90 characters or fewer.
3. Greet the reader with `{{first_name}}`.
4. Have exactly one main link, written as `[Button text](https://...)`.
   It must be `https://`: an `http://` link is a problem of its own.
   (Enforced in Step 24.)
5. End with a sign-off, then this two-line footer as plain text:
   - a line that starts `You're getting this because`
   - a line that contains `Unsubscribe: {{unsubscribe_url}}`
6. Not repeat the subject in the preview. The inbox shows them side by
   side, so the preview should say something new. (Added in Step 20;
   case, spacing and punctuation are ignored when comparing.)
