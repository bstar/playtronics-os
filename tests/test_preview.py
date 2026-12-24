import io
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from distro import greeter


class Protocol(unittest.TestCase):
    def test_auth(self):
        with patch.object(greeter, "exchange", side_effect=[
            {"type": "auth_message", "auth_message_type": "secret", "auth_message": "Password"},
            {"type": "success"}, {"type": "success"}
        ]) as call:
            self.assertTrue(greeter.login(None, "/session", "owner", "example"))
            self.assertEqual(call.call_args.kwargs["cmd"], ["/session"])

    def test_no_password_replay(self):
        prompt = {"type": "auth_message", "auth_message_type": "secret"}
        with patch.object(greeter, "exchange", side_effect=[prompt, prompt]) as call:
            self.assertFalse(greeter.login(None, "/session", "owner", "example"))
            self.assertEqual(call.call_count, 2)

    def test_failure(self):
        with patch.object(greeter, "exchange", return_value={"type": "error"}) as call:
            self.assertFalse(greeter.login(None, "/session", "owner", "example"))
            call.assert_called_once()

    def test_framing(self):
        class Stream(io.BytesIO):
            def flush(self):
                self.seek(0)
        stream = Stream()
        self.assertEqual(greeter.exchange(stream, type="start_session"), {"type": "start_session"})
        data = stream.getvalue()
        self.assertEqual(struct.unpack("=I", data[:4])[0], len(data)-4)
        self.assertEqual(json.loads(data[4:])["type"], "start_session")

    def test_picker(self):
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "starport"
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@" "$PT_SAVE_NAME"\n')
            stub.chmod(0o700)
            name = 'a file $(false).txt'
            output = subprocess.check_output(["bash", "distro/picker.sh", "0", "0", "1",
                f"{tmp}/{name}", f"{tmp}/result", "0"], env={"PATH": tmp + ":/usr/bin", "HOME": tmp, "XDG_RUNTIME_DIR": tmp}, text=True)
            self.assertEqual(output.splitlines(), ["fold", "--standalone", tmp, name])


if __name__ == "__main__":
    unittest.main()
