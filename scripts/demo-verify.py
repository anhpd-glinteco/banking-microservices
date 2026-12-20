#!/usr/bin/env python3
"""CI only: verify the disposable defense fixture through the same web endpoint."""
import argparse
import json
import runpy
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

load = runpy.run_path(Path(__file__).with_name("demo-seed.py"), run_name="demo_seed")
DeploymentRun = load["DeploymentRun"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("expected_balance", type=Decimal)
    parser.add_argument("--transfer", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    run = DeploymentRun(SimpleNamespace(env_file=args.config, project_name="bank-th8-defense",
                                        output_directory=args.config.parent, compose_file=str(root/"compose.th8.yml")))
    if run.run_id != "defense":
        raise SystemExit("Only use the isolated defense demo.")
    cfg = json.loads((args.config.parent/"demo-users.json").read_text(encoding="utf-8"))
    for role in ("alice", "bob"):
        result = run._request("POST", "/api/accounts/login", base=run.frontend, body=cfg["users"][role])
        run._require(result.status == 200 and result.body.get("accessToken"), "Demo web login failed.")
        account = result.body["account"]
        run.accounts[role] = {"id": account["id"], "number": account["accountNumber"],
                              "token": result.body["accessToken"]}
    before = [
        Decimal(run._mysql(f"SELECT balance FROM accounts WHERE id={int(a['id'])};", "bank_account"))
        for a in run.accounts.values()
    ]
    run._require(before[0] == args.expected_balance, "Demo Alice balance is not the expected amount.")
    if args.transfer:
        run._transfer(100000, frontend=True)
        after = [Decimal(run._mysql(f"SELECT balance FROM accounts WHERE id={int(a['id'])};", "bank_account"))
                 for a in run.accounts.values()]
        run._require(after == [before[0] - 100000, before[1] + 100000], "Demo transfer balance delta is wrong.")
        print("PASS: GUI endpoint, both logins, transfer via frontend proxy, final balances, History.")
    else:
        print("PASS: both logins and the expected persisted balance.")


if __name__ == "__main__":
    main()
