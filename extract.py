"""Recover a session's full conversation, including text from before compactions.

Usage: python extract.py <session-id>     writes ~/.claude/handoff/<session-id>/conversation.txt
       python extract.py --selftest
"""
import json
import re
import sys
from pathlib import Path

CLAUDE = Path.home() / ".claude"
# User entries the app writes itself; they are not the user's words.
NOISE = ("<command-name>/", "<local-command-", "<task-notification", "[Request interrupted", "Another Claude session sent")
GIT = re.compile(r"git [^\n]*\b(?:commit|push|merge|revert)\b[^\n]*")


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if b.get("type") == "text")


def kind(record):
    origin = record.get("origin")
    return origin.get("kind") if isinstance(origin, dict) else origin


def extract(lines):
    out, files, git, asked = [], {}, [], set()
    count = {"USER": 0, "CLAUDE": 0, "compactions": 0}

    def say(i, ts, who, text):
        if text.strip():
            count[who] += 1
            out.append(f"\n[{i} {ts} {who}]\n{text.strip()}")

    for i, line in enumerate(lines, 1):
        try:
            d = json.loads(line)
        except ValueError:
            continue  # the last line can be half-written while the session is running
        ts = (d.get("timestamp") or "")[:16]
        if d.get("subtype") == "compact_boundary":
            count["compactions"] += 1
            out.append(f"\n######## COMPACTION {count['compactions']} at {ts} ########")
            continue
        if d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary"):
            continue
        if d.get("type") == "attachment":
            # Messages the user sent while Claude was still working.
            a = d.get("attachment") or {}
            if a.get("type") == "queued_command" and kind(a) == "human":
                say(i, ts, "USER", text_of(a.get("prompt")))
            continue
        if d.get("type") not in ("user", "assistant"):
            continue
        content = d["message"]["content"]
        text = text_of(content)
        if d["type"] == "user":
            if kind(d) in (None, "human") and not text.lstrip().startswith(NOISE):
                say(i, ts, "USER", text)
        else:
            say(i, ts, "CLAUDE", text)
        for b in content if isinstance(content, list) else []:
            if b.get("type") == "tool_result" and b.get("tool_use_id") in asked:
                say(i, ts, "USER", "(answer to a question card) " + text_of(b.get("content")))
            if b.get("type") != "tool_use":
                continue
            x = b.get("input") or {}
            if b["name"] == "AskUserQuestion":
                asked.add(b["id"])
            elif b["name"] == "ExitPlanMode":
                say(i, ts, "CLAUDE", "(plan) " + str(x.get("plan", "")))
            elif b["name"] in ("Edit", "Write", "NotebookEdit"):
                files.setdefault(x.get("file_path") or x.get("notebook_path"), []).append(ts)
            git += [f"{ts} {m[:200]}" for m in GIT.findall(str(x.get("command", "")))]
    out.append("\n######## FILES EDITED WITH EDIT/WRITE (times, last) ########")
    out += [f"{f}: {len(t)}, {t[-1]}" for f, t in files.items()]
    out += ["\n######## GIT COMMANDS ########", *git]
    return "\n".join(out) + "\n", count


def selftest():
    def rec(t, content, **k):
        return json.dumps({"type": t, "timestamp": "2026-01-02T03:04:05Z", "message": {"content": content}, **k})

    lines = [
        rec("user", "before compaction"),
        json.dumps({"type": "system", "subtype": "compact_boundary"}),
        rec("user", "SUMMARY", isCompactSummary=True),
        rec("user", "<task-notification>x", origin={"kind": "task-notification"}),
        json.dumps({"type": "attachment", "attachment": {"type": "queued_command", "prompt": "sent mid-turn", "origin": {"kind": "human"}}}),
        json.dumps({"type": "attachment", "attachment": {"type": "queued_command", "prompt": "PEER", "origin": {"kind": "peer"}}}),
        rec("assistant", [{"type": "text", "text": "reply"}, {"type": "tool_use", "id": "q", "name": "AskUserQuestion", "input": {}}]),
        rec("user", [{"type": "tool_result", "tool_use_id": "q", "content": "chose B"}]),
        rec("user", [{"type": "tool_result", "tool_use_id": "z", "content": "TOOL OUTPUT"}]),
        rec("assistant", [{"type": "tool_use", "id": "e", "name": "Edit", "input": {"file_path": "a.md"}}]),
        '{"half": ',
    ]
    text, count = extract(lines)
    assert count == {"USER": 3, "CLAUDE": 1, "compactions": 1}, count
    for want in ("before compaction", "sent mid-turn", "reply", "chose B", "a.md: 1"):
        assert want in text, want
    for bad in ("SUMMARY", "task-notification", "PEER", "TOOL OUTPUT"):
        assert bad not in text, bad
    print("selftest ok")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--selftest":
        return selftest()
    sid = sys.argv[1]
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", sid):
        sys.exit(f"Not a session id: {sid}")
    found = list((CLAUDE / "projects").glob(f"*/{sid}.jsonl"))
    if len(found) != 1:
        sys.exit(f"Expected one transcript for {sid}, found {len(found)}")
    with open(found[0], encoding="utf-8") as f:
        text, count = extract(f)
    folder = CLAUDE / "handoff" / sid
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "conversation.txt").write_text(text, encoding="utf-8")
    print(f"{folder / 'conversation.txt'}\n{count}, about {len(text) // 4000}k tokens\noriginal: {found[0]}")


if __name__ == "__main__":
    main()
