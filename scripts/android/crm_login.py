"""Deterministic credential injection for Nothing Media CRM QA.

Security guarantees:
- Reads credentials from isolated CRM_CREDS_FILE (chmod 600) outside the AI
  agent's workspace and environment, or env vars when invoked standalone.
- Polls UI XML until EditText bounds stabilize across consecutive dumps
  (eliminates keyboard-animation race conditions).
- Verifies that the focused EditText has focused="true" AND password="true"
  immediately before typing any password; aborts safely otherwise.
- Bypasses the adb action-log shim via ECR_REAL_ADB, never takes screenshots,
  and never prints credentials to stdout/stderr.
"""
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path


def adb_bin():
    return os.environ.get("ECR_REAL_ADB") or "adb"


def adb(*args):
    return subprocess.run([adb_bin(), *args], capture_output=True, text=True, check=False)


def dump_ui():
    adb("shell", "uiautomator", "dump", "/sdcard/crm_login_ui.xml")
    res = adb("exec-out", "cat", "/sdcard/crm_login_ui.xml")
    adb("shell", "rm", "-f", "/sdcard/crm_login_ui.xml")
    xml_text = res.stdout or ""
    start = xml_text.find("<?xml")
    if start == -1:
        start = xml_text.find("<hierarchy")
    if start == -1:
        raise RuntimeError("Could not capture UI hierarchy for login")
    return ET.fromstring(xml_text[start:])


def parse_bounds(bounds_str):
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds_str or "")
    if not m:
        return None
    x1, y1, x2, y2 = map(int, m.groups())
    return (x1, y1, x2, y2, (x1 + x2) // 2, (y1 + y2) // 2)


def find_clickable_by_text(root, labels):
    wanted = [l.lower() for l in labels]
    for only_clickable in (True, False):
        for node in root.iter("node"):
            if only_clickable and node.attrib.get("clickable") != "true":
                continue
            txt = (node.attrib.get("text") or "").strip().lower()
            desc = (node.attrib.get("content-desc") or "").strip().lower()
            if any(w in txt or w in desc for w in wanted):
                b = parse_bounds(node.attrib.get("bounds"))
                if b:
                    return b[4], b[5]
    return None


def find_edit_fields(root):
    edits = []
    for node in root.iter("node"):
        if node.attrib.get("class") == "android.widget.EditText":
            b = parse_bounds(node.attrib.get("bounds"))
            if b:
                edits.append({
                    "bounds": b[:4],
                    "cx": b[4],
                    "cy": b[5],
                    "password": node.attrib.get("password") == "true",
                    "focused": node.attrib.get("focused") == "true",
                })
    edits.sort(key=lambda item: item["cy"])
    return edits


def ui_signature(edits):
    return tuple((e["password"], e["bounds"]) for e in edits)


def wait_for_stable_ui(max_polls=8, poll_interval=0.4):
    prev_sig = None
    last_root = None
    for _ in range(max_polls):
        root = dump_ui()
        edits = find_edit_fields(root)
        sig = ui_signature(edits)
        if prev_sig is not None and sig == prev_sig and len(edits) >= 2:
            return root, edits
        prev_sig = sig
        last_root = root
        time.sleep(poll_interval)
    return last_root, find_edit_fields(last_root)


def escape_adb_text(value):
    special = set(r"""\ "'`$&|;()<>*?!~[]{}#""")
    out = []
    for ch in value:
        if ch == " ":
            out.append("%s")
        elif ch in special:
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def focus_and_clear(x, y):
    adb("shell", "input", "tap", str(x), str(y))
    time.sleep(0.3)
    adb("shell", "input", "keyevent", "KEYCODE_MOVE_END")
    for _ in range(6):
        adb("shell", "input", "keyevent", "KEYCODE_DEL")


def load_credentials(mode):
    if mode == "invalid":
        return "invalid.qa.user@example.com", "WrongPassword123"

    creds_file = os.environ.get("CRM_CREDS_FILE", "")
    if creds_file and Path(creds_file).is_file():
        data = json.loads(Path(creds_file).read_text(encoding="utf-8"))
        entry = data.get(mode, {})
        email = entry.get("email", "")
        password = entry.get("password", "")
        if email and password:
            return email, password

    if mode == "admin":
        return os.environ.get("CRM_ADMIN_EMAIL", ""), os.environ.get("CRM_ADMIN_PASSWORD", "")
    return os.environ.get("CRM_STAFF_EMAIL", ""), os.environ.get("CRM_STAFF_PASSWORD", "")


def perform_login(mode, email, password):
    root, edits = wait_for_stable_ui()
    if mode == "admin":
        tab = find_clickable_by_text(root, ["Admin Command", "Admin"])
        if tab:
            adb("shell", "input", "tap", str(tab[0]), str(tab[1]))
            root, edits = wait_for_stable_ui()
    elif mode == "staff":
        tab = find_clickable_by_text(root, ["Staff"])
        if tab:
            adb("shell", "input", "tap", str(tab[0]), str(tab[1]))
            root, edits = wait_for_stable_ui()

    if len(edits) < 2:
        raise RuntimeError(f"crm_login: expected >=2 EditText fields, found {len(edits)}")

    # 1. Focus & fill Email field (must NOT be password=true)
    email_field = next((e for e in edits if not e["password"]), edits[0])
    focus_and_clear(email_field["cx"], email_field["cy"])
    _, post_tap_edits = wait_for_stable_ui()
    focused_email = [e for e in post_tap_edits if e["focused"] and not e["password"]]
    if not focused_email:
        # Re-tap on stabilized coordinates if keyboard animation shifted focus
        stabilized_email = next((e for e in post_tap_edits if not e["password"]), None)
        if not stabilized_email:
            raise RuntimeError("crm_login: aborting — no non-password EditText available for email")
        focus_and_clear(stabilized_email["cx"], stabilized_email["cy"])
        _, post_tap_edits = wait_for_stable_ui()
        if not any(e["focused"] and not e["password"] for e in post_tap_edits):
            raise RuntimeError("crm_login: aborting — email EditText failed focus verification")
    adb("shell", "input", "text", escape_adb_text(email))

    # 2. Stabilize UI after email entry, tap Password field, and verify focus + password=true
    _, edits_after_email = wait_for_stable_ui()
    pw_candidates = [e for e in edits_after_email if e["password"]]
    if not pw_candidates:
        raise RuntimeError("crm_login: aborting — no password=true EditText found")
    pw_field = pw_candidates[-1]
    focus_and_clear(pw_field["cx"], pw_field["cy"])

    _, edits_before_pw = wait_for_stable_ui()
    focused_pw = [e for e in edits_before_pw if e["focused"] and e["password"]]
    if not focused_pw:
        # One re-tap on stabilized coordinates if keyboard shifted
        pw_retry = [e for e in edits_before_pw if e["password"]]
        if not pw_retry:
            raise RuntimeError("crm_login: aborting — no password=true EditText after stabilization")
        focus_and_clear(pw_retry[-1]["cx"], pw_retry[-1]["cy"])
        _, edits_before_pw = wait_for_stable_ui()
        focused_pw = [e for e in edits_before_pw if e["focused"] and e["password"]]
        if not focused_pw:
            raise RuntimeError("crm_login: aborting — focused field is not password=true")

    adb("shell", "input", "text", escape_adb_text(password))

    # 3. Dismiss soft keyboard if shown, stabilize, and tap Sign In
    kb = adb("shell", "dumpsys", "input_method").stdout or ""
    if "mInputShown=true" in kb:
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        time.sleep(0.5)

    root, _ = wait_for_stable_ui()
    btn = find_clickable_by_text(root, ["Sign In as Admin", "Sign In as Staff", "Sign In as Client", "Sign In", "Login", "Log In", "Continue"])
    if not btn:
        raise RuntimeError("crm_login: could not find Sign In button")
    adb("shell", "input", "tap", str(btn[0]), str(btn[1]))
    time.sleep(4)


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("admin", "staff", "invalid"):
        sys.exit("Usage: python3 scripts/android/crm_login.py <admin|staff|invalid>")

    mode = sys.argv[1]
    email, password = load_credentials(mode)
    if not email or not password:
        sys.exit(f"crm_login: missing credentials for mode '{mode}'")

    perform_login(mode, email, password)
    print(f"crm_login: submitted {mode} login")


if __name__ == "__main__":
    main()
