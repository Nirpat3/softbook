# 🚀 Softbook: START HERE

**Project Status:** 15% Complete (OAuth + Xero API stubs)  
**Critical Blockers:** 5 (all fixable)  
**Target Launch:** June 15, 2026 (Production)  
**Time to QA-Ready:** ~40 hours (1 week @ 6h/day)

---

## 📚 WHAT'S IN THIS PROJECT NOW

### Already Working ✅
- Xero OAuth 2.0 integration (login, token exchange)
- Bank transaction ingestion from Xero API
- GL entry ingestion from Xero API
- Fuzzy matching algorithm (85% confidence threshold)
- Reconciliation engine with rule-based categorization
- Session management & security

### Broken ❌
1. **RULEBOOK is empty** — no vendor rules defined
2. **No database** — reconciliation data lost on crash
3. **No token refresh** — session dies after 30 min
4. **API endpoints incomplete** — POST /api/reconcile is a stub
5. **Dashboard is blank** — no UI components, no data binding

---

## 📖 DOCUMENTATION YOU NOW HAVE

### 1. **CLAUDE.md** — Project Architecture & Glossary
   - System design (OAuth → matching → categorization → persistence)
   - Current state (what's implemented vs. documented)
   - Proposed telemetry (cortexlens, graphify, Prometheus)
   - Tech stack overview

### 2. **ROADMAP.md** — Phased Development Plan
   - **DEV phase** (May 6–13): Unblock all 5 blockers, build features
   - **QA phase** (May 13–17): 80%+ test coverage, tech lead approval
   - **BETA phase** (May 17–24): 90%+ coverage, canary rollout, council approval
   - **PROD phase** (May 24–Jun 15): 95%+ coverage, blue-green deploy, launch

   *Based on Shreai workflow rulebook (dev → qa → beta → prod model)*

### 3. **PROGRESS.md** — Daily Tracker
   - 34 specific tasks organized by blocker
   - Subtasks with checkboxes (track as you go)
   - Time estimates per task
   - Phase breakdown (40h for DEV, 13h for QA, etc.)

### 4. **RULEBOOK.md** — Master Configuration
   - §0: Session protocol
   - §1: Entity details (fill with Entity A/B info)
   - §2: Chart of accounts (numbering, conventions)
   - §3: Bank accounts (Xero org names, institutions)
   - §4: Loans & equity tracking
   - §5: **Vendor categorization rules** (AMZN→Office Supplies, etc.)
   - §6–12: Thresholds, decisions log, tax milestones

### 5. **This File (START_HERE.md)** — Orientation

---

## 🎯 YOUR MISSION: 5 BLOCKERS TO FIX (IN ORDER)

### Blocker #1: Fill RULEBOOK 📋
**What:** Update RULEBOOK.md with real data  
**Why:** reconciliation_engine._load_rules() returns empty dict; categorization impossible  
**Time:** ~5 hours  
**Your Next Step:**
```markdown
1. Open RULEBOOK.md §1 (Entities)
   - Replace [Legal name] with Entity A's legal name
   - Fill EIN, entity type (LLC/Corp), state, fiscal year, Xero org name
   - Repeat for Entity B

2. §2 (Chart of Accounts)
   - Define numbering scheme (e.g., 1000s=Assets, 2000s=Liabilities)
   - List key GL accounts (Revenue, Expenses, etc.)

3. §3 (Bank Accounts)
   - List each bank/CC account name in Xero
   - Institution (Chase, BoA, etc.), last 4 digits
   - What it's used for (operating, payroll, etc.)

4. §5 (Vendor Rules) — CRITICAL
   - AMZN MKTP → Office Supplies
   - ADOBE → Software Subscriptions
   - UBER/LYFT → Travel (flag if personal)
   - Add your own business vendors

5. §8 (Thresholds)
   - Set reclassify threshold (e.g., $500)
   - Set anomaly thresholds
```

---

### Blocker #2: Add Database 🗄️
**What:** SQLAlchemy ORM + migrations  
**Why:** POST /api/reconcile only appends to memory; data lost on crash  
**Time:** ~10 hours  
**Your Next Step:**
```bash
# 1. Create models.py
cat > models.py << 'EOF'
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Organization(Base):
    __tablename__ = 'organizations'
    id = Column(Integer, primary_key=True)
    xero_tenant_id = Column(String, unique=True)
    name = Column(String)

class Reconciliation(Base):
    __tablename__ = 'reconciliations'
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey('organizations.id'))
    bank_item_id = Column(String)
    gl_entry_id = Column(String)
    match_confidence = Column(Float)
    matched_rule = Column(String)
    created_at = Column(DateTime)
    status = Column(String)  # 'pending', 'approved', 'rejected'
EOF

# 2. Create database.py
# 3. Run migration (create tables)
# 4. Update requirements.txt: add sqlalchemy==2.0.x
# 5. Update app.py: replace reconciliation_log = [] with DB session
```

---

### Blocker #3: Add Token Refresh 🔄
**What:** OAuth middleware to refresh token before expiry  
**Why:** Access token expires in 30 min; session dies mid-reconciliation  
**Time:** ~5 hours  
**Your Next Step:**
```python
# In middleware/auth.py
from datetime import datetime, timedelta

def refresh_token_if_needed(session):
    expiry = session.get('xero_token_expiry')
    if expiry and datetime.fromisoformat(expiry) - timedelta(minutes=5) < datetime.now():
        # Token expired or expiring soon; refresh
        response = _direct_session().post(
            XERO_TOKEN_URL,
            data={'grant_type': 'refresh_token', 'refresh_token': session['xero_refresh_token']},
            headers={'Authorization': f'Basic {base64_auth}'}
        )
        # Store new token + expiry

# In app.py
@app.before_request
def before_request():
    if 'xero_token' in session:
        refresh_token_if_needed(session)
```

---

### Blocker #4: Complete API Endpoints 🔌
**What:** Implement POST /api/reconcile (currently a stub)  
**Why:** No persistence; POST endpoint doesn't save matches  
**Time:** ~8 hours  
**Your Next Step:**
```python
# Update POST /api/reconcile to insert to DB
@app.route('/api/reconcile', methods=['POST'])
def reconcile():
    data = request.json
    recon = Reconciliation(
        org_id=data['org_id'],
        bank_item_id=data['bank_item_id'],
        gl_entry_id=data['gl_entry_id'],
        match_confidence=data['confidence'],
        matched_rule=data['matched_rule'],
        status='pending'
    )
    db.add(recon)
    db.commit()
    return jsonify({'status': 'success', 'id': recon.id}), 201

# Also add:
# GET /api/reconciliations/<org_id> — list matches
# PATCH /api/reconciliations/<id> — approve/reject
# GET /api/reconciliations/<org_id>/stats — summary stats
```

---

### Blocker #5: Build Dashboard UI 🎨
**What:** Replace stub dashboard.html with working transaction table  
**Why:** Users can't see transactions or approve matches  
**Time:** ~12 hours  
**Your Next Step:**
```html
<!-- dashboard.html -->
<div id="app">
    <h1>Reconciliation Dashboard</h1>
    <select id="org-selector">Loading...</select>
    
    <div class="stats">
        <div>Total Transactions: <span id="total">—</span></div>
        <div>Matched (≥85%): <span id="matched">—</span></div>
        <div>Flagged Anomalies: <span id="anomalies">—</span></div>
    </div>
    
    <table id="txn-table">
        <thead><tr>
            <th>Date</th><th>Description</th><th>Amount</th>
            <th>Matched GL</th><th>Confidence</th><th>Status</th><th>Action</th>
        </tr></thead>
        <tbody id="txn-body"><!-- Populated by JS --></tbody>
    </table>
</div>

<script>
async function loadDashboard() {
    // Fetch organisations
    // Fetch bank transactions
    // Fetch existing reconciliations
    // Populate table
}
loadDashboard();
</script>
```

---

## 📊 TIMELINE: UNBLOCK ALL 5 BY MAY 13

```
May 6  (Today)     → Fill RULEBOOK (5h)
May 7–8            → Database setup (10h)
May 9–10           → Token refresh (5h)
May 11             → Complete endpoints (8h)
May 12–13          → Dashboard UI (12h)
                     ─────────────────
                     Total: 40 hours
                     
May 13             → Feature-freeze for QA
May 13–17          → QA phase (tests 80%+)
May 17–24          → BETA phase (tests 90%+, canary rollout)
May 24–Jun 15      → PROD phase (tests 95%+, launch)
```

---

## 📋 HOW TO PROCEED

### Step 1: Understand the Current State
Read these files in order:
1. **CLAUDE.md** (5 min) — Architecture overview
2. **ROADMAP.md** (10 min) — Phased plan
3. **PROGRESS.md** (5 min) — Tasks & tracking

### Step 2: Fill RULEBOOK (Today)
Open `RULEBOOK.md` and fill §1–5 with real data.  
This unblocks everything else.

### Step 3: Execute Blockers 1–5
Follow the task list in PROGRESS.md.  
Update status as you complete each task.

### Step 4: Test & Verify
Before moving to QA, verify:
- [ ] RULEBOOK has all rules
- [ ] Database table created
- [ ] Token refresh tested (wait 30+ min)
- [ ] POST /api/reconcile saves to DB
- [ ] Dashboard loads + shows transactions

### Step 5: Move to QA
Run gate checklist in ROADMAP.md §2.1.  
If all pass → feature-freeze, add tests.

---

## 🚨 CRITICAL RULES (Don't Skip)

1. **Fill RULEBOOK first** — Nothing works without vendor rules
2. **Database before endpoints** — Need ORM before persistence code
3. **Test token refresh** — Must verify it actually refreshes (wait 30+ min)
4. **Dashboard before QA** — No point testing if users can't see results
5. **Keep PROGRESS.md updated** — Track as you go; don't batch updates

---

## 🎓 SHREAI WORKFLOW COMPLIANCE

This project follows the **Shreai 4-phase rollout model**:

| Phase | Duration | Testing | Approval | Task |
|-------|----------|---------|----------|------|
| **DEV** | May 6–13 | Optional | None | Unblock blockers, code features |
| **QA** | May 13–17 | 80%+ required | Tech lead | Validate, stabilize |
| **BETA** | May 17–24 | 90%+ required | Council | Canary rollout (10%→100%) |
| **PROD** | May 24–Jun15 | 95%+ required | Full chain | Launch, monitor |

See ROADMAP.md for full details.

---

## ❓ IF YOU GET STUCK

1. **Add to RULEBOOK §10** (Open questions)
2. **Flag severity:** Critical / High / Low
3. **Document what you tried:** Help future sessions
4. **Do not proceed** if blocker is critical
5. **Ping team** if approval is needed (QA/BETA/PROD phases)

---

## 📞 KEY CONTACTS

- **Tech Lead:** You (architecture decisions)
- **Product:** You (feature prioritization)
- **QA:** Run tests in Phase 2
- **DevOps:** Set up deploy scripts (Phase 3–4)

---

## 🏁 SUCCESS METRICS

**Project is DONE when:**
- ✅ RULEBOOK filled (all §1–5)
- ✅ 2022–2026 reconciled (all Entity A/B years)
- ✅ 85%+ auto-match rate (confidence ≥ 0.85)
- ✅ <48h month-end close time
- ✅ Tax-ready exports generated
- ✅ Zero data loss (persistent DB)
- ✅ Zero reconciliation crashes (token refresh)

---

## 🎬 READY? START HERE:

```bash
# 1. Read documentation
cat CLAUDE.md          # 5 min (architecture)
cat ROADMAP.md        # 10 min (plan)
cat PROGRESS.md       # 5 min (tasks)

# 2. Fill RULEBOOK
vim RULEBOOK.md       # 5 hours (real data)

# 3. Track progress
# Update PROGRESS.md as you complete each task
# Mark status: [ ] → ✅ or 🔴
```

---

**Created:** May 6, 2026  
**By:** Claude (Haiku 4.5)  
**For:** Softbook Reconciliation Platform  

**Next Review:** May 13, 2026 (DEV gate)
