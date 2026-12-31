"""SessionStart hook (matcher "compact"): from the third compaction on, ask Claude to suggest /handoff.

Hook input arrives as JSON on stdin; whatever is printed is added to Claude's context.
"""
import json
import sys
from datetime import datetime, timedelta, timezone

THRESHOLD = 3


def compactions(lines, now):
    count, last = 0, None
    for line in lines:
        if "compact_boundary" not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("subtype") == "compact_boundary":  # not just text that mentions it
            count += 1
            last = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
    # Claude Code runs this hook just before it records the compaction, so add it if it isn't there yet.
    if last is None or now - last > timedelta(minutes=1):
        count += 1
    return count


def main():
    with open(json.load(sys.stdin)["transcript_path"], encoding="utf-8") as f:
        n = compactions(f, datetime.now(timezone.utc))
    if n >= THRESHOLD:
        print(
            f"This session has now been compacted {n} times, so earlier details may be getting lost. "
            "At the end of your next reply to the user, add one short line that says so and suggests typing "
            "/handoff at a good stopping point. Say it once. Don't start a handoff or change any files because of this."
        )


if __name__ == "__main__":
    main()
