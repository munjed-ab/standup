# standup

Looks at your git commits from the last N hours, sends them to an LLM, prints a standup message. That's it.

## install

```bash
pip install httpx
```

## config

Create `~/.standup.toml` and list the repos you care about:

```toml
[repos.api-server]
path = "~/projects/api-server"
description = "main backend API"

[repos.dashboard]
path = "~/work/dashboard"
description = "internal analytics dashboard"
```

Only repos listed here will be included. The description helps the LLM write something sensible.

## usage

```bash
export OPENROUTER_API_KEY=your_key_here

python standup.py              # last 24 hours, copies result to clipboard
python standup.py --since 48   # last 48 hours
python standup.py --no-copy    # print only, skip clipboard
```

## notes

- uses `arcee-ai/trinity-large-preview:free` on OpenRouter by default
- clipboard copy works with `xclip`, `xsel`, or `pbcopy` — whichever is available
- repos with no commits in the time window are silently skipped
