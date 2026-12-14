"""Regression tests for CRM QA stabilization:
- crm_login.py: delayed keyboard animations, changing coordinates, focus + password=true verification, isolated creds file
- crm_report.py: incremental recording & partial-report finalization
- crm_check.py: deterministic balance & overpayment validation
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ANDROID_DIR = Path(__file__).resolve().parent.parent / "scripts" / "android"
sys.path.insert(0, str(ANDROID_DIR))
import crm_check   # noqa: E402
import crm_login   # noqa: E402
import crm_report  # noqa: E402


INITIAL_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.view.ViewGroup" content-desc="Staff" clickable="true" bounds="[360,800][700,900]" />
  <node class="android.widget.EditText" text="" password="false" focused="false" bounds="[108,1285][940,1399]" />
  <node class="android.widget.EditText" text="" password="true" focused="false" bounds="[108,1495][859,1609]" />
  <node class="android.view.ViewGroup" content-desc="Sign In as Staff" clickable="true" bounds="[108,1739][972,1863]" />
</hierarchy>"""

ANIMATING_EMAIL_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="" password="false" focused="true" bounds="[108,1100][940,1214]" />
  <node class="android.widget.EditText" text="" password="true" focused="false" bounds="[108,1310][859,1424]" />
</hierarchy>"""

SETTLED_EMAIL_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="" password="false" focused="true" bounds="[108,945][940,1059]" />
  <node class="android.widget.EditText" text="" password="true" focused="false" bounds="[108,1155][859,1269]" />
</hierarchy>"""

SETTLED_PW_FOCUSED_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="qa-staff@example.com" password="false" focused="false" bounds="[108,945][940,1059]" />
  <node class="android.widget.EditText" text="" password="true" focused="true" bounds="[108,1155][859,1269]" />
  <node class="android.view.ViewGroup" content-desc="Sign In as Staff" clickable="true" bounds="[108,1399][972,1523]" />
</hierarchy>"""

WRONG_FOCUS_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="qa-admin@example.com" password="false" focused="true" bounds="[108,945][940,1059]" />
  <node class="android.widget.EditText" text="" password="true" focused="false" bounds="[108,1155][859,1269]" />
</hierarchy>"""

NO_PASSWORD_FIELD_XML = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node class="android.widget.EditText" text="" password="false" focused="true" bounds="[108,945][940,1059]" />
  <node class="android.widget.EditText" text="" password="false" focused="false" bounds="[108,1155][859,1269]" />
</hierarchy>"""


class CrmLoginTests(unittest.TestCase):
    def test_waits_for_delayed_keyboard_animation_and_verifies_password_focus(self):
        taps = []
        typed = []
        # Sequence: initial stable (x2), after Staff tab (x2), after email tap animating -> settled (x2),
        # after email typed (x2), after pw tap settled with focused=true & password=true (x2), final Sign In (x2)
        dumps = [
            INITIAL_XML, INITIAL_XML,
            INITIAL_XML, INITIAL_XML,
            ANIMATING_EMAIL_XML, SETTLED_EMAIL_XML, SETTLED_EMAIL_XML,
            SETTLED_EMAIL_XML, SETTLED_EMAIL_XML,
            SETTLED_PW_FOCUSED_XML, SETTLED_PW_FOCUSED_XML,
            SETTLED_PW_FOCUSED_XML, SETTLED_PW_FOCUSED_XML,
        ]

        def fake_adb(*args):
            res = mock.MagicMock()
            res.stdout = ""
            if args[:2] == ("exec-out", "cat"):
                res.stdout = dumps.pop(0) if dumps else SETTLED_PW_FOCUSED_XML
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

        # Tapped Staff tab (530,850), Email (524,1342), Shifted Password (483,1212)
        self.assertIn((483, 1212), taps)
        self.assertEqual(len(typed), 2)
        self.assertNotIn("SecretPass", buf.getvalue())
        self.assertNotIn("qa-staff", buf.getvalue())

    def test_aborts_if_focused_field_is_not_password_true(self):
        dumps = [
            INITIAL_XML, INITIAL_XML,
            SETTLED_EMAIL_XML, SETTLED_EMAIL_XML,
            SETTLED_EMAIL_XML, SETTLED_EMAIL_XML,
            WRONG_FOCUS_XML, WRONG_FOCUS_XML,
            WRONG_FOCUS_XML, WRONG_FOCUS_XML,
        ]

        def fake_adb(*args):
            res = mock.MagicMock()
            res.stdout = ""
            if args[:2] == ("exec-out", "cat"):
                res.stdout = dumps.pop(0) if dumps else WRONG_FOCUS_XML
            return res

        with mock.patch.object(crm_login, "adb", side_effect=fake_adb), \
             mock.patch.object(crm_login.time, "sleep"):
            with self.assertRaises(RuntimeError) as ctx:
                crm_login.perform_login("invalid", "invalid@example.com", "SecretPass!99")
            self.assertIn("focused field is not password=true", str(ctx.exception))

    def test_aborts_when_no_password_field_exists(self):
        dumps = [INITIAL_XML, INITIAL_XML, NO_PASSWORD_FIELD_XML, NO_PASSWORD_FIELD_XML]

        def fake_adb(*args):
            res = mock.MagicMock()
            res.stdout = ""
            if args[:2] == ("exec-out", "cat"):
                res.stdout = dumps.pop(0) if dumps else NO_PASSWORD_FIELD_XML
            return res

        with mock.patch.object(crm_login, "adb", side_effect=fake_adb), \
             mock.patch.object(crm_login.time, "sleep"):
            with self.assertRaises(RuntimeError):
                crm_login.perform_login("invalid", "invalid@example.com", "SecretPass!99")

    def test_loads_credentials_from_isolated_creds_file_when_env_unset(self):
        with tempfile.TemporaryDirectory() as tmp:
            creds_path = Path(tmp) / "creds.json"
            creds_path.write_text(json.dumps({
                "admin": {"email": "qa-admin@example.com", "password": "IsolatedPassword!1"}
            }), encoding="utf-8")
            with mock.patch.dict(os.environ, {"CRM_CREDS_FILE": str(creds_path)}, clear=True):
                email, pw = crm_login.load_credentials("admin")
                self.assertEqual(email, "qa-admin@example.com")
                self.assertEqual(pw, "IsolatedPassword!1")


class CrmReportAndCheckTests(unittest.TestCase):
    def test_incremental_record_and_finalize_marks_untested(self):
        with tempfile.TemporaryDirectory() as tmp:
            res_dir = Path(tmp) / "malik"
            crm_report.write_outputs(res_dir, [{
                "test_case": "Partial Payment",
                "status": "Fail",
                "severity": "major",
                "screenshots": ["18", "29"],
                "expected": "Reject overpayment",
                "actual": "Accepted 99999",
                "fix": "Validate <= remaining",
                "confirmed_bug": True,
            }])
            self.assertTrue((res_dir / "report.md").is_file())
            self.assertTrue((res_dir / "findings.json").is_file())
            # Simulate finalize after turn limit with planned cases
            with mock.patch.object(sys, "argv", ["crm_report.py", "finalize", str(res_dir), "--planned", "Partial Payment|Remaining Payment"]):
                crm_report.main()
            rep = (res_dir / "report.md").read_text(encoding="utf-8")
            self.assertIn("Partial Payment", rep)
            self.assertIn("Remaining Payment", rep)
            self.assertIn("Untested", rep)

    def test_deterministic_balance_and_overpayment_checks(self):
        self.assertTrue(crm_check.check_balance_math(1000, 400, 600)["pass"])
        self.assertFalse(crm_check.check_balance_math(1000, 400, 0)["pass"])
        self.assertFalse(crm_check.check_overpayment(1000, 99999, accepted=True)["pass"])
        self.assertTrue(crm_check.check_overpayment(1000, 99999, accepted=False)["pass"])


if __name__ == "__main__":
    unittest.main()
