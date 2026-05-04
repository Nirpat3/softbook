import re
import json
from datetime import datetime, timedelta
from difflib import SequenceMatcher
import pandas as pd

class ReconciliationEngine:
    """Transaction matcher and categorizer using RULEBOOK rules."""

    def __init__(self, rulebook_path="RULEBOOK.md"):
        self.rules = self._load_rules(rulebook_path)
        self.reconciliation_log = []

    def _load_rules(self, rulebook_path):
        """Parse RULEBOOK.md and extract vendor categorization rules."""
        rules = {}
        try:
            with open(rulebook_path, 'r') as f:
                content = f.read()
                # Extract vendor rules from section 5
                if '## 5. Vendor & categorization rules' in content:
                    section = content.split('## 5. Vendor & categorization rules')[1]
                    section = section.split('---')[0]
                    # Parse table rows
                    lines = section.split('\n')
                    for line in lines:
                        if '|' in line and 'Vendor' not in line and line.strip().startswith('|'):
                            parts = [p.strip() for p in line.split('|')]
                            if len(parts) >= 3:
                                vendor_pattern = parts[1]
                                gl_account = parts[2]
                                if vendor_pattern and gl_account:
                                    rules[vendor_pattern] = gl_account
        except FileNotFoundError:
            pass
        return rules

    def match_transactions(self, bank_items, gl_entries, threshold=0.85):
        """
        Match unmatched bank items to GL entries.
        Returns: list of matches with confidence scores.
        """
        matches = []

        for bank_item in bank_items:
            best_match = None
            best_score = 0

            for gl_entry in gl_entries:
                score = self._calculate_match_score(bank_item, gl_entry)

                if score > best_score:
                    best_score = score
                    best_match = gl_entry

            if best_score >= threshold:
                matches.append({
                    'bank_item': bank_item,
                    'gl_entry': best_match,
                    'confidence': round(best_score, 2),
                    'match_type': self._get_match_type(bank_item, best_match)
                })

        return matches

    def _calculate_match_score(self, bank_item, gl_entry):
        """Calculate match confidence (0-1) based on description, amount, date."""
        score = 0

        # Description similarity
        bank_desc = bank_item.get('description', '').lower()
        gl_desc = gl_entry.get('description', '').lower()
        description_similarity = SequenceMatcher(None, bank_desc, gl_desc).ratio()
        score += description_similarity * 0.5

        # Amount exact match
        bank_amount = float(bank_item.get('amount', 0))
        gl_amount = float(gl_entry.get('amount', 0))
        if abs(bank_amount - gl_amount) < 0.01:
            score += 0.3
        elif abs(bank_amount - gl_amount) / max(abs(bank_amount), abs(gl_amount)) < 0.05:
            score += 0.15

        # Date proximity (within 3 days)
        bank_date = datetime.fromisoformat(bank_item.get('date', '2000-01-01'))
        gl_date = datetime.fromisoformat(gl_entry.get('date', '2000-01-01'))
        day_diff = abs((bank_date - gl_date).days)
        if day_diff <= 3:
            score += 0.2
        elif day_diff <= 7:
            score += 0.1

        return min(score, 1.0)

    def categorize_transaction(self, transaction):
        """
        Apply RULEBOOK rules to auto-categorize a transaction.
        Returns: (gl_account, confidence, rule_matched)
        """
        description = transaction.get('description', '').upper()

        for vendor_pattern, gl_account in self.rules.items():
            if re.search(re.escape(vendor_pattern.upper()), description):
                return (gl_account, 1.0, vendor_pattern)

        return (None, 0.0, None)

    def flag_anomalies(self, transactions, threshold_amount=500):
        """Flag transactions that need review."""
        anomalies = []

        for txn in transactions:
            flags = []
            amount = abs(float(txn.get('amount', 0)))

            if amount > threshold_amount:
                flags.append(f'Amount exceeds ${threshold_amount}')

            if not txn.get('gl_account'):
                flags.append('Missing GL categorization')

            if txn.get('description', '').lower() in ['personal', 'draw', 'owner']:
                flags.append('Possibly personal transaction')

            if flags:
                anomalies.append({
                    'transaction': txn,
                    'flags': flags
                })

        return anomalies

    def log_reconciliation(self, bank_item_id, gl_entry_id, match_type, notes=''):
        """Log a reconciliation decision."""
        self.reconciliation_log.append({
            'timestamp': datetime.now().isoformat(),
            'bank_item_id': bank_item_id,
            'gl_entry_id': gl_entry_id,
            'match_type': match_type,
            'notes': notes
        })

    def export_reconciliation_report(self, filename='reconciliation_report.json'):
        """Export reconciliation log to file."""
        with open(filename, 'w') as f:
            json.dump(self.reconciliation_log, f, indent=2)
        return filename

    def get_stats(self):
        """Return reconciliation statistics."""
        return {
            'total_reconciliations': len(self.reconciliation_log),
            'reconciliation_rules_count': len(self.rules),
            'last_reconciliation': self.reconciliation_log[-1]['timestamp'] if self.reconciliation_log else None
        }
