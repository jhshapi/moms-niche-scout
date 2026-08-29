# moms-niche-scout

A small, read-only research script that watches new public posts in
[`r/mexicansilver`](https://www.reddit.com/r/mexicansilver/new/).

The script uses Reddit's OAuth `script` flow. It does not post, comment, vote,
moderate, or modify account settings. It uses only Python's standard library.

## Configuration

Set these environment variables without committing their values:

```sh
export REDDIT_CLIENT_ID="..."
export REDDIT_CLIENT_SECRET="..."
export REDDIT_USERNAME="..."
export REDDIT_PASSWORD="..."
```

Run the monitor:

```sh
python3 monitor.py
```

The first request establishes a baseline. Later requests print newly observed
posts. The default polling interval is 60 seconds; change it with
`--interval`, while respecting Reddit's API rules and rate limits.

