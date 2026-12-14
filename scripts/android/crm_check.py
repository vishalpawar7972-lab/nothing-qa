"""Deterministic validation checks for Nothing Media CRM QA."""
import argparse
import json
import sys


def check_balance_math(total: float, paid: float, reported_due: float):
    expected_due = max(0.0, round(total - paid, 2))
    ok = abs(expected_due - round(reported_due, 2)) < 0.01
    return {
        "check": "balance_math",
        "pass": ok,
        "total": total,
        "paid": paid,
        "expected_due": expected_due,
        "reported_due": reported_due,
    }


def check_overpayment(remaining: float, payment: float, accepted: bool):
    # Overpayments (> remaining) and non-positive payments (<= 0) must be rejected
    should_accept = 0 < payment <= remaining
    ok = accepted == should_accept
    return {
        "check": "overpayment_validation",
        "pass": ok,
        "remaining": remaining,
        "payment": payment,
        "expected_accepted": should_accept,
        "actual_accepted": accepted,
    }


def main():
    parser = argparse.ArgumentParser(description="Deterministic CRM QA validation checks")
    sub = parser.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("balance")
    b.add_argument("--total", type=float, required=True)
    b.add_argument("--paid", type=float, required=True)
    b.add_argument("--reported-due", type=float, required=True)

    o = sub.add_parser("overpayment")
    o.add_argument("--remaining", type=float, required=True)
    o.add_argument("--payment", type=float, required=True)
    o.add_argument("--accepted", action="store_true")

    args = parser.parse_args()
    if args.cmd == "balance":
        res = check_balance_math(args.total, args.paid, args.reported_due)
    else:
        res = check_overpayment(args.remaining, args.payment, args.accepted)

    print(json.dumps(res))
    if not res["pass"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
