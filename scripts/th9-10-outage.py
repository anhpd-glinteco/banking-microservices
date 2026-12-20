#!/usr/bin/env python3
"""TH9–10 controlled, synthetic Compose outage and recovery checks."""
import argparse
import json
import re
import runpy
import time
import uuid
from decimal import Decimal
from pathlib import Path

DeploymentRun = runpy.run_path(Path(__file__).with_name("th8-acceptance.py"))["DeploymentRun"]


class OutageRun(DeploymentRun):
    def wait(self, predicate, message, timeout=120):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = predicate()
            if value:
                return value
            time.sleep(2)
        raise AssertionError(message)

    def balances(self):
        return [Decimal(self._mysql(f"SELECT balance FROM accounts WHERE id={int(a['id'])};",
                                   "bank_account")) for a in self.accounts.values()]

    def state(self):
        return {"balances": list(map(str, self.balances())),
                "transfer_rows": int(self._mysql("SELECT COUNT(*) FROM transactions;", "bank_transfer")),
                "history_rows": int(self._mysql("SELECT COUNT(*) FROM transaction_history;", "bank_history")),
                "event_offsets": self._kafka_offset()}

    def submit(self, amount):
        a, b = self.accounts["alice"], self.accounts["bob"]
        return self._request("POST", "/api/transfers", token=a["token"], body={
            "fromAccountNumber": a["number"], "toAccountNumber": b["number"], "amount": amount,
            "description": "TH9-10 simulated coursework transfer",
        })

    def completed_during_outage(self, amount):
        submitted = self.submit(amount)
        self._require(submitted.status == 200 and isinstance(submitted.body, dict), "Transfer was not accepted.")
        txn_id = submitted.body["id"]
        def terminal():
            r = self._request("GET", f"/api/transfers/{txn_id}/status", token=self.accounts["alice"]["token"])
            state = r.body.get("status") if r.status == 200 and isinstance(r.body, dict) else None
            self._require(state not in ("FAILED", "COMPENSATED"), "Transfer failed with History down.")
            return state == "SUCCESS"
        self.wait(terminal, "Transfer did not reach SUCCESS.")
        return txn_id

    def account_outage(self):
        self._compose("stop", "account-service-a", "account-service-b")
        self._wait_registered(0)
        before = self.state()
        result = self.submit(1001)
        after = self.state()
        self._require(result.status == 503 and result.elapsed_ms <= 12000, "Expected a bounded 503 without Account.")
        self._require(before == after, "A rejected preflight modified data or published an event.")
        return {"http": result.status, "elapsed_ms": result.elapsed_ms, "before": before, "after": after}

    def account_recovery(self):
        self._tc06()  # Wait for both Account instances from the consumer's perspective.
        before = self.balances()
        txn_id = self._transfer(1000)
        after = self.balances()
        self._require(after == [before[0]-1000, before[1]+1000], "Unexpected recovery balance delta.")
        return {"transaction_id": txn_id, "before": list(map(str, before)), "after": list(map(str, after))}

    def history_outage(self):
        a = self.accounts["alice"]
        reference = self._history(a)
        self._require(reference.status == 200 and isinstance(reference.body, list) and reference.body,
                      "No reference History record.")
        self.previous_ids = {row["id"] for row in reference.body}
        self._compose("stop", "transaction-history-service")
        # Retry only observation GET, never the write. Allow discovery caches to converge.
        def unavailable():
            r = self._history(a)
            return r if r.status == 503 else None
        result = self.wait(unavailable, "Gateway did not report History unavailable.")
        before = self.state()
        self.during_id = self.completed_during_outage(1200)
        after = self.state()
        a_before, b_before = map(Decimal, before["balances"])
        self._require(list(map(Decimal, after["balances"])) == [a_before-1200, b_before+1200],
                      "Unexpected balance change with History down.")
        self._require(after["history_rows"] == before["history_rows"] and
                      after["transfer_rows"] == before["transfer_rows"] + 1, "Unexpected row counts.")
        return {"http": 503, "elapsed_ms": result.elapsed_ms, "transaction_id": self.during_id,
                "before": before, "after": after}

    def history_recovery(self):
        self._compose("start", "transaction-history-service")
        def recovered():
            r = self._history(self.accounts["alice"])
            if r.status != 200 or not isinstance(r.body, list):
                return None
            rows = [row for row in r.body if row["transactionId"] == self.during_id]
            completed = [row for row in rows if row["eventType"] == "TRANSFER_COMPLETED"]
            if not self.previous_ids.issubset({row["id"] for row in r.body}) or not completed:
                return None
            event_ids = [row["eventId"] for row in rows if row.get("eventId")]
            self._require(len(completed) == 1 and len(event_ids) == len(set(event_ids)),
                          "Recovered History includes a duplicate completion or event.")
            return {"http": 200, "transaction_id": self.during_id, "old_rows_retained": len(self.previous_ids),
                    "terminal_completions": 1, "lifecycle_events": len(rows)}
        return self.wait(recovered, "Old and recovered History records were not both observed.")

    def trace(self):
        a, b = self.accounts["alice"], self.accounts["bob"]
        trace_id = str(uuid.uuid4())
        response = self._request("POST", "/api/transfers", token=a["token"], correlation_id=trace_id, body={
            "fromAccountNumber": a["number"], "toAccountNumber": b["number"],
            "amount": 1300, "description": "TH9-10 Correlation ID demo",
        })
        self._require(response.status == 200 and response.headers.get("X-Request-Id") == trace_id,
                      "Gateway response did not return the sent Correlation ID.")
        # Do not persist raw application logs; they may contain unrelated values.
        transfer = self._compose("logs", "--no-color", "--tail", "300", "transfer-service")
        account = self._compose("logs", "--no-color", "--tail", "300", "account-service-a", "account-service-b")
        self._require(f"TH910 transfer request={trace_id} status=200" in transfer, "Transfer trace absent.")
        matches = sum(f"request={trace_id} status=200" in line and "TH7 account request" in line
                      for line in account.splitlines())
        self._require(matches == 2, "Both Account preflight lookups did not log the same Correlation ID.")
        return {"http": response.status, "correlation_id": trace_id, "transfer_match": True, "account_matches": matches}

    def replay(self):
        a, b = self.accounts["alice"], self.accounts["bob"]
        key = str(uuid.uuid4())
        amount = 1301
        body = {"fromAccountNumber": a["number"], "toAccountNumber": b["number"],
                "amount": amount, "description": "TH9-10 repeated intent"}
        before = self.state()

        def submit(payload):
            return self._request("POST", "/api/transfers", token=a["token"], intent_key=key, body=payload)

        first = submit(body)
        self._require(first.status == 200 and isinstance(first.body, dict), "First keyed request failed.")
        txn_id = first.body["id"]
        replay = submit(body)
        self._require(replay.status == 200 and replay.body["id"] == txn_id, "Immediate replay created a second intent.")

        def finished():
            r = self._request("GET", f"/api/transfers/{txn_id}/status", token=a["token"])
            return r.status == 200 and isinstance(r.body, dict) and r.body.get("status") == "SUCCESS"

        self.wait(finished, "Keyed transfer did not reach SUCCESS.")

        def archived():
            r = self._history(a)
            return r.status == 200 and isinstance(r.body, list) and any(
                row["transactionId"] == txn_id and row["eventType"] == "TRANSFER_COMPLETED" for row in r.body)

        self.wait(archived, "History did not record the keyed transfer completion.")
        terminal = self.state()
        repeat = submit(body)
        self._require(repeat.status == 200 and repeat.body["id"] == txn_id
                      and repeat.body["status"] == "SUCCESS", "Terminal replay did not return the original transfer.")
        collision = submit({**body, "amount": amount + 1})
        self._require(collision.status == 409, "Different payload with the same key must return 409.")
        self._require(terminal == self.state(), "Replay or collision changed ledger rows, balances or offsets.")
        self._require(terminal["transfer_rows"] == before["transfer_rows"] + 1, "Expected only one transfer row.")
        a_before, b_before = map(Decimal, before["balances"])
        self._require(list(map(Decimal, terminal["balances"])) == [a_before-amount, b_before+amount],
                      "The keyed transfer did not change each balance exactly once.")
        return {"transaction_id": txn_id, "immediate_replay_state": replay.body["status"],
                "terminal_replay_http": repeat.status, "changed_payload_http": collision.status,
                "transfer_rows_added": 1}

    def run(self):
        cases = [
            ("SETUP", "Healthy fixture and two synthetic accounts", self.setup),
            ("BANK-10", "Account outage", self.account_outage),
            ("BANK-12", "Account recovery", self.account_recovery),
            ("BANK-13", "History outage", self.history_outage),
            ("BANK-14", "History recovery", self.history_recovery),
            ("BANK-09", "Repeat the same transfer intent before and after terminal state", self.replay),
            ("BANK-16", "Correlation ID through Transfer and Account", self.trace),
        ]
        try:
            for test_id, title, action in cases:
                self._case(test_id, title, action)
        except Exception:
            return 1
        finally:
            path = self.output_directory / "e2e-summary.json"
            report = json.loads(path.read_text(encoding="utf-8"))
            report["result"] = "PASS" if len(self.cases) == len(cases) and all(
                c["result"] == "PASS" for c in self.cases) else "FAIL"
            report["not_run"] = [case[0] for case in cases[len(self.cases):]]
            path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return 0

    def setup(self):
        self._startup()
        self._notification_and_health()
        self._transfer(1000)  # Establish a non-empty history on a currently working stack.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("env-file", "compose-file", "project-name", "output-directory"):
        parser.add_argument("--" + arg, required=True)
    args = parser.parse_args()
    if Path(args.compose_file).name != "compose.th8.yml" or not re.fullmatch(
        r"bank-th8-th910-[a-z0-9][a-z0-9-]{0,29}", args.project_name
    ):
        parser.error("Use a disposable th910-* run, not the defense stack.")
    output = Path(args.output_directory)
    output.mkdir(parents=True, exist_ok=False)
    run = OutageRun(args)
    if args.project_name != f"bank-th8-{run.run_id}":
        parser.error("Run ID does not match project name.")
    # Check the real target before the first outage. No service stop unless setup passes.
    return run.run()


if __name__ == "__main__":
    raise SystemExit(main())
