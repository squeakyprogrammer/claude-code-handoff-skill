# /handoff for Claude Code

Long Claude Code sessions get compacted: older messages are replaced by a summary, and details go missing. This skill saves what a session knows into your project's own docs, so you can `/clear` and pick up where you left off.

## What it does

1. Recovers the full conversation from the session file on your computer, including everything from before each compaction.
2. Has a fresh helper update your existing docs. Facts go into the files where they belong, not into one big handoff file. If the project has no docs, it makes a small `handoff-docs` folder. Unrelated jobs run from the same folder each get their own.
3. Makes sure the start page covers the whole project: what it is, where it stands, open issues and next steps.
4. Gives you one line to send after you type `/clear`. Claude then recaps the project and waits for you.

It saves without asking. Every doc it changes is backed up first, it never deletes files, and it doesn't touch your code, commit or push. It also reports any passwords it finds in your docs and the important facts it couldn't check.

And it starts by thanking the session that did the work. Handing over after a long stretch deserves some appreciation.

## Install

You need Claude Code, Git, and Python 3 available as `python` (tested with 3.12).

```bash
git clone https://github.com/squeakyprogrammer/claude-code-handoff-skill ~/.claude/skills/handoff
```

If `/handoff` doesn't appear in a session that is already open, type `/reload-skills`.

## Use

```
/handoff
/handoff next we build the invoices page
```

It only runs when you type it. When it has saved your docs, type `/clear`, then send the line it gives you, such as:

```
Invoice app: pick up where we left off. Recap the project, the open issues and the next steps, then wait for me. Start from C:\project\docs\00-index.md
```

## Optional: a reminder

`remind.py` suggests `/handoff` from a session's third compaction. To turn it on, add this to `~/.claude/settings.json`, merging it with any hooks you already have:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          {
            "type": "command",
            "command": "python \"$HOME/.claude/skills/handoff/remind.py\"",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
```

Three is a judgement, not a researched number. Change `THRESHOLD` in `remind.py` to suit you.

## Good to know

- **Private files:** recovered conversations and backups are kept in `~/.claude/handoff` and aren't deleted automatically. They can contain anything you typed, including passwords.
- **Time and usage:** in tests on small projects, updating the docs took about 1 to 1.5 minutes. Projects with many docs take longer. The helper reads the whole conversation and the related docs, which can use a lot of tokens on a long session. It checks only what matters most and marks the rest as unchecked.
- **Cloud sessions:** these don't load skills from your computer, so it doesn't work there.
- **It may break:** it reads Claude Code's own session files, and their format could change.
- **Tested on:** Windows 11 only, in the Claude desktop app. The reminder hasn't yet been seen after a live compaction.

To check the recovery script, run `python extract.py --selftest`.

## Licence

[MIT](LICENSE)
