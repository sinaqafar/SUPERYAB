#!/usr/bin/env python3
"""Ask the user for the bot configuration, then start the bot.

With a terminal (docker run -it) any required value that was not supplied as
an environment variable is asked for. Without a terminal the bot starts
directly and reports missing values itself.
"""
import getpass
import os
import sys


def _valid(name, value):
    if name == "API_ID":
        return value.isdigit()
    if name == "API_HASH":
        return len(value.strip()) >= 10
    if name == "BOT_TOKEN":
        return value.count(":") == 1
    if name == "SESSION_STRING":
        return bool(value) and value not in {
            "xxxxxxxxxxxxxxxxxxxxxxx",
            "your_session_string_here",
        }
    return True


REQUIRED = (
    ("API_ID", "API_ID (from my.telegram.org)", False, True),
    ("API_HASH", "API_HASH (from my.telegram.org)", True, True),
    ("BOT_TOKEN", "BOT_TOKEN (from @BotFather)", True, True),
    ("SESSION_STRING", "SESSION_STRING (from @TgDevToolBot)", True, True),
)
OPTIONAL = (
    ("FORWARD_CHAT_ID", "FORWARD_CHAT_ID (optional, empty disables forwarding)", False, False),
)


def ask(name, label, secret, required):
    current = os.environ.get(name, "").strip()
    if current and (not required or _valid(name, current)):
        return
    if current:
        print(f"The {name} in the environment is invalid.")
    while True:
        try:
            value = getpass.getpass(f"{label}: ") if secret else input(f"{label}: ")
        except EOFError:
            print()
            sys.exit(1)
        value = value.strip()
        if not value and not required:
            os.environ[name] = ""
            return
        if value and _valid(name, value):
            os.environ[name] = value
            return
        print(f"Invalid {name}, please try again.")


def main():
    if sys.stdin.isatty():
        print("RestrictedContentDL configuration (press Enter to skip an already set value)")
        for entry in REQUIRED + OPTIONAL:
            ask(*entry)
        print()
    cmd = sys.argv[1:] or ["python3", "main.py"]
    try:
        os.execvp(cmd[0], cmd)
    except FileNotFoundError:
        sys.exit(f"Command not found: {cmd[0]}")


if __name__ == "__main__":
    main()
