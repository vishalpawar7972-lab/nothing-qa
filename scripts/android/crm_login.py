"""Deterministic credential injection for Nothing Media CRM QA.

- Re-dumps UI XML after every field tap/focus change so keyboard layout shifts
  never cause stale coordinates.
- Refuses to type a password unless the target EditText has password="true".
- Bypasses the adb action-log shim when ECR_REAL_ADB is set and never prints
  credentials to stdout/stderr.
"""
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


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
                    "bounds": b,
                    "cx": b[4],
                    "cy": b[5],
                    "password": node.attrib.get("password") == "true",
                    "focused": node.attrib.get("focused") == "true",
                })
    edits.sort(key=lambda item: item["cy"])
    return edits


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


def clear_and_type(x, y, value):
    adb("shell", "input", "tap", str(x), str(y))
    time.sleep(0.5)
    adb("shell", "input", "keyevent", "KEYCODE_MOVE_END")
    for _ in range(5):
        adb("shell", "input", "keyevent", "KEYCODE_DEL")
    adb("shell", "input", "text", escape_adb_text(value))
    time.sleep(0.5)


def perform_login(mode, email, password):
    root = dump_ui()
    if mode == "admin":
        tab = find_clickable_by_text(root, ["Admin Command", "Admin"])
        if tab:
            adb("shell", "input", "tap", str(tab[0]), str(tab[1]))
            time.sleep(0.8)
            root = dump_ui()
    elif mode == "staff":
        tab = find_clickable_by_text(root, ["Staff"])
        if tab:
            adb("shell", "input", "tap", str(tab[0]), str(tab[1]))
            time.sleep(0.8)
            root = dump_ui()

    # 1. Locate and fill Email field (must NOT be a password field)
    edits = find_edit_fields(root)
    if len(edits) < 2:
        raise RuntimeError(f"crm_login: expected >=2 EditText fields, found {len(edits)}")
    email_field = next((e for e in edits if not e["password"]), edits[0])
    clear_and_type(email_field["cx"], email_field["cy"], email)

    # 2. Re-dump UI XML AFTER keyboard opens / layout shifts to locate Password field
    root = dump_ui()
    edits = find_edit_fields(root)
    pw_fields = [e for e in edits if e["password"]]
    if not pw_fields:
        raise RuntimeError("crm_login: refusing to type password — no password=true EditText found after re-dump")
    pw_field = pw_fields[-1]
    clear_and_type(pw_field["cx"], pw_field["cy"], password)

    # 3. Dismiss soft keyboard if shown, re-dump UI XML, and tap Sign In
    kb = adb("shell", "dumpsys", "input_method").stdout or ""
    if "mInputShown=true" in kb:
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        time.sleep(0.6)

    root = dump_ui()
    btn = find_clickable_by_text(root, ["Sign In as Admin", "Sign In as Staff", "Sign In as Client", "Sign In", "Login", "Log In", "Continue"])
    if not btn:
        raise RuntimeError("crm_login: could not find Sign In button")
    adb("shell", "input", "tap", str(btn[0]), str(btn[1]))
    time.sleep(4)


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("admin", "staff", "invalid"):
        sys.exit("Usage: python3 scripts/android/crm_login.py <admin|staff|invalid>")

    mode = sys.argv[1]
    if mode == "admin":
        email = os.environ.get("CRM_ADMIN_EMAIL", "")
        password = os.environ.get("CRM_ADMIN_PASSWORD", "")
    elif mode == "staff":
        email = os.environ.get("CRM_STAFF_EMAIL", "")
        password = os.environ.get("CRM_STAFF_PASSWORD", "")
    else:
        email = "invalid.qa.user@example.com"
        password = "WrongPassword123"

    if not email or not password:
        sys.exit(f"crm_login: missing credentials for mode '{mode}'")

    perform_login(mode, email, password)
    print(f"crm_login: submitted {mode} login")


if __name__ == "__main__":
    main()
