"""Regression tests for scripts/android/crm_login.py (keyboard shift & password safety)."""
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "android"))
import crm_login  # noqa: E402


INITIAL_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.view.ViewGroup" content-desc="Staff" clickable="true" bounds="[360,800][700,900]" />
  <node class="android.widget.EditText" text="" password="false" focused="false" bounds="[108,1285][940,1399]" />
  <node class="android.widget.EditText" text="" password="true" focused="false" bounds="[108,1495][859,1609]" />
  <node class="android.view.ViewGroup" content-desc="Sign In as Staff" clickable="true" bounds="[108,1739][972,1863]" />
</hierarchy>"""

# Simulates keyboard opening: both EditTexts shift UP by 340 px
SHIFTED_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="qa-staff@example.com" password="false" focused="true" bounds="[108,945][940,1059]" />
  <node class="android.widget.EditText" text="" password="true" focused="false" bounds="[108,1155][859,1269]" />
  <node class="android.view.ViewGroup" content-desc="Sign In as Staff" clickable="true" bounds="[108,1399][972,1523]" />
</hierarchy>"""

NO_PASSWORD_FIELD_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="" password="false" focused="true" bounds="[108,945][940,1059]" />
  <node class="android.widget.EditText" text="" password="false" focused="false" bounds="[108,1155][859,1269]" />
</hierarchy>"""


class CrmLoginTests(unittest.TestCase):
    def test_relocates_password_field_after_keyboard_shift_and_hides_secrets(self):
        taps = []
        typed = []
        dumps = [INITIAL_XML, INITIAL_XML, SHIFTED_XML, SHIFTED_XML]

        def fake_adb(*args):
            res = mock.MagicMock()
            res.stdout = ""
            if args[:2] == ("exec-out", "cat"):
                res.stdout = dumps.pop(0)
            elif args[:3] == ("shell", "input", "tap"):
                taps.append((int(args[3]), int(args[4])))
            elif args[:3] == ("shell", "input", "text"):
                typed.append(args[3])
            elif args[:2] == ("shell", "dumpsys"):
                res.stdout = "mInputShown=false"
            return res

        buf = io.StringIO()
        with mock.patch.object(crm_login, "adb", side_effect=fake_adb), \
             mock.patch.object(crm_login.time, "sleep"), \
             redirect_stdout(buf):
            crm_login.perform_login("staff", "qa-staff@example.com", "SecretPass!99")

        # Tap 1: Staff tab; Tap 2: Email (cy=1342); Tap 3: Shifted Password (cy=1212, NOT stale 1552!); Tap 4: Sign In
        self.assertEqual(taps[0], (530, 850))
        self.assertEqual(taps[1], (524, 1342))
        self.assertEqual(taps[2], (483, 1212))
        self.assertEqual(taps[3], (540, 1461))
        self.assertEqual(len(typed), 2)
        self.assertNotIn("SecretPass", buf.getvalue())
        self.assertNotIn("qa-staff", buf.getvalue())

    def test_refuses_to_type_password_into_non_password_field(self):
        dumps = [INITIAL_XML, NO_PASSWORD_FIELD_XML]

        def fake_adb(*args):
            res = mock.MagicMock()
            res.stdout = ""
            if args[:2] == ("exec-out", "cat"):
                res.stdout = dumps.pop(0)
            return res

        with mock.patch.object(crm_login, "adb", side_effect=fake_adb), \
             mock.patch.object(crm_login.time, "sleep"):
            with self.assertRaises(RuntimeError) as ctx:
                crm_login.perform_login("admin", "qa-admin@example.com", "SecretPass!99")
            self.assertIn("no password=true EditText", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
