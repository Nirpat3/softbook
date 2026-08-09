# Softbook Development Progress Tracker

**Current Phase:** DEV (May 6–13, 2026)  
**Completion:** 15% (OAuth + API stubs only)  
**Target Completion:** 100% by Jun 15 (Production)

---

## BLOCKERS (Critical Path — Fix in Order)

### 1. 🔴 EMPTY RULEBOOK [5h estimated]

**Status:** ❌ NOT STARTED  
**Blocker:** reconciliation_engine._load_rules() returns empty {}  
**Impact:** Categorization impossible; step 8 fails  
**Owner:** You

#### Subtasks:
- [ ] Define Entity A in RULEBOOK §1 (EIN, entity type, fiscal year)
- [ ] Define Entity B in RULEBOOK §1
- [ ] Define Chart of Accounts in §2 (numbering, naming convention)
- [ ] List bank/CC accounts in §3 (Xero names, institution, last 4)
- [ ] Fill vendor rules in §5 (AMZN, ADOBE, UBER, etc. → GL accounts)
- [ ] Set thresholds in §8 ($500 limit, escalation rules)
- [ ] Test: ReconciliationEngine loads rules without errors

**Completion:** 0%

---

### 2. 🔴 NO DATABASE [10h estimated]

**Status:** ❌ NOT STARTED  
**Blocker:** POST /api/reconcile only appends to memory; lost on crash  
**Impact:** No persistence; reconciliation work lost on restart  
**Owner:** You

#### Subtasks:
- [ ] Create models.py (Reconciliation, Organization tables)
- [ ] Create database.py (SQLAlchemy setup, SessionLocal)
- [ ] Create migrations/001_initial_schema.sql
- [ ] Update requirements.txt (add sqlalchemy==2.0.x)
- [ ] Replace `reconciliation_log = []` with database session
- [ ] Update POST /api/reconcile to insert Reconciliation row
- [ ] Update ReconciliationEngine to use DB session
- [ ] Test: POST /api/reconcile → verify data in DB

**Completion:** 0%

---

### 3. 🔴 NO TOKEN REFRESH [5h estimated]

**Status:** ❌ NOT STARTED  
**Blocker:** Access token expires in ~30 min; no refresh flow  
**Impact:** Session dies mid-reconciliation; user must re-login  
**Owner:** You

#### Subtasks:
- [ ] Create middleware/auth.py (refresh_token_if_needed function)
- [ ] Update /callback to store token_expiry
- [ ] Add @app.before_request hook to refresh tokens
- [ ] Update requirements.txt if needed
- [ ] Test: Stay logged in for 45+ minutes without re-auth

**Completion:** 0%

---

### 4. 🔴 INCOMPLETE ENDPOINTS [8h estimated]

**Status:** ⚠️ PARTIALLY WORKING (stubs exist)  
**Blocker:** GET /dashboard has no data; POST /api/reconcile doesn't persist  
**Impact:** No user-facing results; reconciliation not actionable  
**Owner:** You

#### Subtasks:
- [ ] Complete POST /api/reconcile (full implementation)
- [ ] Add GET /api/reconciliations/<org_id> (list matches)
- [ ] Add PATCH /api/reconciliations/<id> (approve/reject)
- [ ] Add GET /api/reconciliations/<org_id>/stats (summary)
- [ ] Update ReconciliationEngine.log_reconciliation() to use DB
- [ ] Update ReconciliationEngine.get_stats() to query DB
- [ ] Test all 4 endpoints with real Xero data

**Completion:** 25%

---

### 5. 🔴 NO DASHBOARD UI [12h estimated]

**Status:** ❌ STUB ONLY (empty template)  
**Blocker:** Users can't see transactions or approve matches  
**Impact:** No reconciliation workflow possible  
**Owner:** You

#### Subtasks:
- [ ] Update dashboard.html (transaction table, action buttons)
- [ ] Add organization selector (dropdown)
- [ ] Add stats cards (total, matched, flagged)
- [ ] Implement loadDashboard() JS function
- [ ] Implement loadOrgData() to fetch and populate table
- [ ] Implement approveMatch() button handler
- [ ] Implement rejectMatch() button handler
- [ ] Add CSS styling (header, table, buttons)
- [ ] Test: Login → view dashboard → approve/reject a match

**Completion:** 0%

---

## SECONDARY ISSUES (High Priority, Unblock After Blockers)

### 6. 🟠 NO INPUT VALIDATION

**Status:** ❌ NOT STARTED  
**Severity:** HIGH (security issue)  
**Impact:** Injection attacks, malformed requests accepted  

#### Subtasks:
- [ ] Create schemas.py (Pydantic models)
- [ ] Add request validation middleware
- [ ] Validate org_id, bank_item_id, amounts
- [ ] Return 400 Bad Request for invalid input
- [ ] Add test cases for malformed requests

**Timeline:** After blockers fixed (Phase 1)  
**Completion:** 0%

---

### 7. 🟠 HARDCODED THRESHOLDS

**Status:** ❌ IMPLEMENTED (but not configurable)  
**Severity:** HIGH (limits flexibility)  
**Impact:** Cannot tune matching per entity  

#### Subtasks:
- [ ] Move 85% threshold to RULEBOOK §8
- [ ] Move $500 anomaly threshold to RULEBOOK §8
- [ ] Load thresholds dynamically in ReconciliationEngine.__init__()
- [ ] Test: Change threshold in RULEBOOK, verify applied

**Timeline:** Before QA (Phase 2)  
**Completion:** 0%

---

### 8. 🟠 NO RATE LIMITING

**Status:** ❌ NOT IMPLEMENTED  
**Severity:** HIGH (API exhaustion risk)  
**Impact:** Can trigger Xero rate limits (60 req/min)  

#### Subtasks:
- [ ] Add rate limit middleware (60 req/min per user)
- [ ] Return 429 Too Many Requests when exceeded
- [ ] Log rate limit violations
- [ ] Test: Exceed limit, verify 429 response

**Timeline:** Before QA (Phase 2)  
**Completion:** 0%

---

### 9. 🟠 O(n²) MATCHING ALGORITHM

**Status:** ✅ IMPLEMENTED (but inefficient)  
**Severity:** MEDIUM (performance issue at scale)  
**Impact:** Slow for 1000+ transactions  

#### Subtasks:
- [ ] Profile matching algorithm (time complexity analysis)
- [ ] If n > 500: optimize with caching or indexing
- [ ] Consider fuzzy matching library (rapidfuzz)
- [ ] Add performance test (1000 transactions, target <5s)

**Timeline:** Before Beta (Phase 3)  
**Completion:** 0%

---

## STRETCH GOALS (After DEV Phase)

### 10. 📁 Bank Statement Parser

**Status:** ❌ NOT STARTED  
**Severity:** MEDIUM (nice-to-have)  
**Impact:** Support direct CSV/PDF upload instead of Xero only  

#### Subtasks:
- [ ] Create parsers/csv.py (CSV statement parser)
- [ ] Create parsers/pdf.py (PDF statement parser, or use library)
- [ ] Add POST /api/upload-statement endpoint
- [ ] Map statement columns to BankTransaction format
- [ ] Test with sample statements

**Timeline:** Phase 3 (Beta) or Phase 4 (Prod)  
**Completion:** 0%

---

### 11. 💳 Stripe Reconciliation

**Status:** ❌ NOT STARTED  
**Severity:** MEDIUM  
**Impact:** Automate Stripe payout reconciliation  

#### Subtasks:
- [ ] Create services/stripe.py (Stripe API client)
- [ ] Fetch payout reports from Stripe API
- [ ] Match to bank deposits
- [ ] Apply RULEBOOK §3 (Stripe rules)
- [ ] Test with Stripe sandbox

**Timeline:** Phase 3 (Beta)  
**Completion:** 0%

---

### 12. 👥 Multi-User Access Control

**Status:** ❌ NOT STARTED  
**Severity:** MEDIUM  
**Impact:** Role-based views (preparer vs. reviewer)  

#### Subtasks:
- [ ] Add user_role column to users table
- [ ] Create role enums (PREPARER, REVIEWER, ADMIN)
- [ ] Add @requires_role decorator
- [ ] Hide sensitive fields from reviewers
- [ ] Add audit log (who approved/rejected)

**Timeline:** Phase 3 (Beta)  
**Completion:** 0%

---

### 13. 📊 Telemetry & Monitoring

**Status:** ❌ NOT STARTED (designed in CLAUDE.md)  
**Severity:** MEDIUM  
**Impact:** Debug reconciliation decisions, track metrics  

#### Subtasks:
- [ ] Create telemetry/tracer.py (cortexlens)
- [ ] Create telemetry/graphify.py (DAG visualization)
- [ ] Create telemetry/metrics.py (Prometheus)
- [ ] Integrate into ReconciliationEngine
- [ ] Add Prometheus /metrics endpoint
- [ ] Build Grafana dashboard

**Timeline:** Phase 3 (Beta)  
**Completion:** 0%

---

## SUMMARY BY PHASE

### DEV Phase (May 6–13) — Current

| Task | Status | Est. Hours | Owner | Due |
|------|--------|-----------|-------|-----|
| Fill RULEBOOK | ❌ | 5 | You | May 8 |
| Database setup | ❌ | 10 | You | May 10 |
| Token refresh | ❌ | 5 | You | May 10 |
| Complete endpoints | ⚠️ | 8 | You | May 12 |
| Dashboard UI | ❌ | 12 | You | May 13 |
| **DEV TOTAL** | **0%** | **40** | | **May 13** |

**Gate to move to QA:** All blockers ✅, tests 80%+, feature-complete

---

### QA Phase (May 13–17)

| Task | Status | Est. Hours | Owner | Due |
|------|--------|-----------|-------|-----|
| Unit tests (80%+) | ❌ | 6 | You | May 15 |
| Integration tests (70%+) | ❌ | 4 | You | May 15 |
| Security scan | ❌ | 2 | You | May 16 |
| Tech lead approval | ❌ | 1 | Tech Lead | May 17 |
| **QA TOTAL** | **0%** | **13** | | **May 17** |

**Gate to move to BETA:** Tests pass, approval signed

---

### BETA Phase (May 17–24)

| Task | Status | Est. Hours | Owner | Due |
|------|--------|-----------|-------|-----|
| E2E tests (90%+) | ❌ | 8 | You | May 19 |
| Canary rollout (10%→100%) | ❌ | 4 | DevOps | May 20 |
| Monitor 7 days (0 critical) | ❌ | — | Team | May 24 |
| Council approval | ❌ | — | Council | May 24 |
| **BETA TOTAL** | **0%** | **12** | | **May 24** |

**Gate to move to PROD:** 7 days stable, 0 critical issues, council approval

---

### PROD Phase (May 24–Jun 15)

| Task | Status | Est. Hours | Owner | Due |
|------|--------|-----------|-------|-----|
| Final tests (95%+) | ❌ | 4 | You | May 28 |
| Blue-green setup | ❌ | 2 | DevOps | May 28 |
| Rollback plan | ❌ | 2 | DevOps | May 28 |
| Monitoring setup | ❌ | 3 | DevOps | May 31 |
| Launch & post-incident | ❌ | — | Team | Jun 15 |
| **PROD TOTAL** | **0%** | **11** | | **Jun 15** |

**Gate to launch:** All approvals, monitoring ready, rollback tested

---

## KEY METRICS

**Overall Progress:**
- Phases complete: 0/4
- Tasks complete: 0/34
- Blockers resolved: 0/5
- Est. hours remaining: ~76 (to reach PROD)

**Quality Gates:**
- Unit test coverage: 0% (target: 80% by QA)
- Integration test coverage: 0% (target: 70% by QA)
- Security scan score: N/A (target: 80% by QA)
- Deployment success rate: N/A (target: 100%)

---

## NEXT ACTIONS (Start Here)

1. **TODAY:** Fill out RULEBOOK.md §1–5
   - Estimate 5 hours
   - Unblocks all categorization

2. **TOMORROW:** Set up database (models.py + migrations)
   - Estimate 10 hours
   - Unblocks persistence

3. **By May 10:** Add token refresh middleware
   - Estimate 5 hours
   - Unblocks long sessions

4. **By May 12:** Complete API endpoints
   - Estimate 8 hours
   - Unblocks dashboard

5. **By May 13:** Build dashboard UI
   - Estimate 12 hours
   - Unblocks user testing

**Total effort to unblock QA:** ~40 hours (1 week, ~6h/day)

---

## HOW TO USE THIS FILE

- **Update daily:** Mark tasks ✅ as you complete them
- **Flag blockers:** Change status to 🔴 if you hit issues
- **Track time:** Record actual hours spent vs. estimated
- **Document learnings:** Add notes to CLAUDE.md
- **At phase end:** Run gate checklist to advance to next phase

---

**Last Updated:** 2026-05-06 by Claude  
**Next Review:** 2026-05-13 (DEV gate)
