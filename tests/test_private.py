#!/usr/bin/env python3
"""check-private.py finds what it should, and does not cry wolf."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills/gh-repo/scripts/check-private.py"
IDENTITY = ["-c", "user.name=Test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false"]
# In two parts, so that it does not find them here.
TOKEN = "ghp" + "_" + "a1B2" * 9


class Private(unittest.TestCase):
    def look(self, files, message="chore: start"):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for path, content in files.items():
                (folder / path).write_text(content, "utf-8")
            for command in ["init", "--quiet"], ["commit", "--quiet", "--allow-empty", "--message", message]:
                subprocess.run(["git", *IDENTITY, *command], cwd=folder, check=True)
            command = [sys.executable, SCRIPT, folder]
            done = subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8")
        return done.returncode, done.stdout

    def test_finds(self):
        for content, what in (
            (TOKEN, "token"),
            ("-----BEGIN OPENSSH " + "PRIVATE KEY-----", "private key"),
            ("postgres://admin:" + "hunter2@db/x", "password in an address"),
            ("open /home/" + "jane/notes", "home folder"),
            ("C:\\Users\\" + "Jane\\notes", "home folder"),
            ("write to jane@" + "company.com", "mail address"),
            ("ssh 192." + "168.1.20", "local network"),
        ):
            code, said = self.look({"notes.txt": "first line\n" + content})
            self.assertEqual(code, 1, content)
            self.assertIn(f"notes.txt:2: {what}", said)
        self.assertNotIn(TOKEN, self.look({"notes.txt": TOKEN})[1])

    def test_finds_in_messages_and_names(self):
        self.assertIn("commit messages", self.look({}, "chore: use " + TOKEN)[1])
        for name in ".env", ".env.production", "server.pem":
            self.assertEqual(self.look({name: "A=1"})[0], 1, name)

    def test_harmless(self):
        code, said = self.look(
            {
                ".env.example": "KEY=",
                ".gitignore": "ignored",
                "ignored": TOKEN,
                "Cargo.lock": "someone@" + "company.com",
                "README.md": "/home/user/x, me@example.org, 1@users.noreply.github.com, git@github.com:a/b, actions/checkout@v7, "
                "127.0.0.1, https://github.com/a/b, version 10.1.2, https://$USER:$PASSWORD@host",
            }
        )
        self.assertEqual(code, 0, said)


if __name__ == "__main__":
    unittest.main()
