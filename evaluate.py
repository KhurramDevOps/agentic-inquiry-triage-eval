import json
import time
from datetime import datetime
import pandas as pd
import requests

WEBHOOK_URL = "http://localhost:5678/webhook/aanchal-boutique-ai"
DATASET_PATH = "data/eval_dataset.csv"
MISMATCH_LOG_PATH = "mismatches.log"
RESULTS_CSV_PATH = "output/evaluation_results.csv"


def extract_predicted_category(response_json: dict) -> str:
    """Extract predicted category from n8n webhook response payload."""
    if isinstance(response_json, list) and len(response_json) > 0:
        response_json = response_json[0]

    if not isinstance(response_json, dict):
        return "INVALID_RESPONSE"

    # Case 1: Response from 'Build Success Log' node
    if "classification" in response_json and isinstance(response_json["classification"], dict):
        return str(response_json["classification"].get("category", "MISSING_CATEGORY")).strip()

    # Case 2: Direct category field
    if "category" in response_json:
        return str(response_json["category"]).strip()

    # Case 3: Raw AI Agent string output
    if "output" in response_json:
        raw = str(response_json["output"]).replace("```json", "").replace("```", "").strip()
        try:
            parsed = json.loads(raw)
            return str(parsed.get("category", "MISSING_CATEGORY")).strip()
        except json.JSONDecodeError:
            return "PARSE_ERROR"

    return "UNKNOWN_SCHEMA"


def run_evaluation():
    df = pd.read_csv(DATASET_PATH)
    total = len(df)
    correct = 0
    mismatches = []
    records = []

    print(f"Starting evaluation of {total} inquiries against {WEBHOOK_URL}...\n")

    for _, row in df.iterrows():
        case_id = row["id"]
        customer_name = row["customer_name"]
        inquiry = row["inquiry"]
        expected = str(row["expected_category"]).strip()

        payload = {
            "customer_name": customer_name,
            "inquiry": inquiry,
        }

        start_time = time.time()
        try:
            resp = requests.post(WEBHOOK_URL, json=payload, timeout=30)
            latency_ms = round((time.time() - start_time) * 1000, 1)
            resp.raise_for_status()
            predicted = extract_predicted_category(resp.json())
        except Exception as exc:
            latency_ms = round((time.time() - start_time) * 1000, 1)
            predicted = f"HTTP_ERROR: {exc}"

        is_match = predicted.lower() == expected.lower()
        if is_match:
            correct += 1
            status = "PASS"
        else:
            status = "FAIL"
            mismatches.append(
                {
                    "id": case_id,
                    "customer_name": customer_name,
                    "inquiry": inquiry,
                    "expected": expected,
                    "predicted": predicted,
                }
            )

        print(f"[{status}] ID {case_id:02d} | Expected: {expected:<18} | Predicted: {predicted:<18} ({latency_ms} ms)")

        records.append(
            {
                "id": case_id,
                "customer_name": customer_name,
                "inquiry": inquiry,
                "expected_category": expected,
                "predicted_category": predicted,
                "match": is_match,
                "latency_ms": latency_ms,
            }
        )

        # Brief pause to respect Groq free-tier RPM limits
        time.sleep(1.0)

    accuracy = (correct / total) * 100 if total > 0 else 0.0

    # Save full evaluation breakdown CSV
    pd.DataFrame(records).to_csv(RESULTS_CSV_PATH, index=False)

    # Write mismatches.log for manual review
    with open(MISMATCH_LOG_PATH, "w", encoding="utf-8") as log_file:
        log_file.write(f"=== Aanchal Boutique AI Evaluation Mismatch Log ===\n")
        log_file.write(f"Timestamp : {datetime.now().isoformat()}\n")
        log_file.write(f"Total     : {total} | Correct: {correct} | Mismatches: {len(mismatches)}\n")
        log_file.write(f"Accuracy  : {accuracy:.2f}%\n")
        log_file.write("=" * 55 + "\n\n")

        if not mismatches:
            log_file.write("No mismatches recorded. 100% classification accuracy achieved.\n")
        else:
            for item in mismatches:
                log_file.write(f"Case ID   : {item['id']}\n")
                log_file.write(f"Customer  : {item['customer_name']}\n")
                log_file.write(f"Inquiry   : {item['inquiry']}\n")
                log_file.write(f"Expected  : {item['expected']}\n")
                log_file.write(f"Predicted : {item['predicted']}\n")
                log_file.write("-" * 55 + "\n")

    print("\n" + "=" * 55)
    print(f"EVALUATION SUMMARY")
    print(f"Total Test Cases : {total}")
    print(f"Correct          : {correct}")
    print(f"Mismatches       : {len(mismatches)}")
    print(f"Accuracy: {accuracy:.1f}%")
    print(f"Mismatch log saved to: {MISMATCH_LOG_PATH}")
    print("=" * 55)
    print(f"RUN SUMMARY | Dataset: {DATASET_PATH} | Total: {total} | Correct: {correct} | Accuracy: {accuracy:.1f}%")


if __name__ == "__main__":
    run_evaluation()