# Agentic Inquiry Triage & Evaluation Pipeline

An automated, webhook-driven AI triage pipeline built with **n8n** and **Groq LLM inference** to ingest, validate, classify, and log incoming customer support inquiries. Designed initially for high-volume retail operations (**Aanchal Boutique**), the architecture eliminates manual triage bottlenecks by routing valid requests into structured JSON classification logs while isolating malformed inputs into a dedicated error-handling branch.

---

## Architecture Overview

```text
                      ┌──► [AI Agent (Groq LLM)] ──► [Build Success Log] ──► [Save Success JSON]
[Webhook (POST)] ──► [If: Payload Valid?]
                      └──► [Build Error Log] ──────────────────────────────► [Save Error JSON]

```

### Key Components

1. **Webhook Trigger (`POST /webhook/aanchal-boutique-ai`):** Accepts incoming JSON payloads containing `customer_name` and `inquiry` fields from web forms or API clients.
2. **Deterministic Validation Gate (`If` Node):** Checks that both `customer_name` and `inquiry` are non-empty strings before invoking the LLM—preventing wasted API tokens and catching empty or malformed payloads early.
3. **AI Agent Node (Groq Chat Model):** Uses `qwen/qwen3.8-27b` at `temperature: 0.1` with a strict system prompt to classify inquiries into a 5-category taxonomy and output a deterministic JSON schema (`category`, `confidence`, `urgency`, `summary`).
4. **Dual-Branch Persistence (`Code` + `Read/Write Files from Disk`):**
* **Success Branch:** Strips markdown fences if present, parses the model output, attaches metadata (`status: "SUCCESS"`, ISO timestamp, original payload), and writes timestamped JSON records (`success_<timestamp>.json`) to `output/`.
* **Error Branch:** Captures invalid or missing fields, logs the rejection reason (`status: "ERROR"`), and writes diagnostic JSON records (`error_<timestamp>.json`) to `output/`.



---

## Classification Taxonomy

| Category | Scope & Trigger Examples |
| --- | --- |
| **Custom Order** | Bespoke bridal/party tailoring, custom measurements, fabric modifications, embroidery requests |
| **Stock Inquiry** | Product availability, specific size stock checks, restock timelines, color variations |
| **Shipping Status** | Tracking numbers, order dispatch confirmation, courier delays, delivery estimates |
| **Return & Exchange** | Size exchanges, damaged parcel reports, refund policies, return pickups |
| **General Inquiry** | Boutique operating hours, physical store location, pricing tiers, general policy questions |

---

## Repository Structure

```text
agentic-inquiry-triage-eval/
├── Agentic_Inquiry_Triage_Pipeline.json   # Exported n8n workflow definition
├── data/
│   └── eval_dataset.csv                   # 20-sample synthetic ground-truth evaluation dataset
├── evaluate.py                            # Automated Python evaluation & mismatch logging harness
├── mismatches.log                         # Generated audit log of misclassified inquiries
├── output/                                # Timestamped JSON logs & evaluation_results.csv
├── test_result_screenshots/               # Visual proof of n8n execution, Postman & eval runs
├── requirements.txt                       # Python dependencies (pandas, requests)
└── README.md                              # Project documentation & setup guide

```

---

## Local Setup & Execution (n8n Workflow)

### Prerequisites

* **Node.js** (v18+ recommended) & **Python** (v3.10+ recommended)
* **Groq API Key** (free tier from [console.groq.com](https://console.groq.com))
* **Postman** (or `curl`) for single-request webhook testing

### 1. Start n8n with Local Output Directory Access

```bash
git clone [https://github.com/KhurramDev0ps/agentic-inquiry-triage-eval.git](https://github.com/KhurramDev0ps/agentic-inquiry-triage-eval.git)
cd agentic-inquiry-triage-eval
mkdir -p output
N8N_RESTRICT_FILE_ACCESS_TO="\$PWD/output" npx n8n

```

### 2. Import & Configure Workflow

1. Open `http://localhost:5678` in your browser.
2. Click **Add Workflow** → **Import from File** and select `Agentic_Inquiry_Triage_Pipeline.json`.
3. Open the **Groq Chat Model** sub-node and add your Groq API credentials.
4. **Important (Hardcoded Local Paths):** Both **Save Success JSON** and **Save Error JSON** currently reference `/Users/mac/agentic-inquiry-triage-eval/output/...` — update the file path in **both** nodes to match your own local directory before running.
5. Toggle the workflow **Active / Publish** so the production webhook (`POST /webhook/aanchal-boutique-ai`) is ready for batch requests.

### 3. Single-Request Test via `curl` or Postman

**Valid Payload Test:**

```bash
curl -X POST http://localhost:5678/webhook/aanchal-boutique-ai \
  -H "Content-Type: application/json" \
  -d '{"customer_name": "Ayesha Khan", "inquiry": "Can you stitch the emerald velvet bridal lehenga in custom measurements with extra zari work?"}'

```

**Malformed Payload Test (Triggers Error Branch):**

```bash
curl -X POST http://localhost:5678/webhook/aanchal-boutique-ai \
  -H "Content-Type: application/json" \
  -d '{}'

```

---

## Automated Evaluation Harness (Task 2)

To benchmark classification accuracy and latency deterministically, `evaluate.py` iterates through all 20 synthetic customer inquiries in `data/eval_dataset.csv`, sends each payload to the active n8n webhook (`POST /webhook/aanchal-boutique-ai`), compares the predicted category against `expected_category`, and outputs `mismatches.log` plus `output/evaluation_results.csv`.

### Running the Evaluation Suite

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 evaluate.py

```

### Benchmark Results

* **Dataset Size:** 20 synthetic customer inquiries (4 per category across all 5 classes)
* **Classification Accuracy:** **100.0% (20/20 matched)**
* **Mismatches Recorded:** `0` (verified in `mismatches.log`)
* **End-to-End Latency:** ~350 ms – 635 ms per webhook request via Groq (`qwen/qwen3.8-27b`, `temperature: 0.1`)

---

## Verification & Test Summary

* **Task 1 (Pipeline & Routing):** Verified 5/5 category classifications and deterministic `If` gate error branching (`{}` and empty inquiry payloads) in Postman.
* **Task 2 (Evaluation Harness):** Executed automated 20-case batch evaluation (`evaluate.py`), achieving **100.0% accuracy** with zero mismatches logged in `mismatches.log`.
* **Visual Proof:** Execution logs, Postman responses, and terminal benchmark summaries are archived in `test_result_screenshots/`.

---

## Roadmap

* **Task 1 (Completed):** Webhook ingestion, deterministic input validation, Groq AI Agent classification, and dual-branch JSON logging.
* **Task 2 (Completed):** 20-sample synthetic evaluation dataset (`CSV`) and automated Python accuracy/latency scoring harness (`evaluate.py` + `mismatches.log`).
* **Task 3 (Upcoming):** Production hardening, retry handling, and deployment safety guidelines.

---

**Author:** Muhammad Khurram Shahzad
