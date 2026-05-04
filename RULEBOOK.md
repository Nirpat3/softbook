# Bookkeeping Rule Book

> **How to use this file**: Upload this at the start of every session. I read it first before doing anything. When we make a decision (categorization rule, vendor mapping, treatment of a recurring item), I'll tell you the exact line to add/change. You keep this file as the single source of truth.

> **Last updated**: [date] by [you/Claude]
> **Version**: 0.1 (initial setup)

---

## 0. Session protocol (read first, every time)

1. I read this entire file before touching any data.
2. I confirm which entity we're working in.
3. I do not create vendors, GL accounts, or reclassify >$500 without asking.
4. Anything I'm unsure about → I ask, you decide, we add the rule here.
5. I am an AI assistant, not a licensed CPA. Final tax returns must be reviewed and signed by a licensed preparer.

---

## 1. Entities

### Entity A — [Legal name]
- **EIN**:
- **Entity type**: [LLC / S-corp / C-corp / Partnership / Sole prop]
- **State of formation**:
- **States where it files**:
- **Fiscal year**: [Calendar / Other]
- **Accounting method**: [Cash / Accrual]
- **Xero org name**:
- **First year of operations**:
- **Tax filing status by year**:
  - 2022: [not filed / extension filed / filed]
  - 2023: [not filed / extension filed / filed]
  - 2024: [not filed / extension filed / filed]
  - 2025: [not filed / extension filed / filed]
  - 2026: [in progress]
- **IRS notices received**: [list any CP notices, dates, amounts]

### Entity B — [Legal name]
[Same fields as above]

---

## 2. Chart of accounts conventions

- **Numbering scheme**: [e.g., 1000s = Assets, 2000s = Liabilities, 3000s = Equity, 4000s = Revenue, 5000s = COGS, 6000s = Opex]
- **New account approval**: I always ask before adding.
- **Account naming style**: [e.g., "Software - Adobe" not "Adobe Software"]

### Active GL accounts of note
| Account # | Name | Type | Notes |
|---|---|---|---|
|  |  |  |  |

---

## 3. Bank, credit card, and payment processor accounts

| Xero account name | Institution | Last 4 | Used for | Statement source |
|---|---|---|---|---|
|  |  |  |  |  |

### Stripe
- **Xero clearing account**:
- **Payout frequency**:
- **Fee account**:
- **Reconciliation rule**: [e.g., gross sale → revenue, fee → Stripe Fees, net → Stripe Clearing; payout clears against bank deposit]

### GoCardless
- **Xero clearing account**:
- **Payout frequency**:
- **Fee account**:
- **Reconciliation rule**:

---

## 4. Loans, lines of credit, equity

### Loans
| Lender | Original principal | Rate | Term | Monthly P&I | Xero liability acct | Interest acct |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

> Each loan needs its amortization schedule attached so we split principal and interest correctly every month.

### Equity / owner accounts
| Owner | % ownership | Capital contrib acct | Distribution acct | Notes |
|---|---|---|---|---|
|  |  |  |  |  |

---

## 5. Vendor & categorization rules

> **Format**: when a transaction matches the pattern, default to the listed account unless I flag it.

| Vendor / pattern | Default GL account | Notes / exceptions |
|---|---|---|
| AMZN MKTP | Office Supplies | If >$500, ask before posting |
| ADOBE | Software – Subscriptions |  |
| GOOGLE *WORKSPACE | Software – Subscriptions |  |
| UBER / LYFT | Travel – Local | Personal trips → Owner Draw |
| DELTA / UNITED / AA | Travel – Airfare | Must have business purpose |
| STRIPE PAYOUT | Stripe Clearing | Reconcile against payout report |
|  |  |  |

---

## 6. Recurring transactions

| Description | Amount | Frequency | GL account | Notes |
|---|---|---|---|---|
|  |  |  |  |  |

---

## 7. Personal vs business mixing

- **Default rule**: any transaction that looks personal → flag, don't auto-post to Owner Draw without confirmation.
- **Known personal cards used for business**: [list]
- **Known business cards used personally**: [list]
- **Reimbursement process**: [describe]

---

## 8. Thresholds and escalation

- **Reclassify without asking**: ≤ $[ ] (suggest $500)
- **New vendor without asking**: never — always ask
- **New GL account without asking**: never — always ask
- **Unexplained items aged**: > 30 days → escalate
- **AR write-off without asking**: never

---

## 9. Decisions log (specific, one-time judgments)

> Each entry: date, transaction or topic, decision, rationale.

| Date | Topic | Decision | Rationale |
|---|---|---|---|
|  |  |  |  |

---

## 10. Open questions (waiting on you)

| Date asked | Entity | Question | Status |
|---|---|---|---|
|  |  |  |  |

---

## 11. Tax filing project tracker (2022–2026)

### Per-year milestones
For each entity × year:
- [ ] Bank reconciled to statement, every month
- [ ] Credit card reconciled, every month
- [ ] Stripe / GoCardless reconciled to payout reports
- [ ] AR aged and confirmed
- [ ] AP aged and confirmed
- [ ] Loan interest/principal split matches amortization
- [ ] Equity movements confirmed with owner
- [ ] Trial balance ties; ending balances locked
- [ ] P&L and balance sheet reviewed
- [ ] Books delivered to tax preparer

### Known issues / risks
- [list anything that came up: missing months, lost statements, etc.]

---

## 12. Reporting cadence

- **Monthly close target**: by the [ ]th of the following month
- **Monthly summary**: P&L, balance sheet, cash position, AR aging, AP aging, anomalies
- **Quarterly investor packet**: revenue trend, gross margin, opex trend, cash runway, KPI dashboard, narrative
- **Annual**: tax-ready books delivered to preparer
