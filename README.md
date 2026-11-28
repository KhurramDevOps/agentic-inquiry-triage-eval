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

1. **Webhook Trigger (`POST /webhook-test/aanchal-boutique-ai`):** Accepts incoming JSON payloads containing `customer_name` and `inquiry` fields from web forms or API clients.
2. **Deterministic Validation Gate (`If` Node):** Checks that both `customer_name` and `inquiry` are non-empty strings before invoking the LLM—preventing wasted API tokens and catching empty or malformed payloads early.
3. **AI Agent Node (Groq Chat Model):** Uses `qwen/qwen3.8-27b` at `temperature: 0.1` with a strict system prompt to classify inquiries into a 5-category taxonomy and output a deterministic JSON schema (`category`, `confidence`, `urgency`, `summary`).
4. **Dual-Branch Persistence (`Code` + `Read/Write Files from Disk`):**

- **Success Branch:** Strips markdown fences if present, parses the model output, attaches metadata (`status: "SUCCESS"`, ISO timestamp, original payload), and writes timestamped JSON records (`success_<timestamp>.json`) to `output/`.
- **Error Branch:** Captures invalid or missing fields, logs the rejection reason (`status: "ERROR"`), and writes diagnostic JSON records (`error_<timestamp>.json`) to `output/`.

---

## Classification Taxonomy

| Category              | Scope & Trigger Examples                                                                       |
| --------------------- | ---------------------------------------------------------------------------------------------- |
| **Custom Order**      | Bespoke bridal/party tailoring, custom measurements, fabric modifications, embroidery requests |
| **Stock Inquiry**     | Product availability, specific size stock checks, restock timelines, color variations          |
| **Shipping Status**   | Tracking numbers, order dispatch confirmation, courier delays, delivery estimates              |
| **Return & Exchange** | Size exchanges, damaged parcel reports, refund policies, return pickups                        |
| **General Inquiry**   | Boutique operating hours, physical store location, pricing tiers, general policy questions     |

---

## Repository Structure

```text
agentic-inquiry-triage-eval/
├── Agentic_Inquiry_Triage_Pipeline.json   # Exported n8n workflow definition
├── output/                                # Generated success & error JSON logs
├── test_result_screenshots/               # Visual proof of n8n execution & Postman tests
└── README.md                              # Project documentation & setup guide

```

---

## Local Setup & Execution

### Prerequisites

- **Node.js** (v18+ recommended)
- **Groq API Key** (free tier from [console.groq.com](https://console.groq.com))
- **Postman** (or `curl`) for webhook testing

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

### 3. Test via `curl` or Postman

**Valid Payload Test:**

```bash
curl -X POST http://localhost:5678/webhook-test/aanchal-boutique-ai \
  -H "Content-Type: application/json" \
  -d '{"customer_name": "Ayesha Khan", "inquiry": "Can you stitch the emerald velvet bridal lehenga in custom measurements with extra zari work?"}'

```

**Malformed Payload Test (Triggers Error Branch):**

```bash
curl -X POST http://localhost:5678/webhook-test/aanchal-boutique-ai \
  -H "Content-Type: application/json" \
  -d '{}'

```

---

## Verification & Test Summary (Task 1)

- **5/5 Valid Category Tests Passed:** Verified accurate classification and structured JSON disk persistence across `Custom Order`, `Stock Inquiry`, `Shipping Status`, `Return & Exchange`, and `General Inquiry` payloads.
- **Error Branch Verified:** Tested empty JSON (`{}`) and missing `inquiry` strings; confirmed clean routing to the error logger without invoking the LLM node.
- **Visual Proof:** Execution logs and Postman responses are archived in `test_result_screenshots/`.

---

## Roadmap

- **Task 1 (Completed):** Webhook ingestion, deterministic input validation, Groq AI Agent classification, and dual-branch JSON logging.
- **Task 2 (Upcoming):** 20-sample synthetic evaluation dataset (`CSV`) and automated Python accuracy/latency scoring harness.
- **Task 3 (Upcoming):** Production hardening, retry handling, and deployment safety guidelines.

---

**Author:** Muhammad Khurram Shahzad
