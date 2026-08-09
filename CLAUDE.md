# Softbook Project Documentation

**Last Updated**: 2026-05-06  
**Project Status**: Phase 1 — OAuth Integration & Architecture Setup

---

## 1. PROJECT OBJECTIVE

**Goal**: Build an intelligent bookkeeping reconciliation platform that automates multi-entity financial account matching, categorization, and reconciliation—reducing manual bookkeeping work from weeks to hours while maintaining audit-trail compliance.

**Core Value Proposition**:
- Connect to Xero and ingest bank statements, credit card transactions, and payment processor reports
- Apply intelligent vendor-based rules to auto-categorize transactions
- Match bank items to GL entries with confidence scoring
- Flag anomalies and personal vs. business mixing
- Generate audit-ready reconciliation reports for tax filings

**Success Metrics**:
- Successfully reconcile 2022–2026 financial records for Entity A & B
- Achieve 85%+ auto-matching confidence for standard transactions
- Reduce manual reconciliation time by 70%
- Export tax-ready books within 48 hours of month-end

---

## 2. ARCHITECTURE OVERVIEW

### 2.1 System Layers

```
┌─────────────────────────────────────────────────────┐
│         Frontend (Templates/Dashboard)               │
│  - Xero OAuth Login Flow                             │
│  - Transaction Review UI                             │
│  - Reconciliation Dashboard                          │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│       Flask Backend (app.py)                        │
│  - OAuth State Management                            │
│  - Xero API Integration                              │
│  - Reconciliation Orchestration                      │
│  - Session Management                                │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│     Reconciliation Engine (reconciliation_engine.py)│
│  - RULEBOOK Rule Loading & Matching                 │
│  - Transaction Categorization                       │
│  - Fuzzy Matching Algorithm (85%+ threshold)        │
│  - Anomaly Detection & Flagging                      │
│  - Reconciliation Logging                           │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│      Data Layer                                     │
│  - RULEBOOK.md (Master Rules)                       │
│  - Bank Statements / CSV / PDF                      │
│  - Stripe / Payment Processor Reports               │
│  - Reconciliation Logs (JSON)                       │
└─────────────────────────────────────────────────────┘
```

### 2.2 Current Tech Stack

| Layer | Technology | Status | Notes |
|-------|-----------|--------|-------|
| Web Framework | Flask 3.0.0 | ✅ Implemented | Lightweight, JSON APIs |
| OAuth Provider | Xero API 4.21.0 | ✅ Integrated | Production Xero credentials configured |
| Session Mgmt | Flask-Session 0.5.0 | ✅ Implemented | Secure OAuth token storage |
| HTTP Client | requests 2.31.0 | ✅ Implemented | Direct session support (proxy bypass) |
| Data Processing | Pandas (ready) | ⏳ Not yet used | For CSV/statement processing |
| Config Mgmt | python-dotenv 1.0.0 | ✅ Configured | Loads .env secrets |
| Python Version | 3.14+ | ✅ Active | Virtual environment active |

### 2.3 Key Components

#### Frontend Templates
- **index.html** — Landing page with login button
- **callback.html** — OAuth callback handler, displays access token (dev only)
- **dashboard.html** — Main reconciliation UI (stub)

#### Backend Routes
| Endpoint | Method | Status | Purpose |
|----------|--------|--------|---------|
| `/` | GET | ✅ | Landing page |
| `/login` | GET | ✅ | Initiates Xero OAuth flow |
| `/callback` | GET | ✅ | Handles OAuth redirect, exchanges code for token |
| `/health/auth-debug` | GET | ✅ | OAuth diagnostics (non-secret) |
| `/dashboard` | GET | ✅ | Main app UI (requires auth) |
| `/api/organisations` | GET | ✅ | Fetch connected Xero orgs |
| `/api/bank-transactions/<org_id>` | GET | ✅ | Fetch SPEND transactions |
| `/api/journal-entries/<org_id>` | GET | ✅ | Fetch GL entries |
| `/api/reconcile` | POST | ⏳ Stub | Record reconciliation match |
| `/logout` | GET | ✅ | Clear session |

#### Reconciliation Engine (reconciliation_engine.py)
- **`match_transactions()`** — Fuzzy match bank items to GL entries (threshold 85%)
- **`categorize_transaction()`** — Apply RULEBOOK vendor rules to auto-categorize
- **`flag_anomalies()`** — Identify transactions needing review (>$500, missing GL, personal)
- **`log_reconciliation()`** — Audit trail of all matches
- **`export_reconciliation_report()`** — JSON export for compliance

#### RULEBOOK.md (Master Configuration)
The **single source of truth** for all categorization and reconciliation logic:
- Section 1: Entity details (EIN, type, fiscal year, tax status)
- Section 2: Chart of accounts conventions
- Section 3: Bank/credit card accounts & payment processor rules
- Section 4: Loan and equity tracking
- Section 5: **Vendor & categorization rules** (core ruleset)
- Section 6: Recurring transaction rules
- Section 7: Personal vs. business mixing policies
- Section 8: Thresholds for auto-posting ($500+, escalation)
- Section 9–12: Decision logs, open questions, tax milestones, reporting cadence

---

## 3. IMPLEMENTED vs. DOCUMENTED

### 3.1 What is IMPLEMENTED ✅

| Feature | Component | Status | Notes |
|---------|-----------|--------|-------|
| Xero OAuth 2.0 flow | app.py:/login, /callback | ✅ Full | State validation, token refresh ready |
| Org/Tenant discovery | /api/organisations | ✅ Full | Fetches connected Xero businesses |
| Bank transaction ingestion | /api/bank-transactions | ✅ Full | SPEND type, AUTHORISED status |
| GL entry ingestion | /api/journal-entries | ✅ Full | Pulls all JE from Xero |
| Fuzzy matching algorithm | reconciliation_engine.py | ✅ Full | 85% threshold, 0.5 desc + 0.3 amount + 0.2 date |
| Vendor categorization | reconciliation_engine.py | ✅ Full | Regex-based RULEBOOK matching |
| Anomaly detection | reconciliation_engine.py | ✅ Full | Amount, missing GL, personal keywords |
| Session security | Flask-Session | ✅ Full | OAuth token + refresh token stored |
| OAuth diagnostics | /health/auth-debug | ✅ Full | Debug endpoint for config issues |

### 3.2 What is DOCUMENTED but NOT IMPLEMENTED ⏳

| Feature | Documented In | Status | Blocker |
|---------|----------------|--------|---------|
| Full reconciliation UI | dashboard.html | 📋 Stub | Missing frontend component library |
| Monthly close workflow | RULEBOOK §11 | 📋 Template | Awaiting entity details |
| Tax reporting pipeline | RULEBOOK §12 | 📋 Template | Requires completed reconciliation |
| Bank statement import | README.md | 📋 Template | CSV/PDF parser not written |
| Stripe reconciliation | RULEBOOK §3 | 📋 Template | Payout report ingestion pending |
| Multi-year reporting | README.md | 📋 Checklist | Depends on data being in Xero |
| Audit trail export | reconciliation_engine.py | 📋 Partial | JSON export exists, PDF doesn't |

### 3.3 What is NOT YET DOCUMENTED or IMPLEMENTED ❌

| Feature | Priority | Reason |
|---------|----------|--------|
| Cortexlens / Query Observability | High | Needed to trace reconciliation decisions |
| Graphify / Dependency Visualization | Medium | Useful for understanding transaction flows |
| Telemetry / Performance Monitoring | High | Track API latency, match quality, bottlenecks |
| Error Recovery & Retries | High | Network glitches, token expiry |
| Incremental reconciliation | High | Only process new transactions, not full history |
| User audit log | High | Who flagged, approved, or rejected matches |
| Multi-user access control | Medium | Role-based views (preparer vs. reviewer) |
| Data export formats | Medium | PDF, Excel, QuickBooks compatibility |

---

## 4. OBSERVED GAPS & RISKS

### 4.1 Critical Issues

1. **No Data Persistence Layer**
   - Reconciliation decisions are logged to memory only (reconciliation_log list)
   - No database (Postgres, SQLite) to persist matches across app restarts
   - **Risk**: Lose all reconciliation work if server crashes
   - **Fix Required**: Add SQLAlchemy ORM + migrations

2. **Incomplete OAuth Token Refresh**
   - Access token fetched but no automatic refresh flow
   - Xero tokens expire after ~30 minutes
   - **Risk**: Mid-reconciliation timeout
   - **Fix Required**: Implement refresh token rotation middleware

3. **No Input Validation**
   - API endpoints accept org_id, bank_item_id without sanitization
   - No rate limiting or throttling
   - **Risk**: Injection attacks, API rate limit exhaustion
   - **Fix Required**: Add request validators, rate limit middleware

4. **Hardcoded Thresholds**
   - 85% match threshold, $500 anomaly threshold hardcoded in reconciliation_engine.py
   - Should be configurable per entity in RULEBOOK
   - **Risk**: Cannot tune matching sensitivity per business type
   - **Fix Required**: Move thresholds to RULEBOOK §8, load dynamically

5. **RULEBOOK Template Not Filled**
   - Current RULEBOOK.md is all placeholders (Section 1 has [Legal name], Section 3 has empty tables)
   - No actual vendor rules defined
   - **Risk**: Categorization will not work until filled
   - **Fix Required**: Fill RULEBOOK with Entity A & B details + real vendor patterns

### 4.2 Performance Concerns

- **Xero API rate limits**: 60 requests/min; no caching or pagination implemented
- **Fuzzy matching at scale**: O(n²) for every bank item vs. every GL entry
- **No async processing**: Long reconciliation jobs block the Flask thread

---

## 5. TELEMETRY, MONITORING & OBSERVABILITY

### 5.1 Proposed Cortexlens (Query Tracing & Root Cause Analysis)

**Purpose**: Log every reconciliation decision—why it was made, which rule matched, confidence score—for audit and debugging.

**Implementation Plan**:
```python
# Add to reconciliation_engine.py
class ReconciliationTracer:
    def __init__(self, entity_id, month, year):
        self.trace_id = uuid.uuid4()  # Unique ID for this reconciliation run
        self.span_log = []  # List of decision spans
    
    def start_span(self, operation, context):
        # Begin tracing a decision (e.g., "match_bank_item_12345")
        return {"span_id": uuid.uuid4(), "start_time": time.time(), "context": context}
    
    def end_span(self, span, result, confidence, matched_rule):
        # End trace, log decision + metadata
        self.span_log.append({
            "operation": span.operation,
            "duration_ms": (time.time() - span.start_time) * 1000,
            "result": result,
            "confidence": confidence,
            "rule_matched": matched_rule,
            "timestamp": datetime.now().isoformat(),
        })
    
    def export_trace(self):
        # Structured log for debugging
        return {
            "trace_id": str(self.trace_id),
            "entity": self.entity_id,
            "total_spans": len(self.span_log),
            "spans": self.span_log,
        }
```

**Usage in Xero API calls**:
```python
# Pass trace_id in headers
headers = {
    "Authorization": f"Bearer {token}",
    "X-Trace-ID": tracer.trace_id,  # Correlate logs across services
}
```

**Output**: JSON trace logs to `traces/` directory, searchable by entity/date.

---

### 5.2 Proposed Graphify (Dependency & Transaction Flow Visualization)

**Purpose**: Visualize bank item → GL entry → categorization rule → journal entry chain.

**Implementation Plan**:
```python
# Add to reconciliation_engine.py
class TransactionGraph:
    def __init__(self):
        self.nodes = {}  # node_id -> {type, label, amount, ...}
        self.edges = []  # [source_node_id, target_node_id, relationship]
    
    def add_bank_item_node(self, bank_item):
        node_id = f"bank_{bank_item['id']}"
        self.nodes[node_id] = {
            "type": "bank_transaction",
            "label": bank_item['description'],
            "amount": bank_item['amount'],
            "date": bank_item['date'],
        }
        return node_id
    
    def add_gl_entry_node(self, gl_entry):
        node_id = f"gl_{gl_entry['id']}"
        self.nodes[node_id] = {
            "type": "journal_entry",
            "label": gl_entry['description'],
            "account": gl_entry['account'],
            "amount": gl_entry['amount'],
        }
        return node_id
    
    def connect(self, source_id, target_id, rule_name, confidence):
        self.edges.append({
            "source": source_id,
            "target": target_id,
            "rule": rule_name,
            "confidence": confidence,
        })
    
    def export_cytoscape_json(self):
        # Cytoscape.js format for browser visualization
        elements = []
        for node_id, node in self.nodes.items():
            elements.append({"data": {"id": node_id, **node}})
        for edge in self.edges:
            elements.append({"data": edge})
        return {"elements": elements}
    
    def export_graphml(self):
        # GraphML format for Gephi/Cytoscape Desktop analysis
        # ...
```

**Output**: Interactive dashboard showing transaction DAG (directed acyclic graph).

---

### 5.3 Proposed Telemetry (Performance & Quality Metrics)

**Purpose**: Track reconciliation quality, latency, and bottlenecks over time.

**Implementation Plan**:
```python
# Add metrics collector
class ReconciliationMetrics:
    def __init__(self):
        self.metrics = {
            "api_latency_ms": [],      # Per Xero API call
            "match_quality": [],        # Confidence scores
            "anomaly_rate": 0.0,        # % of transactions flagged
            "categorization_rate": 0.0, # % successfully auto-categorized
            "processing_time_ms": 0,    # End-to-end
            "error_count": 0,
            "warnings": [],
        }
    
    def record_api_call(self, endpoint, latency_ms, status_code):
        self.metrics["api_latency_ms"].append({
            "endpoint": endpoint,
            "latency": latency_ms,
            "status": status_code,
            "timestamp": datetime.now().isoformat(),
        })
    
    def record_match(self, confidence):
        self.metrics["match_quality"].append(confidence)
    
    def export_prometheus(self):
        # Prometheus-compatible metrics format
        return f"""
        # HELP reconciliation_api_latency_ms Xero API call latency
        # TYPE reconciliation_api_latency_ms histogram
        reconciliation_api_latency_ms_bucket{{le="100"}} {len([x for x in self.metrics['api_latency_ms'] if x['latency'] <= 100])}
        reconciliation_api_latency_ms_bucket{{le="+Inf"}} {len(self.metrics['api_latency_ms'])}
        
        # HELP reconciliation_match_quality_histogram Match confidence scores
        # TYPE reconciliation_match_quality_histogram histogram
        # ... (populate from match_quality list)
        """
    
    def export_json_summary(self):
        return {
            "avg_api_latency_ms": statistics.mean([x['latency'] for x in self.metrics['api_latency_ms']]) if self.metrics['api_latency_ms'] else 0,
            "avg_match_confidence": statistics.mean(self.metrics['match_quality']) if self.metrics['match_quality'] else 0,
            "categorization_success_rate": len([x for x in self.metrics['match_quality'] if x >= 0.85]) / len(self.metrics['match_quality']) if self.metrics['match_quality'] else 0,
            "total_anomalies": self.metrics['error_count'],
        }
```

**Output**: Prometheus metrics + JSON summary to `metrics/` directory.

---

## 6. NEXT STEPS (PRIORITY ORDER)

### Phase 1: Foundation (Complete by end of week)
- [ ] Fill RULEBOOK.md with Entity A & B details
- [ ] Add SQLAlchemy ORM + SQLite database for reconciliation persistence
- [ ] Implement OAuth token refresh middleware
- [ ] Add request validation + rate limiting

### Phase 2: Intelligence (Complete by end of month)
- [ ] Integrate cortexlens tracing into reconciliation_engine.py
- [ ] Implement graphify transaction visualization
- [ ] Add telemetry collection (metrics, performance)
- [ ] Build comprehensive dashboard UI

### Phase 3: Scale (Ongoing)
- [ ] CSV/PDF bank statement parser
- [ ] Stripe payout reconciliation
- [ ] Multi-year historical reconciliation (2022–2026)
- [ ] Tax filing export pipeline

---

## 7. COLLABORATION PROTOCOL

**Reference RULEBOOK.md first** — It's the single source of truth for all business logic.

**Each reconciliation decision needs a trace**:
1. Transaction matched → log which rule + confidence
2. Anomaly flagged → log reason + amount
3. Manual override → log approval + owner signature

**Session format**:
1. I read this file and RULEBOOK.md
2. Confirm entity (Entity A or B) and period (month/year)
3. Execute reconciliation with full tracing
4. Export trace, graph, and metrics
5. Update RULEBOOK with any new rules or decisions

---

## 8. GLOSSARY

| Term | Definition |
|------|-----------|
| **Entity** | A legal business (Entity A, Entity B) with its own Xero org |
| **Bank Item** | A transaction from a bank statement (debit, credit) |
| **GL Entry** | A journal entry already posted to the general ledger |
| **Reconciliation** | Matching a bank item to its corresponding GL entry |
| **Categorization** | Assigning a GL account to an uncategorized transaction |
| **Match Confidence** | Probability (0–1) that a bank item matches a GL entry |
| **Anomaly** | A transaction flagged for manual review (large, uncategorized, personal) |
| **Trace** | A detailed log of why a decision was made (rule matched, confidence, metadata) |
| **Graph** | Directed visualization of transaction flows (bank → GL → rule → category) |
| **Telemetry** | Performance metrics (latency, success rate, error count) |
| **RULEBOOK** | Master configuration document; source of truth for all rules |

---

**Questions? Open an issue or update CLAUDE.md with learnings.**
