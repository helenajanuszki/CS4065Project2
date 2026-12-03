import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 12345


class TestClient:
    def __init__(self):
        self.socket = socket.create_connection((HOST, PORT), timeout=2)
        self.socket.settimeout(2)
        self.reader = self.socket.makefile("r", encoding="utf-8")

    def send(self, text):
        self.socket.sendall((text + "\n").encode("utf-8"))

    def line(self):
        line = self.reader.readline()
        if line == "":
            return None
        return line.rstrip("\r\n")

    def exchange(self, text):
        self.send(text)
        return self.line()

    def close(self):
        try:
            self.socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.reader.close()
        self.socket.close()


class BulletinBoardTests(unittest.TestCase):
    def setUp(self):
        self.clients = []
        self.server = subprocess.Popen(
            [sys.executable, "server.py"],
            cwd=str(PROJECT_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.server.poll() is not None:
                raise RuntimeError(
                    "Server did not start. Port 12345 may already be in use."
                )
            try:
                probe = socket.create_connection((HOST, PORT), timeout=0.2)
                probe.close()
                break
            except OSError:
                if self.server.poll() is not None:
                    raise RuntimeError("Server exited before tests could connect")
                time.sleep(0.05)
        else:
            raise RuntimeError("Server did not start")

    def tearDown(self):
        for client in self.clients:
            client.close()
        self.server.terminate()
        self.server.wait(timeout=3)

    def client(self):
        client = TestClient()
        self.clients.append(client)
        return client

    def name(self, client, username):
        reply = client.exchange("NAME " + username)
        client.line()  # GROUPLIST follows a successful NAME
        return reply

    def test_commands_are_rejected_before_name_is_selected(self):
        client = self.client()
        for command in ("JOIN 0", "POST 0 subject|body", "USERS 0", "BOOM"):
            self.assertEqual("ERR send NAME first", client.exchange(command))

    def test_name_validation_duplicate_and_second_name(self):
        client = self.client()
        for invalid in ("", "bad name", "bad,name"):
            command = "NAME " if invalid == "" else "NAME " + invalid
            self.assertEqual(
                "ERR name cannot be empty or have spaces or commas",
                client.exchange(command),
            )

        self.assertEqual("OK welcome edge_name_1", client.exchange("NAME edge_name_1"))
        self.assertTrue(client.line().startswith("GROUPLIST "))
        self.assertEqual(
            "ERR you already picked a name",
            client.exchange("NAME edge_name_2"),
        )

        duplicate = self.client()
        self.assertEqual(
            "ERR that name is taken",
            duplicate.exchange("NAME edge_name_1"),
        )

    def test_group_list_and_numeric_and_named_join(self):
        client = self.client()
        self.assertEqual("OK welcome edge_groups", client.exchange("NAME edge_groups"))
        self.assertEqual(
            "GROUPLIST 0:public,1:sports,2:music,3:gaming,4:school",
            client.line(),
        )
        self.assertEqual("OK joined public", client.exchange("JOIN 0"))
        self.assertEqual("USERLIST 0 ", client.line())

        self.assertEqual(
            "ERR you are already in that group",
            client.exchange("JOIN public"),
        )
        self.assertEqual("OK joined sports", client.exchange("JOIN sports"))
        self.assertEqual("USERLIST 1 ", client.line())

    def test_join_leave_user_list_and_group_errors(self):
        client = self.client()
        self.assertEqual("OK welcome edge_users", client.exchange("NAME edge_users"))
        client.line()

        self.assertEqual("ERR no such group", client.exchange("JOIN nowhere"))
        self.assertEqual(
            "ERR you are not in that group",
            client.exchange("USERS 0"),
        )
        self.assertEqual("OK joined public", client.exchange("JOIN 0"))
        client.line()
        self.assertEqual("USERLIST 0 edge_users", client.exchange("USERS public"))
        self.assertEqual("OK left public", client.exchange("LEAVE 0"))
        self.assertEqual(
            "ERR you are not in that group",
            client.exchange("USERS 0"),
        )

    def test_post_preview_content_and_invalid_message_ids(self):
        poster = self.client()
        observer = self.client()
        self.assertEqual("OK welcome edge_poster", poster.exchange("NAME edge_poster"))
        poster.line()
        self.assertEqual("OK welcome edge_observer", observer.exchange("NAME edge_observer"))
        observer.line()

        self.assertEqual("OK joined public", poster.exchange("JOIN 0"))
        poster.line()
        self.assertEqual("OK joined public", observer.exchange("JOIN 0"))
        observer.line()
        self.assertEqual(
            "INFO edge_observer joined public",
            poster.line(),
        )

        poster.send("POST 0 Test Subject | Test Body")
        preview = poster.line()
        self.assertRegex(preview, r"^POSTED 0 1, edge_poster, .+, Test Subject$")
        observer_preview = observer.line()
        self.assertEqual(preview, observer_preview)

        self.assertTrue(poster.exchange("MSG 0 1").startswith("CONTENT 0 1 Test Body"))
        self.assertEqual("ERR no message with that id", poster.exchange("MSG 0 0"))
        self.assertEqual("ERR no message with that id", poster.exchange("MSG 0 999"))
        self.assertEqual("ERR usage: MSG <group> <id>", poster.exchange("MSG 0 nope"))
        self.assertEqual(
            "ERR usage: POST <group> <subject>|<body>",
            poster.exchange("POST 0 missing-delimiter"),
        )

    def test_joined_user_receives_join_leave_notifications(self):
        first = self.client()
        second = self.client()
        self.assertEqual("OK welcome edge_first", first.exchange("NAME edge_first"))
        first.line()
        self.assertEqual("OK welcome edge_second", second.exchange("NAME edge_second"))
        second.line()

        self.assertEqual("OK joined public", first.exchange("JOIN 0"))
        first.line()
        self.assertEqual("OK joined public", second.exchange("JOIN 0"))
        second.line()
        self.assertEqual(
            "INFO edge_second joined public",
            first.line(),
        )

        self.assertEqual("OK left public", second.exchange("LEAVE 0"))
        self.assertEqual("INFO edge_second left public", first.line())

    def test_disconnect_removes_membership_and_releases_name(self):
        first = self.client()
        self.assertEqual("OK welcome edge_reconnect", first.exchange("NAME edge_reconnect"))
        first.line()
        self.assertEqual("OK joined public", first.exchange("JOIN 0"))
        first.line()
        first.close()
        self.clients.remove(first)

        time.sleep(0.1)
        replacement = self.client()
        self.assertEqual(
            "OK welcome edge_reconnect",
            replacement.exchange("NAME edge_reconnect"),
        )
        replacement.line()

    def test_empty_lines_unknown_commands_and_exit(self):
        client = self.client()
        self.assertEqual("OK welcome edge_misc", client.exchange("NAME edge_misc"))
        client.line()

        client.send("")
        client.send("BOOM")
        self.assertEqual("ERR unknown command", client.line())

        self.assertEqual("OK bye", client.exchange("EXIT"))
        client.close()
        self.clients.remove(client)


if __name__ == "__main__":
    unittest.main()
