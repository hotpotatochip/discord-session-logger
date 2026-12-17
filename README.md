# Discord Session Logging Bot

This offline reconstruction demonstrates the SQLite storage and export logic of a Discord logging bot. It uses synthetic messages and runs without a bot token, network access or external packages.

## Run with Python 3.10+

```sh
python demo.py
```

The demo opens a session, stores a reply, closes the database and reconnects. It replays the last message, applies an edit and a deletion, and pauses and reopens the session. It writes text and Markdown exports in a temporary directory and prints the text version.

```text
#1 Alex: Ready?
#2 Sam (reply to #1) [edited]: Ready now
#3 Alex [deleted]:
#5 Alex: Welcome back
```

## What to check

- Message 2 appears once because the message ID is the database key. The reply still points to message 1 after editing.
- Message 3 retains a deletion marker. The export omits its original text.
- Message 4 arrived while recording was paused and never entered the database.

The live bot used discord.py for gateway events and administrator commands. This demo takes the administrator flag as an input and simulates reconnection by reopening SQLite. Live permission checks and gateway recovery are outside its scope.
