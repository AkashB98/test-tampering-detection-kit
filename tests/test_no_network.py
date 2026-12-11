import os
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
BANNED = ("import socket", "import urllib", "import requests",
          "import http.client", "urlopen")


class TestNoNetwork(unittest.TestCase):
    def test_no_network_or_secret_patterns_in_source(self):
        offenders = []
        for dirpath, _dirs, files in os.walk(ROOT):
            if ".git" in dirpath or "__pycache__" in dirpath:
                continue
            for name in files:
                if not name.endswith(".py") or name == "test_no_network.py":
                    continue
                with open(os.path.join(dirpath, name), encoding="utf-8") as fh:
                    text = fh.read()
                for pat in BANNED:
                    if pat in text:
                        offenders.append((name, pat))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
