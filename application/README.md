# GitHire

Extract into a fresh folder. On Windows, double-click Start GitHire.bat or run `py application/start.py` in this folder. Use Python 3.11 or 3.12. The launcher installs missing packages on first use. If the browser stays closed, open the local URL printed in the terminal.

## Standalone prototype

The application folder runs on its own. Run `py start.py` inside it. Local accounts and saved work live in application/data/workspace.json. To retain your old local work, close GitHire and copy your old workspace.json into the new application/data folder before starting. Keep a backup. Never share your data folder or keys.

1. Create an account and sign in.
2. Open Opportunities and select Create a role.
3. In Talent explorer, analyze a profile, save the candidate and add them to a role.
4. Use Pipeline & compare for stages, notes, comparisons and reports.
5. In Outreach studio, open AI connection and paste your Gemini key into the password field. Choose Use key and Test connection. A session key clears on sign-out. Choose Generate candidate summary or Generate email draft. Review, edit, save or discard. Each editor has its own saved drafts. Select a saved draft to update or delete it.

For permanent settings, copy application/.env.example to application/.env only if you have no existing file. Keep your existing .env and data folder when updating.

## Connections

GitHub scanning requires internet. For higher limits set GITHUB_TOKEN in application/.env. For Gemini fill AI_API_KEY there, restart, then use AI connection > Test connection. The test makes a small provider request. Generation sends selected public profile and job evidence to the configured provider. For OpenAI change AI_PROVIDER to openai and AI_MODEL to gpt-4.1-mini and use the corresponding key. A failed request saves nothing.



## Interview Studio

Move an application to Interview on Pipeline & compare, then open Interview studio.
Generate a preview using the saved repository evidence, edit the questions and expected
answers, and click Save questions. One editable interview pack is stored per application.
Regenerate replaces only the preview; discard restores the saved pack. Rejected applications
are archived; restore brings back the previous stage along with all work. Permanent deletion
from the archive requires confirmation and removes its associated data. A profile used by
another application is retained.

For OpenRouter, edit application/.env (do not put keys into source code):

```dotenv
AI_PROVIDER=openrouter
AI_API_KEY=your_existing_openrouter_key
AI_MODEL=openrouter/free
AI_INTERVIEW_MODEL=openrouter/free
```

Use any suitable model ID available to your OpenRouter account. AI_INTERVIEW_MODEL is optional:
when omitted, Interview Studio uses AI_MODEL. Both use the same key.
Restart GitHire after editing the file. No key is needed for manual drafting or managing
previously saved interview questions. Existing MySQL databases require the one-time
interview upgrade described in database/README.md; local mode requires no change.
