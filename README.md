# Agentic Inquiry Triage & Evaluation Pipeline

An automated, webhook-driven AI triage pipeline built with **n8n** and **Groq LLM inference** to ingest, validate, classify, and log incoming customer support inquiries for **Aanchal Boutique**. The system eliminates manual triage bottlenecks by routing valid requests into structured JSON classification logs while isolating malformed or oversized inputs into a dedicated error-handling branch.

* **2-Minute End-to-End Demo Video:** [Watch Demo on Google Drive](https://drive.google.com/file/d/17tojHSOrG4huQhx0wtqIt7IaQ5ByHeEH/view?usp=sharing)

---

## Architecture Overview

```text
                      ┌──► [AI Agent (Groq LLM)] ──► [Build Success Log] ──► [Save Success JSON]
[Webhook (POST)] ──► [If: Payload Valid?]
                      └──► [Build Error Log] ──────────────────────────────► [Save Error JSON]

```

### Key Components

1. **Webhook Trigger (`POST /webhook/aanchal-boutique-ai`):** Accepts incoming JSON payloads containing `customer_name` and `inquiry` fields from web forms or API clients.
2. **Input Sanitization & Validation Gate (`If` Node):** Enforces three deterministic checks before invoking the LLM:
* `customer_name` is non-empty
* `inquiry` is non-empty
* `inquiry.length <= 500` characters (blocks oversized payloads, prompt-injection padding, and token exhaustion attacks)


3. **AI Agent Node (Groq Chat Model):** Uses `qwen/qwen3.8-27b` at `temperature: 0.1` with a strict system prompt to classify inquiries into a 5-category taxonomy and output a deterministic JSON schema (`category`, `confidence`, `urgency`, `summary`).
4. **Dual-Branch Persistence (`Code` + `Read/Write Files from Disk`):**
* **Success Branch:** Strips markdown fences if present, parses the model output, attaches metadata (`status: "SUCCESS"`, ISO timestamp, original payload), and writes timestamped JSON records (`success_<timestamp>.json`) to `output/`.
* **Error Branch:** Captures missing fields or inquiries exceeding 500 characters, logs the rejection reason (`status: "ERROR"`), and writes diagnostic JSON records (`error_<timestamp>.json`) to `output/`.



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
├── Agentic_Inquiry_Triage_Pipeline.json   # Exported n8n workflow definition (with 500-char gate)
├── data/
│   └── eval_dataset.csv                   # 20-sample synthetic ground-truth evaluation dataset
├── evaluate.py                            # Automated Python evaluation & mismatch logging harness
├── mismatches.log                         # Generated audit log of misclassified inquiries
├── output/                                # Timestamped JSON logs & evaluation_results.csv
├── test_result_screenshots/               # Visual proof of n8n execution, Postman & eval runs
├── requirements.txt                       # Python dependencies (pandas, requests)
└── README.md                              # Project handover, deployment & safety documentation

```

---

## Hosting & Deployment Guide (Handover Instructions)

### Prerequisites

* **Docker** (recommended for production hosting) or **Node.js** (v18+ for local development)
* **Python** (v3.10+)
* **Groq API Key** from [console.groq.com](https://console.groq.com)

### Option A: Production Self-Hosting with Docker (Recommended)

1. **Clone the repository and prepare the local output directory:**
```bash
git clone [https://github.com/KhurramDev0ps/agentic-inquiry-triage-eval.git](https://github.com/KhurramDev0ps/agentic-inquiry-triage-eval.git)
cd agentic-inquiry-triage-eval
mkdir -p output

```


2. **Start n8n with persistent storage and restricted file-system access:**
```bash
docker run -d --name aanchal-n8n \
  -p 5678:5678 \
  -e N8N_RESTRICT_FILE_ACCESS_TO="/files" \
  -e N8N_WEBHOOK_URL="http://localhost:5678/" \
  -v n8n_data:/home/node/.n8n \
  -v "\$PWD/output:/files" \
  n8nio/n8n:stable

```


3. **Import & Configure the Workflow:**
* Open `http://localhost:5678`, create the owner account, and import `Agentic_Inquiry_Triage_Pipeline.json`.
* Open **Groq Chat Model** and attach your Groq API credential.
* Update the output file paths in **Save Success JSON** and **Save Error JSON** from `/Users/mac/agentic-inquiry-triage-eval/output/...` to `/files/success_{{ $now.toMillis() }}.json` and `/files/error_{{ $now.toMillis() }}.json`.
* Toggle the workflow **Active / Publish** to enable `POST /webhook/aanchal-boutique-ai`.



### Option B: Local Development Setup (`npx`)

```bash
git clone [https://github.com/KhurramDev0ps/agentic-inquiry-triage-eval.git](https://github.com/KhurramDev0ps/agentic-inquiry-triage-eval.git)
cd agentic-inquiry-triage-eval
mkdir -p output
N8N_RESTRICT_FILE_ACCESS_TO="\$PWD/output" npx n8n

```

*(Update **Save Success JSON** and **Save Error JSON** to point to your local `$PWD/output/` directory before activating the workflow.)*

### Running the Automated Evaluation Harness

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 evaluate.py

```

---

## AI Limitations, Hallucination Risks & "Do Not Use" Policy

### 1. Hallucination Tendency on Rare or Uncatalogued Boutique Items

* **Root Cause:** The classification agent (`qwen/qwen3.8-27b`) operates purely on natural-language classification prompts and has **no live connection** to Aanchal Boutique's ERP, inventory database, or SKU catalog.
* **Observed Behavior:** When customers inquire about rare, heritage, discontinued, or uncatalogued boutique items (e.g., *"pure Banarasi kimkhab jamawar gharara with antique mukesh work"*), the model still assigns a category with a high self-reported `confidence` score (`0.90+`) and summarizes the request as a standard boutique item rather than flagging that the product cannot be verified.
* **Mitigation:** Treat `confidence` strictly as a **routing signal**, never as factual verification of product existence, fabric availability, or pricing.

### 2. Explicit "Do Not Use" Boundaries

* **Do Not Use for Automated Stock or Price Commitments:** Never expose the raw LLM output directly to customers as confirmation that a rare or custom item is in stock or available at a specific price.
* **Do Not Use for Autonomous Refunds or Financial Approvals:** All `Return & Exchange` and `Custom Order` outputs must be reviewed by human staff before issuing refunds, payment links, or tailoring guarantees.
* **Do Not Use for Sensitive PII or Payment Data:** Do not send credit card numbers, national IDs, or medical/sensitive personal details through this webhook; payloads are persisted in plain-text JSON logs under `output/`.
* **Do Not Bypass the 500-Character Sanitization Limit:** Raising or removing the `inquiry.length <= 500` guard exposes the Groq endpoint to token exhaustion and oversized prompt-injection payloads.

---

## Verification & Evaluation Summary

* **Task 1 (Pipeline & Dual-Branch Routing):** Verified 5/5 category classifications and deterministic `If` gate error branching in Postman.
* **Task 2 (Evaluation Harness):** Executed automated 20-case batch evaluation (`evaluate.py` against `data/eval_dataset.csv`), achieving **100.0% accuracy (20/20 matched)** with `0` mismatches in `mismatches.log` (~350–635 ms latency per request).
* **Task 3 (Security Hardening & Handover):** Verified rejection of `>500`-character payloads into `error_*.json` without LLM invocation, documented AI hallucination boundaries, and published the [2-Minute Demo Video](https://drive.google.com/file/d/17tojHSOrG4huQhx0wtqIt7IaQ5ByHeEH/view?usp=sharing).

---

**Author:** Muhammad Khurram Shahzad
