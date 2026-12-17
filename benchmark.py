
"""
TokenLab V2 - LLM Cost Optimisation Study
Developer: Ahmad Muntaja Zubair
AgenticX Internship - Project 03
"""

import argparse
import csv
import json
import random
import re
import time
import urllib.request

from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent

TEAMS = {
    "billing": ["invoice", "refund", "payment"],
    "access": ["password", "login", "account"],
    "technical": ["crash", "error", "bug"],
    "delivery": ["shipment", "tracking", "parcel"]
}

STAGES = [
    "Baseline",
    "Prompt Shortening",
    "Exact-Match Caching",
    "Rule-Based Routing"
]

BASELINE_PROMPT = (
    "You are a customer support ticket classifier. "
    "Read the ticket carefully and identify its primary issue. "
    "Assign it to the appropriate department. "
    "Billing handles invoices, refunds and payments. "
    "Access handles passwords, login and account issues. "
    "Technical handles crashes, errors and bugs. "
    "Delivery handles shipments, tracking and parcels. "
    "Ignore unrelated secondary topics. "
    "Return exactly one label: billing, access, technical, delivery."
)

SHORT_PROMPT = (
    "Classify primary issue. Ignore unrelated topics. "
    "invoice/refund/payment=billing; "
    "password/login/account=access; "
    "crash/error/bug=technical; "
    "shipment/tracking/parcel=delivery. "
    "Return label only."
)


def dataset():
    rng = random.Random(42)
    rows = []

    openings = [
        "Please help with",
        "I have a problem with",
        "Could you check",
        "Need assistance regarding"
    ]

    for i in range(700):

        label = list(TEAMS)[i % 4]
        word = rng.choice(TEAMS[label])

        text = (
            f"{rng.choice(openings)} "
            f"{word}. Reference {i}."
        )

        if i % 10 == 0:

            other = rng.choice([
                k for k in TEAMS if k != label
            ])

            text += (
                f" Unrelated: "
                f"{rng.choice(TEAMS[other])}."
            )

        rows.append((text, label))

    return rows + rng.choices(rows, k=300)


def call_model(model, ticket, short=False):

    instruction = (
        SHORT_PROMPT if short else BASELINE_PROMPT
    )

    payload = {
        "model": model,
        "prompt": instruction + "\nTicket: " + ticket,
        "stream": False,
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_predict": 12
        }
    }

    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(
        request, timeout=180
    ) as response:

        result = json.load(response)

    raw = result["response"].strip().lower()

    predicted = raw.strip(" \n\t.,:;\"'`*")

    if predicted not in TEAMS:
        predicted = "invalid"

    return (
        predicted,
        result["prompt_eval_count"],
        result["eval_count"]
    )


def rule_route(ticket):

    words = set(
        re.findall(r"\b\w+\b", ticket.lower())
    )

    if words.intersection({
        "not", "unrelated", "but",
        "except", "however", "never"
    }):
        return None

    matches = [
        team
        for team, keywords in TEAMS.items()
        if words.intersection(keywords)
    ]

    if len(matches) == 1:

        if matches[0] in ("billing", "access"):
            return matches[0]

    return None


def save_csv(path, rows):

    if not rows:
        return

    with path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)


def run(model, limit=None):

    tickets = dataset()

    if limit is not None:

        if limit < 8 or limit > 1000:
            raise ValueError(
                "Limit must be between 8 and 1000."
            )

        rng = random.Random(99)

        originals = tickets[:700]

        unique_count = max(4, int(limit * 0.7))

        selected = rng.sample(
            originals, unique_count
        )

        tickets = selected + rng.choices(
            selected,
            k=limit - unique_count
        )

    folder = ROOT / "reports"

    folder.mkdir(exist_ok=True)

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    partial = limit is not None and limit < 1000

    run_folder = folder / run_id

    run_folder.mkdir(exist_ok=True)

    results = []
    summary = []

    print("\nTOKENLAB V2")
    print("Developer: Ahmad Muntaja Zubair")
    print("Model:", model)
    print("Requests per stage:", len(tickets))
    print("Total requests:", len(tickets) * 4)
    print("Partial run:", partial)

    print("\nWarming up model...")

    call_model(
        model,
        "Please help with invoice.",
        False
    )

    for stage in range(4):

        cache = {}
        group = []

        start = time.perf_counter()

        print(
            f"\nStage {stage}: {STAGES[stage]}"
        )

        for i, (ticket, expected) in enumerate(
            tickets, 1
        ):

            request_start = time.perf_counter()

            inp = 0
            out = 0
            route = "model"

            if stage >= 2 and ticket in cache:

                predicted = cache[ticket]
                route = "cache"

            else:

                routed = (
                    rule_route(ticket)
                    if stage == 3
                    else None
                )

                if routed is not None:

                    predicted = routed
                    route = "rule"

                else:

                    predicted, inp, out = call_model(
                        model,
                        ticket,
                        short=(stage >= 1)
                    )

                if stage >= 2 and predicted in TEAMS:

                    cache[ticket] = predicted

            group.append({
                "stage": stage,
                "id": i,
                "ticket": ticket,
                "expected": expected,
                "predicted": predicted,
                "correct": int(predicted == expected),
                "input_tokens": inp,
                "output_tokens": out,
                "total_tokens": inp + out,
                "route": route,
                "elapsed_seconds": (
                    time.perf_counter() - request_start
                )
            })

            interval = 5 if partial else 50

            if i % interval == 0 or i == len(tickets):

                accuracy = (
                    sum(r["correct"] for r in group)
                    / len(group) * 100
                )

                print(
                    f"Stage {stage}: "
                    f"{i}/{len(tickets)} | "
                    f"Accuracy: {accuracy:.2f}%",
                    flush=True
                )

        elapsed = time.perf_counter() - start

        results.extend(group)

        total_tokens = sum(
            r["total_tokens"] for r in group
        )

        accuracy = (
            sum(r["correct"] for r in group)
            / len(group) * 100
        )

        row = {
            "stage": stage,
            "configuration": STAGES[stage],
            "requests": len(group),
            "tokens": total_tokens,
            "input_tokens": sum(
                r["input_tokens"] for r in group
            ),
            "output_tokens": sum(
                r["output_tokens"] for r in group
            ),
            "accuracy": accuracy,
            "correct_requests": sum(
                r["correct"] for r in group
            ),
            "model_calls": sum(
                r["route"] == "model" for r in group
            ),
            "cache_hits": sum(
                r["route"] == "cache" for r in group
            ),
            "rule_matches": sum(
                r["route"] == "rule" for r in group
            ),
            "invalid_predictions": sum(
                r["predicted"] == "invalid"
                for r in group
            ),
            "elapsed_seconds": elapsed,
            "cost_usd": None
        }

        summary.append(row)

        save_csv(
            run_folder / f"stage_{stage}.csv",
            group
        )

        save_csv(
            run_folder / "local_requests.csv",
            results
        )

        (run_folder / "progress.json").write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8"
        )

        print(
            f"\nCompleted: {STAGES[stage]}"
        )

        print(f"Tokens: {total_tokens:,}")
        print(f"Accuracy: {accuracy:.2f}%")
        print(f"Time: {elapsed:.2f}s")

    baseline = summary[0]

    for row in summary:

        row["token_reduction_percent"] = (
            (1 - row["tokens"] / baseline["tokens"])
            * 100
            if baseline["tokens"] else 0
        )

        row["quality_change_pp"] = (
            row["accuracy"] - baseline["accuracy"]
        )

        row["quality_threshold_passed"] = (
            row["accuracy"]
            >= baseline["accuracy"] - 1.0
        )

    eligible = [
        row for row in summary
        if row["quality_threshold_passed"]
    ]

    winner = min(
        eligible,
        key=lambda row: row["tokens"]
    )

    report = {
        "project": "TokenLab V2",
        "developer": "Ahmad Muntaja Zubair",
        "model": model,
        "generated_at": datetime.now().isoformat(),
        "measurement": (
            "Ollama reported tokens, not billed USD"
        ),
        "partial_run": partial,
        "quality_threshold_pp": 1.0,
        "stages": summary,
        "recommendation": {
            "stage": winner["stage"],
            "configuration": winner["configuration"],
            "token_reduction_percent": (
                winner["token_reduction_percent"]
            ),
            "accuracy": winner["accuracy"],
            "quality_change_pp": (
                winner["quality_change_pp"]
            )
        },
        "limitations": [
            "Synthetic support ticket dataset.",
            "Repeated requests favor exact-match caching.",
            "Keyword routing requires validation on fresh traffic.",
            "Accuracy measures correct department labels.",
            "Token savings are not measured monetary savings.",
            "Elapsed time excludes initial model warm-up."
        ]
    }

    save_csv(
        run_folder / "local_summary.csv",
        summary
    )

    (run_folder / "local_summary.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    if not partial:

        save_csv(
            run_folder / "local_requests.csv",
            results
        )

        save_csv(
            run_folder / "local_summary.csv",
            summary
        )

        (run_folder / "local_summary.json").write_text(
            json.dumps(report, indent=2),
            encoding="utf-8"
        )

    print("\nFINAL RESULTS")

    print(
        f"{'Stage':<24}"
        f"{'Tokens':>12}"
        f"{'Accuracy':>12}"
        f"{'Saving':>12}"
    )

    for row in summary:

        print(
            f"{row['configuration']:<24}"
            f"{row['tokens']:>12,}"
            f"{row['accuracy']:>11.2f}%"
            f"{row['token_reduction_percent']:>11.2f}%"
        )

    print("\nRecommended:", winner["configuration"])

    print(
        "Quality change:",
        f"{winner['quality_change_pp']:+.2f} pp"
    )

    print(
        "Token reduction:",
        f"{winner['token_reduction_percent']:.2f}%"
    )

    print("\nReports saved:", run_folder)

    if partial:
        print(
            "Preview only. Full reports were not overwritten."
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model",
        default="qwen2.5:1.5b"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    args = parser.parse_args()

    run(args.model, args.limit)
