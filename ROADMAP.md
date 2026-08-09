# Softbook Development Roadmap

**Based on:** Shreai WORKFLOW-RULEBOOK + Traceroute Analysis  
**Last Updated:** 2026-05-06  
**Target Release:** 2026-06-15 (Production)

---

## 📊 EXECUTIVE SUMMARY

Softbook is **15% complete** (OAuth + API integration working). **85% blocked** by 5 critical issues that must be fixed in sequence:

| Blocker | Impact | Phase | Est. Hours |
|---------|--------|-------|-----------|
| 🔴 Empty RULEBOOK | No categorization rules loaded | DEV | 5 |
| 🔴 No database | All reconciliation data lost on crash | DEV | 10 |
| 🔴 Token refresh missing | Session dies after 30 min | DEV | 5 |
| 🔴 Stub endpoints | No persistence, no dashboard | DEV | 8 |
| 🔴 No UI components | Users can't see or approve matches | QA | 12 |

**Total effort:** ~40 hours (DEV phase) → ship to QA by 2026-05-13.

---

## 🎯 PHASE OVERVIEW (Shreai Model)

```
DEV (May 6–13)      → QA (May 13–17)     → BETA (May 17–24)   → PROD (May 24–Jun 15)
Blockers blocked    Tests 80%+           Tests 90%+            Tests 95%+
No approval         Tech lead review     Council approval      Full approval chain
Feature complete    Smoke tests          Canary rollout        Blue-green deploy
```

---

## PHASE 1: DEV (May 6–13) — UNBLOCK & BUILD

**Goal:** Move from stub to working prototype. All critical blockers resolved.

**Definition of Done for DEV:**
- [ ] RULEBOOK filled (Entity A/B + vendor rules)
- [ ] Database schema + ORM in place
- [ ] POST /api/reconcile persists to DB
- [ ] OAuth token refresh working
- [ ] Dashboard UI mockup with transaction list
- [ ] All features coded (may have TODOs)
- [ ] No untested code blocks

### 1.1 TASK: Fill RULEBOOK (5 hours)

**Blocker:** Step 6 in traceroute fails; no rules to load.

**What to do:**
1. Define Entity A and Entity B in §1 (EIN, entity type, fiscal year, Xero org name)
2. Define Chart of Accounts in §2 (numbering scheme, key accounts)
3. List bank/credit card accounts in §3 (Xero account name, institution, last 4)
4. Define vendor patterns in §5 (AMZN → Office Supplies, ADOBE → Software, etc.)
5. Set thresholds in §8 ($500 escalation, auto-post rules)

**Owner:** You (domain knowledge)  
**Reviewer:** None  
**Output:** Completed RULEBOOK.md (all [placeholders] filled)

**Priority:** CRITICAL (blocks all reconciliation)

---

### 1.2 TASK: Add Database Layer (10 hours)

**Blocker:** Step 9 in traceroute fails; reconciliation_log lost on crash.

**What to do:**

#### 1.2.1 Create models.py
```python
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Organization(Base):
    __tablename__ = 'organizations'
    id = Column(Integer, primary_key=True)
    xero_tenant_id = Column(String, unique=True)
    name = Column(String)
    entity_type = Column(String)  # From RULEBOOK §1

class Reconciliation(Base):
    __tablename__ = 'reconciliations'
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey('organizations.id'))
    bank_item_id = Column(String)
    gl_entry_id = Column(String)
    match_confidence = Column(Float)
    match_type = Column(String)
    matched_rule = Column(String)  # Vendor pattern from RULEBOOK §5
    created_at = Column(DateTime)
    created_by = Column(String)  # User who approved/flagged
    status = Column(String)  # 'pending', 'approved', 'rejected'
```

#### 1.2.2 Create database.py
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///softbook.db')
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

#### 1.2.3 Update app.py
- Replace `reconciliation_log = []` with database session
- Change POST /api/reconcile to insert Reconciliation row
- Update requirements.txt: add `sqlalchemy==2.0.x`

#### 1.2.4 Create migrations/
- Initial schema migration (create tables)
- Store in `migrations/001_initial_schema.sql`

**Owner:** You  
**Reviewer:** None  
**Output:** models.py, database.py, migrations/, updated app.py

**Priority:** CRITICAL (blocks persistence)

---

### 1.3 TASK: OAuth Token Refresh Middleware (5 hours)

**Blocker:** Step 2–3 fail if token expires mid-session.

**What to do:**

#### 1.3.1 Create middleware/auth.py
```python
import time
from datetime import datetime, timedelta

def refresh_token_if_needed(session):
    """Refresh Xero token if expired or expiring soon"""
    if 'xero_token_expiry' not in session:
        return  # No expiry tracked; assume fresh
    
    expiry = datetime.fromisoformat(session['xero_token_expiry'])
    if datetime.now() > expiry - timedelta(minutes=5):  # Refresh 5 min early
        # Exchange refresh token for new access token
        response = _direct_session().post(
            XERO_TOKEN_URL,
            data={
                'grant_type': 'refresh_token',
                'refresh_token': session['xero_refresh_token'],
            },
            headers={
                'Authorization': f'Basic {base64_auth}',
                'Content-Type': 'application/x-www-form-urlencoded',
            }
        )
        if response.status_code == 200:
            token_data = response.json()
            session['xero_token'] = token_data['access_token']
            session['xero_refresh_token'] = token_data.get('refresh_token')
            session['xero_token_expiry'] = (
                datetime.now() + timedelta(seconds=token_data.get('expires_in', 1800))
            ).isoformat()

@app.before_request
def before_request():
    if 'xero_token' in session:
        refresh_token_if_needed(session)
```

#### 1.3.2 Update app.py /callback
- Store token expiry: `session['xero_token_expiry'] = (datetime.now() + timedelta(seconds=1800)).isoformat()`

**Owner:** You  
**Reviewer:** None  
**Output:** middleware/auth.py, updated app.py

**Priority:** CRITICAL (sessions timeout otherwise)

---

### 1.4 TASK: Persistence & API Completion (8 hours)

**Blocker:** Steps 9–10 stub; no persistence, no dashboard data.

**What to do:**

#### 1.4.1 Complete POST /api/reconcile endpoint
```python
@app.route('/api/reconcile', methods=['POST'])
def reconcile():
    data = request.json
    bank_item_id = data.get('bank_item_id')
    gl_entry_id = data.get('gl_entry_id')
    org_id = data.get('org_id')
    match_type = data.get('match_type', 'manual')
    confidence = data.get('confidence', 0.0)
    matched_rule = data.get('matched_rule', None)
    
    db = SessionLocal()
    recon = Reconciliation(
        org_id=org_id,
        bank_item_id=bank_item_id,
        gl_entry_id=gl_entry_id,
        match_confidence=confidence,
        match_type=match_type,
        matched_rule=matched_rule,
        created_at=datetime.now(),
        created_by=session.get('user_id', 'anonymous'),
        status='pending'
    )
    db.add(recon)
    db.commit()
    
    return jsonify({'status': 'success', 'reconciliation_id': recon.id}), 201
```

#### 1.4.2 Add new endpoints
- `GET /api/reconciliations/<org_id>` — List all matches for org
- `PATCH /api/reconciliations/<recon_id>` — Approve/reject match
- `GET /api/reconciliations/<org_id>/stats` — Summary (matched %, anomalies, confidence distribution)

#### 1.4.3 Update reconciliation_engine.py
- Constructor takes database session instead of empty list
- log_reconciliation() inserts to DB instead of appending list
- get_stats() queries DB for aggregates

**Owner:** You  
**Reviewer:** None  
**Output:** Updated app.py, updated reconciliation_engine.py, new API endpoints

**Priority:** CRITICAL (unblocks dashboard)

---

### 1.5 TASK: Dashboard UI Mockup (12 hours)

**Blocker:** Step 11 stub; users can't see results.

**What to do:**

#### 1.5.1 Update dashboard.html
```html
<div id="app">
    <div class="header">
        <h1>Reconciliation Dashboard</h1>
        <select id="org-selector">
            <option>Loading organizations...</option>
        </select>
    </div>
    
    <div class="stats">
        <div class="stat-card">
            <h3>Total Transactions</h3>
            <p id="total-count">—</p>
        </div>
        <div class="stat-card">
            <h3>Matched (≥85%)</h3>
            <p id="matched-count">—</p>
        </div>
        <div class="stat-card">
            <h3>Flagged Anomalies</h3>
            <p id="anomaly-count">—</p>
        </div>
    </div>
    
    <div class="transactions">
        <table id="txn-table">
            <thead>
                <tr>
                    <th>Date</th>
                    <th>Description</th>
                    <th>Amount</th>
                    <th>Matched GL</th>
                    <th>Confidence</th>
                    <th>Status</th>
                    <th>Action</th>
                </tr>
            </thead>
            <tbody id="txn-body">
                <!-- Populated by JS -->
            </tbody>
        </table>
    </div>
</div>

<script>
async function loadDashboard() {
    // Fetch organisations
    const orgsResp = await fetch('/api/organisations');
    const orgs = await orgsResp.json();
    
    // Populate selector
    const selector = document.getElementById('org-selector');
    selector.innerHTML = orgs.Organisations.map(org => 
        `<option value="${org.ID}">${org.Name}</option>`
    ).join('');
    
    // Load first org
    const orgId = selector.value;
    loadOrgData(orgId);
}

async function loadOrgData(orgId) {
    // Fetch bank transactions
    const bankResp = await fetch(`/api/bank-transactions/${orgId}`);
    const bankData = await bankResp.json();
    
    // Fetch GL entries
    const glResp = await fetch(`/api/journal-entries/${orgId}`);
    const glData = await glResp.json();
    
    // Fetch reconciliations (matches already made)
    const reconResp = await fetch(`/api/reconciliations/${orgId}`);
    const recons = await reconResp.json();
    
    // Populate table
    const tbody = document.getElementById('txn-body');
    const bankItems = bankData.BankTransactions || [];
    
    tbody.innerHTML = bankItems.map((item, i) => {
        const match = recons.find(r => r.bank_item_id === item.BankTransactionID);
        return `
            <tr>
                <td>${item.DateString}</td>
                <td>${item.LineItems[0]?.Description}</td>
                <td>$${item.Total}</td>
                <td>${match?.matched_rule || '—'}</td>
                <td>${match?.match_confidence || '—'}</td>
                <td>${match?.status || 'Pending'}</td>
                <td>
                    <button onclick="approveMatch(${match?.id})">Approve</button>
                    <button onclick="rejectMatch(${match?.id})">Reject</button>
                </td>
            </tr>
        `;
    }).join('');
}

loadDashboard();
</script>

<style>
body { font-family: sans-serif; background: #f5f5f5; }
#app { max-width: 1200px; margin: 20px auto; }
.header { background: white; padding: 20px; border-radius: 8px; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin: 20px 0; }
.stat-card { background: white; padding: 20px; border-radius: 8px; text-align: center; }
table { width: 100%; border-collapse: collapse; background: white; }
th { background: #f0f0f0; padding: 10px; text-align: left; }
td { padding: 10px; border-bottom: 1px solid #eee; }
button { padding: 5px 10px; margin: 0 5px; cursor: pointer; }
</style>
```

#### 1.5.2 Create static/css/dashboard.css (optional, move inline styles here)

#### 1.5.3 Test with real data
- Login to demo Xero
- Load transactions, verify table renders
- Approve/reject buttons work

**Owner:** You  
**Reviewer:** None  
**Output:** Updated dashboard.html, working UI with API integration

**Priority:** HIGH (unblocks QA)

---

### 1.6 Integration Checklist (DEV Ready)

Before moving to QA, verify:
- [ ] RULEBOOK filled (all §1–5 complete)
- [ ] Database tables created (run migration)
- [ ] Token refresh tested (wait 25+ min, confirm still logged in)
- [ ] POST /api/reconcile inserts to DB (check reconciliations table)
- [ ] Dashboard loads org, transactions, matches
- [ ] ReconciliationEngine loads RULEBOOK rules (test categorize_transaction)
- [ ] No TypeScript/lint errors (npm run build, if applicable)
- [ ] requirements.txt updated with sqlalchemy

---

## PHASE 2: QA (May 13–17) — VALIDATE & STABILIZE

**Gate:** DEV complete; feature-frozen; bugs only.

**Definition of Done for QA:**
- [ ] All unit tests pass (80%+ coverage)
- [ ] Integration tests pass (70%+ coverage)
- [ ] Security scan passes (no secrets, SQL injection, XSS)
- [ ] API stability (no breaking changes since DEV)
- [ ] CHANGELOG entry for all changes
- [ ] Database migration reversible + tested rollback
- [ ] Tech lead (you?) approval

### 2.1 Testing Checklist

**Unit Tests** (reconciliation_engine.py)
```python
# test_reconciliation.py
def test_match_transactions_threshold():
    """Verify 85% threshold enforced"""
    engine = ReconciliationEngine('RULEBOOK.md')
    matches = engine.match_transactions([...], [...], threshold=0.85)
    assert all(m['confidence'] >= 0.85 for m in matches)

def test_categorize_with_rulebook():
    """Verify vendor rules applied"""
    txn = {'description': 'AMZN MKTP purchase'}
    account, conf, rule = engine.categorize_transaction(txn)
    assert account == 'Office Supplies'
    assert rule == 'AMZN MKTP'

def test_flag_anomalies():
    """Verify anomalies detected"""
    txns = [
        {'amount': 600, 'gl_account': 'Revenue'},  # Over $500
        {'amount': 100},  # No GL account
        {'description': 'owner draw'},  # Personal
    ]
    anomalies = engine.flag_anomalies(txns, threshold_amount=500)
    assert len(anomalies) == 3
```

**Integration Tests** (app.py endpoints)
```python
# test_integration.py
def test_oauth_flow():
    """Full login → callback → token"""
    response = client.get('/login')
    assert 'login.xero.com' in response.location

def test_reconcile_endpoint():
    """POST /api/reconcile persists to DB"""
    with client:
        client.get('/login')  # Setup session
        response = client.post('/api/reconcile', json={
            'bank_item_id': 'BANK123',
            'gl_entry_id': 'GL456',
            'org_id': 'ORG789',
            'confidence': 0.92,
        })
        assert response.status_code == 201
        
        # Verify in DB
        db = SessionLocal()
        recon = db.query(Reconciliation).filter_by(bank_item_id='BANK123').first()
        assert recon is not None
```

**Security Scan**
```bash
npm install --save-dev bandit  # Python security
bandit -r .  # Scan for secrets, injection, etc.
```

### 2.2 Approval Checklist (Tech Lead)
- [ ] Code review (TypeScript strict, no `any`, no TODOs)
- [ ] Test coverage (80%+ unit, 70%+ integration)
- [ ] No breaking changes to API
- [ ] Database migration tested + reversible
- [ ] CHANGELOG updated
- [ ] Documentation complete (README, docstrings)

### 2.3 Deployment (QA)
```bash
# After approval:
git checkout qa
git merge main --ff-only

# Deploy to QA environment
./scripts/deploy-qa.sh

# Smoke tests
./scripts/test-qa-smoke.sh
```

---

## PHASE 3: BETA (May 17–24) — EARLY USERS

**Gate:** QA pass; 90%+ coverage; architecture council approval.

**Definition of Done for BETA:**
- [ ] All tests pass (90%+ coverage)
- [ ] E2E tests pass (critical paths)
- [ ] Canary deployment succeeds (10% → 25% → 50% → 100%)
- [ ] Zero critical issues in 7 days
- [ ] Performance acceptable (no 5%+ latency regression)
- [ ] Product + council approvals

### 3.1 Added Features for BETA
- Bank statement CSV import (parser)
- Stripe payout reconciliation
- Multi-user access control (role-based views)
- Telemetry & monitoring dashboards

### 3.2 Canary Rollout
```bash
./scripts/deploy-beta.sh --canary 10%
# Monitor 30 min
./scripts/deploy-beta.sh --canary 25%
# Monitor 30 min
./scripts/deploy-beta.sh --canary 50%
# Monitor 30 min
./scripts/deploy-beta.sh --canary 100%
```

---

## PHASE 4: PRODUCTION (May 24–Jun 15) — LAUNCH

**Gate:** BETA stable 7 days, 0 critical issues, full approval chain (tech + council + product).

**Definition of Done for PROD:**
- [ ] Blue-green deployment tested
- [ ] Rollback plan documented + tested
- [ ] Monitoring + alerts configured
- [ ] Runbooks written (disaster recovery, incident response)
- [ ] All approvals signed off (tech lead, architecture, product)

### 4.1 Prod Deployment
```bash
./scripts/deploy-prod-green.sh
./scripts/test-prod-green.sh
./scripts/switch-prod-blue-green.sh
./scripts/monitor-prod.sh --interval 1m
```

### 4.2 Post-Launch
- Continuous monitoring (error rate, latency, reconciliation quality)
- Weekly metrics review (match confidence, categorization success)
- Monthly retrospective (incidents, learnings, improvements)

---

## 📅 TIMELINE (ACTUAL DATES)

| Date | Phase | Milestone | Status |
|------|-------|-----------|--------|
| May 6–13 | DEV | Blockers fixed, features coded | 🔴 IN PROGRESS |
| May 13 | DEV→QA | Feature freeze, tests 80%+ | ⏳ Pending |
| May 13–17 | QA | Validation, tech lead approval | ⏳ Pending |
| May 17 | QA→BETA | Canary to 10% | ⏳ Pending |
| May 17–24 | BETA | 7-day stable soak, council approval | ⏳ Pending |
| May 24 | BETA→PROD | Blue-green switch | ⏳ Pending |
| May 24–Jun 15 | PROD | Monitoring, incident response | ⏳ Pending |
| Jun 15 | LAUNCH | Softbook production-ready ✅ | ⏳ Pending |

---

## 🎓 SHREAI WORKFLOW RULEBOOK COMPLIANCE

This roadmap follows the **Shreai 4-layer workflow** for dev → qa → beta → prod:

| Shreai Layer | Softbook Mapping | Compliance |
|---|---|---|
| **DEV** (unblock + build) | May 6–13, blockers + features | ✅ Feature-complete, no approval needed |
| **QA** (validate + stabilize) | May 13–17, 80%+ tests, tech lead | ✅ Tests mandatory, 1 approval |
| **BETA** (early users) | May 17–24, 90%+ tests, council | ✅ Canary rollout, council approval |
| **PROD** (stable) | May 24–Jun 15, 95%+ tests, full chain | ✅ Blue-green, all approvals |
| **Versioning** | X.Y.Z.W format (1.0.0.W) | ✅ v1.0.0.0-dev → v1.0.0.5 (prod) |
| **Approval Chain** | Tech lead → Council → Product | ✅ 3-person gate for BETA+ |
| **Testing** | Coverage gates at each phase | ✅ DEV optional, QA 80%, BETA 90%, PROD 95% |
| **Documentation** | CHANGELOG + commit messages | ✅ Every feature logged |

---

## 🔧 HOW TO USE THIS ROADMAP

1. **Print this file or open in editor**
2. **Work through tasks in order** (they have dependencies)
3. **Update status as you complete each task:**
   - [ ] → ✅ when done
   - [ ] → 🔴 if blocker found
4. **Document decisions** in RULEBOOK or decisions_log/
5. **At phase end**, run gate checklist to move to next phase

---

## ❓ QUESTIONS?

If you hit a blocker:
1. Add it to RULEBOOK §10 (Open questions)
2. Flag severity (critical, high, low)
3. Move task to BLOCKED state
4. Do not proceed to next task unless it's independent

---

**Owner:** You  
**Last Updated:** 2026-05-06  
**Next Review:** 2026-05-13 (DEV gate)
