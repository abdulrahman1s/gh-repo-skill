#!/usr/bin/env python3
"""The optional summary of a release, against a provider that runs here."""

import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path
from typing import ClassVar

COMMON = Path(__file__).resolve().parent.parent / "skills/gh-repo/templates/common"
SCRIPT = COMMON / ".github/scripts/summarize-release.py"
KEY = "not-a-real-key"


class Provider(http.server.BaseHTTPRequestHandler):
    answer: object = None
    status = 200
    location = ""
    delay = 0.0
    seen: ClassVar[list] = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["content-length"]))
        self.seen.append((self.path, dict(self.headers.items()), json.loads(body)))
        time.sleep(self.delay)
        data = self.answer if isinstance(self.answer, bytes) else json.dumps(self.answer).encode()
        self.send_response(self.status)
        if self.location:
            self.send_header("location", self.location)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST

    def log_message(self, *_arguments):
        pass


def messages(text, reason="end_turn"):
    return {"stop_reason": reason, "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}]}


def chat(text, reason="stop"):
    return {"choices": [{"finish_reason": reason, "message": {"role": "assistant", "content": text}}]}


class Summary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.repository = Path(cls.folder.name) / "repository"
        cls.repository.mkdir()
        for command in (
            ["init", "--quiet"],
            ["commit", "--quiet", "--allow-empty", "--message", "chore: first"],
            ["tag", "v0.0.0"],
            [
                "commit",
                "--quiet",
                "--allow-empty",
                "--message",
                "feat: sing\n\nCo-Authored-By: Some One <some@example.org>",
            ],
            ["commit", "--quiet", "--allow-empty", "--message", "chore(release): 0.1.0"],
            ["tag", "v0.1.0"],
        ):
            identity = ["-c", "user.name=Test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", *identity, *command], cwd=cls.repository, check=True)
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Provider)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def ask(self, answer=None, path="/v1/messages", status=200, location="", **changes):
        Provider.answer, Provider.status, Provider.location, Provider.seen = answer, status, location, []
        output = Path(self.folder.name) / "output"
        output.write_text("")
        settings = {
            "TAG": "v0.1.0",
            "GITHUB_OUTPUT": str(output),
            "RELEASE_NOTES_API_KEY": KEY,
            "RELEASE_NOTES_URL": self.url + path,
            "RELEASE_NOTES_MODEL": "some-model",
        }
        done = subprocess.run(
            [sys.executable, SCRIPT], check=False, cwd=self.repository, env={**os.environ, **settings, **changes},
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn(KEY, done.stdout + done.stderr)
        return output.read_text("utf-8"), done.stdout

    def nothing(self, reason, *arguments, **settings):
        output, said = self.ask(*arguments, **settings)
        self.assertEqual(output, "")
        self.assertIn("::warning::No summary", said)
        self.assertIn(reason, said)

    def test_both_kinds_of_provider(self):
        for path, answer in ("/v1/messages", messages), ("/v1/chat/completions", chat):
            output, _ = self.ask(answer("It can sing now, thanks to @someone."), path)
            end, text = re.fullmatch(r"text<<(\w+)\n(.*)\n\1\n", output, re.DOTALL).groups()
            self.assertEqual(len(end), 32)
            self.assertTrue(text.startswith("It can sing now, thanks to @\u2060someone.\n"))
            [(asked, headers, body)] = Provider.seen
            headers = {name.lower(): value for name, value in headers.items()}
            self.assertEqual(asked, path)
            self.assertEqual(body["model"], "some-model")
            self.assertIn(KEY, headers.get("x-api-key", "") + headers.get("authorization", ""))
            self.assertEqual(body["messages"][-1], {"role": "user", "content": "feat: sing"})

    def test_off_without_settings(self):
        for name in "RELEASE_NOTES_API_KEY", "RELEASE_NOTES_URL", "RELEASE_NOTES_MODEL":
            self.nothing(f"{name} is not set", messages("Hi"), **{name: ""})
            self.assertEqual(Provider.seen, [])

    def test_failures_do_not_fail(self):
        self.nothing("HTTP 401", {"error": KEY}, status=401)
        self.nothing("HTTP 529", {}, status=529)
        self.nothing("JSONDecodeError", b"<html>")
        self.nothing("KeyError", {"something": "else"})
        self.nothing("not complete", messages("It can", "max_tokens"))
        self.nothing("not complete", messages("", "refusal"))
        self.nothing("not complete", chat("It can", "length"), "/v1/chat/completions")
        self.nothing("URLError", RELEASE_NOTES_URL="http://127.0.0.1:1/v1/messages")
        self.nothing("https://", RELEASE_NOTES_URL="http://example.org/v1/messages")
        self.nothing("CalledProcessError", messages("Hi"), TAG="v9.9.9")

    def test_key_does_not_follow_a_redirect(self):
        self.nothing("HTTP 302", {}, status=302, location=f"{self.url}/elsewhere")
        self.assertEqual(len(Provider.seen), 1)

    def test_answers_that_could_mislead(self):
        for text in (
            "Get it at https://example.org",
            "Get it at www.example.org",
            "Get it [here](//example.org)",
            "<img src=x>",
            "Hidden \u202e text",
            "x" * 3000,
            " ",
        ):
            self.nothing("the answer has", messages(text))

    def test_timeout(self):
        code = SCRIPT.read_text("utf-8").replace("TIMEOUT = 120", "TIMEOUT = 0.2")
        slow = Path(self.folder.name) / "slow.py"
        slow.write_text(code, "utf-8")
        Provider.delay = 1
        self.addCleanup(setattr, Provider, "delay", 0)
        with unittest.mock.patch.dict(globals(), SCRIPT=slow):
            self.nothing("TimeoutError", messages("Hi"))


@unittest.skipIf(os.name == "nt", "it runs on Linux only")
class Publish(unittest.TestCase):
    """The last step of release.yml, with a `gh` that only writes down what it is asked."""

    def publish(self, summary, fail=""):
        workflow = (COMMON / ".github/workflows/release.yml").read_text("utf-8")
        step = re.search(r"run: \|\n((?: {10}.*\n)*? {10}gh release edit \"\$TAG\" --draft=false.*\n)", workflow)[1]
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "out").mkdir()
            (folder / "out/file").write_text("content")
            subprocess.run("sha256sum file > file.sha256", shell=True, cwd=folder / "out", check=True)
            gh = folder / "gh"
            gh.write_text(
                "#!/usr/bin/env bash\n"
                'printf "%s\\n" "$*" >> calls\n'
                '[[ $2 != view ]] || echo "* the changes"\n'
                f'[[ -z "{fail}" || "$*" != *"{fail}"* ]]\n'
            )
            gh.chmod(0o755)
            done = subprocess.run(
                [shutil.which("bash"), "-e", "-c", step], check=False, cwd=folder, capture_output=True, text=True,
                env={**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "TAG": "v0.1.0", "SUMMARY": summary},
            )  # fmt: skip
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertFalse((folder / "hacked").exists())
            notes = folder / "notes.md"
            return (folder / "calls").read_text().splitlines(), notes.read_text() if notes.exists() else None

    def test_without_summary(self):
        calls, notes = self.publish("")
        self.assertIsNone(notes)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[-1], "release edit v0.1.0 --draft=false --latest")

    def test_summary_is_only_text(self):
        calls, notes = self.publish('$(touch hacked) `touch hacked` "; touch hacked; %s')
        self.assertEqual(notes, '$(touch hacked) `touch hacked` "; touch hacked; %s\n\n* the changes\n')
        self.assertEqual(calls[-1], "release edit v0.1.0 --draft=false --latest")

    def test_published_even_if_the_summary_cannot_be_added(self):
        for fail in "--notes-file", "release view":
            calls, _ = self.publish("It can sing now.", fail)
            self.assertEqual(calls[-1], "release edit v0.1.0 --draft=false --latest", fail)


if __name__ == "__main__":
    unittest.main()
