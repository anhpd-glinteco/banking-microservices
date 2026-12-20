#!/usr/bin/env python3
"""Initialize and verify two disposable users in the localhost defense stack only."""

import argparse
import fcntl
import json
import os
import re
import runpy
import secrets
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode

DeploymentRun = runpy.run_path(Path(__file__).with_name("th8-acceptance.py"))["DeploymentRun"]
ROLES = ("alice", "bob")


class DemoError(RuntimeError):
    """A message safe to show in the launcher."""


def save_state(path, state):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(state, f)
            f.flush()
            os.fsync(f.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def credentials():
    suffix = secrets.token_hex(5)
    return {role: {"username": f"demo_{role}_{suffix}",
                   "password": "Bank-" + secrets.token_hex(7) + "!7"} for role in ROLES}


def verify_state(state):
    try:
        for role in ROLES:
            user = state["users"][role]
            if not re.fullmatch(f"demo_{role}_[0-9a-f]{{10}}", user["username"]):
                raise ValueError()
            if not re.fullmatch(r"Bank-[0-9a-f]{14}!7", user["password"]):
                raise ValueError()
        if type(state["prepared"]) is not bool:
            raise ValueError()
    except (KeyError, TypeError, ValueError) as error:
        raise DemoError("Demo credentials file is invalid; no accounts were changed.") from error


def prepare_user(run, role, user, *, create):
    login_path = "/api/accounts/login"
    response = run._request("POST", login_path, base=run.frontend, body=user)
    if response.status in (400, 401, 404) and create:
        email = user["username"] + "@example.invalid"
        otp_request = run._request("POST", "/api/accounts/otp/generate?" + urlencode({"email": email}))
        if otp_request.status != 200:
            raise DemoError(f"Could not request a demo OTP (HTTP {otp_request.status}).")
        otp = run._otp_for(email)
        register = run._request("POST", "/api/accounts/users/register-with-otp", body={
            **user, "fullName": f"Demo {role.title()}", "email": email, "otp": otp,
        })
        if register.status != 200:
            raise DemoError(f"Could not create the demo user (HTTP {register.status}).")
        response = run._request("POST", login_path, base=run.frontend, body=user)
    if (response.status != 200 or not isinstance(response.body, dict)
            or not response.body.get("accessToken")):
        raise DemoError(f"Could not verify demo login through the web gateway (HTTP {response.status}).")
    account = response.body.get("account")
    if (not isinstance(account, dict) or type(account.get("id")) is not int or account["id"] < 1
            or not account.get("accountNumber")):
        raise DemoError("Demo login did not return the expected account.")
    return account


def run_seed(run, path):
    lock = path.with_suffix(".lock")
    with lock.open("a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if path.exists():
            state = json.loads(path.read_text(encoding="utf-8"))
        else:
            state = {"users": credentials(), "prepared": False}
            save_state(path, state)
        verify_state(state)
        accounts = {role: prepare_user(run, role, state["users"][role], create=not state["prepared"]) for role in ROLES}
        if accounts["alice"]["id"] == accounts["bob"]["id"]:
            raise DemoError("The two demo accounts must be different.")
        if not state["prepared"]:
            # Fund only the verified demo account, on the defense Compose project.
            account_id = accounts["alice"]["id"]
            run._mysql(f"UPDATE accounts SET balance = 50000000.00 WHERE id = {account_id};", "bank_account")
            actual = run._mysql(f"SELECT balance FROM accounts WHERE id = {account_id};", "bank_account")
            if actual != "50000000.00":
                raise DemoError("Could not verify the demo starting balance.")
            state["prepared"] = True
            save_state(path, state)
        return state["users"], accounts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--quiet", action="store_true", help="Do not print demo credentials.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.env_file.name != ".env" or args.env_file.parent.name != "defense":
        parser.error("Only the dedicated defense run is supported.")
    os.umask(0o077)
    try:
        run = DeploymentRun(SimpleNamespace(env_file=args.env_file, project_name="bank-th8-defense",
                                            output_directory=args.env_file.parent, compose_file=str(root/"compose.th8.yml")))
        if run.run_id != "defense" or run.environment["FRONTEND_HOST_PORT"] != "25173":
            raise DemoError("The saved configuration does not match the demo launcher.")
        run._wait_registered(2)
        run._wait_account_route()
        if run._request("GET", "/", base=run.frontend).status != 200:
            raise DemoError("The demo web page did not respond.")
        users, accounts = run_seed(run, args.env_file.parent / "demo-users.json")
        print("Ready: two demo accounts verified through the web gateway.")
        if not args.quiet:
            print("Login as Demo Alice. Send 100000 VND to Demo Bob.")
            print(f"Username: {users['alice']['username']}")
            print(f"Password: {users['alice']['password']}")
            print(f"Recipient (Bob): {accounts['bob']['accountNumber']}")
    except (AssertionError, TimeoutError, OSError, ValueError, RuntimeError, KeyError) as error:
        # Do not echo server response bodies, database commands, or generated passwords.
        if isinstance(error, DemoError):
            print(error, file=sys.stderr)
        else:
            print("Demo could not verify its accounts. Check the local stack, then retry.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
