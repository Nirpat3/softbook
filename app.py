import os
import json
import uuid
import base64
import sqlite3
import hashlib
from flask import Flask, render_template, request, redirect, session, jsonify, g
from dotenv import load_dotenv
import requests
from datetime import datetime
from urllib.parse import urlencode

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY')
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=os.getenv('SESSION_COOKIE_SECURE', 'true').lower() == 'true',
    SESSION_COOKIE_SAMESITE=os.getenv('SESSION_COOKIE_SAMESITE', 'Lax'),
    PERMANENT_SESSION_LIFETIME=int(os.getenv('SESSION_TTL_SECONDS', '3600')),
)

XERO_CLIENT_ID = os.getenv('XERO_CLIENT_ID')
XERO_CLIENT_SECRET = os.getenv('XERO_CLIENT_SECRET')
XERO_REDIRECT_URI = os.getenv('XERO_REDIRECT_URI')

XERO_AUTH_URL = 'https://login.xero.com/identity/connect/authorize'
XERO_TOKEN_URL = 'https://identity.xero.com/connect/token'
XERO_CONNECTIONS_URL = 'https://api.xero.com/connections'
XERO_API_BASE = 'https://api.xero.com/api.xro/2.0'
XERO_SCOPES = [
    'openid',
    'profile',
    'email',
    'offline_access',
    'accounting.transactions.read',
]

DB_PATH = os.path.join(os.path.dirname(__file__), 'softbook.db')


def _mask(value, left=4, right=4):
    if not value:
        return None
    if len(value) <= left + right:
        return '*' * len(value)
    return f"{value[:left]}{'*' * (len(value) - left - right)}{value[-right:]}"


def _direct_session():
    s = requests.Session()
    s.trust_env = False
    return s


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        '''
        CREATE TABLE IF NOT EXISTS reconciliation_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            org_id TEXT NOT NULL,
            bank_item_id TEXT NOT NULL,
            gl_entry_id TEXT,
            status TEXT NOT NULL DEFAULT 'matched',
            notes TEXT,
            created_at TEXT NOT NULL,
            prev_hash TEXT,
            event_hash TEXT,
            actor TEXT,
            payload_json TEXT
        );

        CREATE TABLE IF NOT EXISTS transaction_annotations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            org_id TEXT NOT NULL,
            bank_item_id TEXT NOT NULL,
            notes TEXT DEFAULT '',
            description TEXT DEFAULT '',
            comment TEXT DEFAULT '',
            updated_at TEXT NOT NULL,
            UNIQUE(org_id, bank_item_id)
        );

        CREATE INDEX IF NOT EXISTS idx_recon_org_item ON reconciliation_events(org_id, bank_item_id);
        CREATE INDEX IF NOT EXISTS idx_recon_org_created ON reconciliation_events(org_id, created_at);

        CREATE TABLE IF NOT EXISTS login_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            status TEXT NOT NULL,
            ip_address TEXT,
            user_agent TEXT,
            org_id TEXT,
            details_json TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_login_audit_created ON login_audit(created_at);
        CREATE INDEX IF NOT EXISTS idx_login_audit_event ON login_audit(event_type, status);
        '''
    )
    _ensure_column(db, 'reconciliation_events', 'prev_hash', 'TEXT')
    _ensure_column(db, 'reconciliation_events', 'event_hash', 'TEXT')
    _ensure_column(db, 'reconciliation_events', 'actor', 'TEXT')
    _ensure_column(db, 'reconciliation_events', 'payload_json', 'TEXT')
    db.commit()
    db.close()


def _ensure_column(db, table_name, column_name, column_type):
    rows = db.execute(f"PRAGMA table_info({table_name})").fetchall()
    cols = {r[1] for r in rows}
    if column_name not in cols:
        db.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")


def _ensure_csrf_token():
    if 'csrf_token' not in session:
        session['csrf_token'] = uuid.uuid4().hex


def _compute_event_hash(prev_hash, payload):
    canonical = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    raw = f"{prev_hash or ''}|{canonical}"
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def _log_audit_event(db, org_id, bank_item_id, gl_entry_id, status, notes, actor, payload):
    now = datetime.utcnow().isoformat()
    last = db.execute(
        'SELECT event_hash FROM reconciliation_events WHERE org_id = ? ORDER BY id DESC LIMIT 1',
        (org_id,),
    ).fetchone()
    prev_hash = last['event_hash'] if last else ''
    event_hash = _compute_event_hash(prev_hash, payload)
    db.execute(
        '''
        INSERT INTO reconciliation_events (
            org_id, bank_item_id, gl_entry_id, status, notes, created_at,
            prev_hash, event_hash, actor, payload_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (
            org_id,
            bank_item_id,
            gl_entry_id,
            status,
            notes,
            now,
            prev_hash,
            event_hash,
            actor,
            json.dumps(payload, separators=(',', ':')),
        ),
    )
    return event_hash


def _client_ip():
    xff = request.headers.get('X-Forwarded-For', '')
    if xff:
        return xff.split(',')[0].strip()
    return request.remote_addr


def _log_login_event(event_type, status, org_id=None, details=None):
    db = get_db()
    db.execute(
        '''
        INSERT INTO login_audit (event_type, status, ip_address, user_agent, org_id, details_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        (
            event_type,
            status,
            _client_ip(),
            request.headers.get('User-Agent'),
            org_id,
            json.dumps(details or {}, separators=(',', ':')),
            datetime.utcnow().isoformat(),
        ),
    )
    db.commit()


def _get_user_role():
    return (session.get('user_role') or os.getenv('DEFAULT_USER_ROLE', 'admin')).lower()


def _require_role(*allowed_roles):
    role = _get_user_role()
    if role not in {r.lower() for r in allowed_roles}:
        return jsonify({'error': 'Forbidden', 'required_roles': list(allowed_roles), 'current_role': role}), 403
    return None


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


@app.route('/')
def index():
    return render_template('index.html')


@app.before_request
def security_filters():
    _ensure_csrf_token()
    if request.path.startswith('/api/') and request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        if request.path == '/api/csrf-token':
            return None
        header_token = request.headers.get('X-CSRF-Token')
        if not header_token or header_token != session.get('csrf_token'):
            return jsonify({'error': 'Invalid CSRF token'}), 403
    return None


@app.route('/login')
def login():
    state = str(uuid.uuid4())
    session['oauth_state'] = state
    _log_login_event('oauth_login_start', 'success')

    params = {
        'response_type': 'code',
        'client_id': XERO_CLIENT_ID,
        'redirect_uri': XERO_REDIRECT_URI,
        'state': state,
        'scope': ' '.join(XERO_SCOPES),
    }

    auth_url = f"{XERO_AUTH_URL}?{urlencode(params)}"
    print(f"DEBUG: Redirecting to {auth_url}")
    return redirect(auth_url)


@app.route('/health/auth-debug')
def auth_debug():
    status = {
        'xero_client_id_present': bool(XERO_CLIENT_ID),
        'xero_client_id_masked': _mask(XERO_CLIENT_ID, 6, 4),
        'xero_client_secret_present': bool(XERO_CLIENT_SECRET),
        'xero_client_secret_masked': _mask(XERO_CLIENT_SECRET, 2, 2),
        'redirect_uri': XERO_REDIRECT_URI,
        'scopes': XERO_SCOPES,
        'session_oauth_state_present': bool(session.get('oauth_state')),
    }

    try:
        basic = base64.b64encode(f"{XERO_CLIENT_ID or ''}:{XERO_CLIENT_SECRET or ''}".encode()).decode()
        probe = _direct_session().post(
            XERO_TOKEN_URL,
            data={
                'grant_type': 'authorization_code',
                'code': 'debug_dummy_code',
                'redirect_uri': XERO_REDIRECT_URI,
            },
            headers={
                'Authorization': f'Basic {basic}',
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
                'User-Agent': 'Softbook-OAuth-Debug/1.0',
            },
            timeout=10,
        )
        status['token_probe_status'] = probe.status_code
        try:
            status['token_probe_body'] = probe.json()
        except Exception:
            status['token_probe_body'] = {'raw': probe.text[:500]}
    except Exception as e:
        status['token_probe_error'] = str(e)

    return jsonify(status)


@app.route('/callback')
def callback():
    code = request.args.get('code')
    state = request.args.get('state')
    error = request.args.get('error')
    error_description = request.args.get('error_description')

    if error:
        _log_login_event('oauth_callback', 'failed', details={'error': error, 'error_description': error_description})
        return jsonify({
            'stage': 'authorization',
            'error': error,
            'error_description': error_description,
            'state_received': state,
            'state_expected_present': bool(session.get('oauth_state')),
        }), 400

    expected_state = session.get('oauth_state')
    if not expected_state or state != expected_state:
        _log_login_event('oauth_callback', 'failed', details={'error': 'invalid_oauth_state'})
        return jsonify({
            'stage': 'state_validation',
            'error': 'invalid_oauth_state',
            'state_received': state,
            'state_expected': expected_state,
        }), 400

    if not code:
        _log_login_event('oauth_callback', 'failed', details={'error': 'missing_authorization_code'})
        return jsonify({'stage': 'authorization', 'error': 'missing_authorization_code'}), 400

    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': XERO_REDIRECT_URI,
    }

    try:
        basic = base64.b64encode(f"{XERO_CLIENT_ID}:{XERO_CLIENT_SECRET}".encode()).decode()
        response = _direct_session().post(
            XERO_TOKEN_URL,
            data=token_data,
            headers={
                'Authorization': f'Basic {basic}',
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
                'User-Agent': 'Softbook-OAuth/1.0',
            },
            timeout=15,
        )
        if response.status_code != 200:
            body = response.text
            try:
                body = response.json()
            except Exception:
                pass
            _log_login_event('oauth_callback', 'failed', details={'error': 'token_exchange_failed', 'status_code': response.status_code})
            return jsonify({
                'stage': 'token_exchange',
                'error': 'token_exchange_failed',
                'status_code': response.status_code,
                'response': body,
                'redirect_uri': XERO_REDIRECT_URI,
                'client_id_masked': _mask(XERO_CLIENT_ID, 6, 4),
            }), 400

        token = response.json()
        access_token = token['access_token']
        refresh_token = token.get('refresh_token')

        session['xero_token'] = access_token
        session['xero_refresh_token'] = refresh_token

        tenant_id = 'No tenant found'
        try:
            conn_response = _direct_session().get(
                XERO_CONNECTIONS_URL,
                headers={'Authorization': f'Bearer {access_token}'},
                timeout=10,
            )
            if conn_response.status_code == 200:
                connections = conn_response.json() or []
                if connections:
                    org_connection = next((c for c in connections if c.get('tenantType') == 'ORGANISATION'), connections[0])
                    tenant_id = str(org_connection.get('tenantId', tenant_id))
                    session['xero_tenant_id'] = tenant_id
        except Exception as e:
            print(f"DEBUG: Could not fetch tenant ID: {e}")

        _log_login_event('oauth_callback', 'success', org_id=tenant_id)
        return render_template('callback.html', tenant_id=tenant_id)
    except Exception as e:
        _log_login_event('oauth_callback', 'failed', details={'error': str(e)})
        return jsonify({'stage': 'callback_exception', 'error': str(e)}), 500


@app.route('/dashboard')
def dashboard():
    if 'xero_token' not in session:
        return redirect('/login')
    return render_template('dashboard.html')


@app.route('/status')
def status_page():
    if 'xero_token' not in session:
        return redirect('/login')
    return render_template('status.html')


@app.route('/api/csrf-token')
def csrf_token():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    _ensure_csrf_token()
    return jsonify({'csrf_token': session['csrf_token']})


@app.route('/api/organisations')
def get_organisations():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {'Authorization': f'Bearer {session["xero_token"]}'}
    response = _direct_session().get(f'{XERO_API_BASE}/Organisations', headers=headers, timeout=20)

    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Failed to fetch organisations', 'status': response.status_code, 'body': response.text[:500]}), 500


@app.route('/api/health/status')
def health_status():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    token_present = bool(session.get('xero_token'))
    tenant_id = session.get('xero_tenant_id')
    status = {
        'timestamp': datetime.utcnow().isoformat(),
        'token_present': token_present,
        'tenant_id': tenant_id,
        'connection_ok': False,
        'connections_count': 0,
        'disconnect_signals_24h': 0,
        'recent_auth_failures_24h': 0,
        'errors': [],
    }

    try:
        resp = _direct_session().get(
            XERO_CONNECTIONS_URL,
            headers={'Authorization': f'Bearer {session["xero_token"]}'},
            timeout=15,
        )
        if resp.status_code == 200:
            cons = resp.json() or []
            status['connection_ok'] = True
            status['connections_count'] = len(cons)
            status['connections'] = [{
                'tenantId': c.get('tenantId'),
                'tenantName': c.get('tenantName'),
                'tenantType': c.get('tenantType'),
                'createdDateUtc': c.get('createdDateUtc'),
            } for c in cons]
        else:
            status['errors'].append({'source': 'xero_connections', 'status_code': resp.status_code, 'body': resp.text[:300]})
    except Exception as e:
        status['errors'].append({'source': 'xero_connections', 'error': str(e)})

    db = get_db()
    cutoff = datetime.utcnow().timestamp() - 86400
    rows = db.execute(
        '''
        SELECT event_type, status, created_at
        FROM login_audit
        '''
    ).fetchall()
    disconnect_signals = 0
    auth_failures = 0
    for r in rows:
        try:
            ts = datetime.fromisoformat(r['created_at']).timestamp()
        except Exception:
            continue
        if ts < cutoff:
            continue
        if r['event_type'] == 'oauth_disconnect':
            disconnect_signals += 1
        if r['event_type'] == 'oauth_callback' and r['status'] == 'failed':
            auth_failures += 1
    status['disconnect_signals_24h'] = disconnect_signals
    status['recent_auth_failures_24h'] = auth_failures
    return jsonify(status)


@app.route('/api/audit/logins')
def login_audit_list():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    role_error = _require_role('admin', 'auditor', 'accountant')
    if role_error:
        return role_error

    limit = min(int(request.args.get('limit', '100')), 500)
    db = get_db()
    rows = db.execute(
        '''
        SELECT id, event_type, status, ip_address, user_agent, org_id, details_json, created_at
        FROM login_audit
        ORDER BY id DESC
        LIMIT ?
        ''',
        (limit,),
    ).fetchall()
    items = []
    for r in rows:
        item = dict(r)
        try:
            item['details'] = json.loads(item.pop('details_json') or '{}')
        except Exception:
            item['details'] = {}
            item.pop('details_json', None)
        items.append(item)
    return jsonify({'items': items})


@app.route('/api/bank-transactions/<org_id>')
def get_bank_transactions(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {
        'Authorization': f'Bearer {session["xero_token"]}',
        'Xero-tenant-id': org_id,
    }

    where = 'Status=="AUTHORISED"'
    response = _direct_session().get(
        f'{XERO_API_BASE}/BankTransactions',
        headers=headers,
        params={'where': where, 'order': 'Date DESC'},
        timeout=30,
    )

    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Failed to fetch bank transactions', 'status': response.status_code, 'body': response.text[:500]}), 500


@app.route('/api/journal-entries/<org_id>')
def get_journal_entries(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {
        'Authorization': f'Bearer {session["xero_token"]}',
        'Xero-tenant-id': org_id,
    }

    response = _direct_session().get(f'{XERO_API_BASE}/JournalEntries', headers=headers, timeout=30)

    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Failed to fetch journal entries'}), 500


@app.route('/api/reconcile', methods=['POST'])
def reconcile():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    role_error = _require_role('admin', 'accountant')
    if role_error:
        return role_error

    data = request.json or {}
    bank_item_id = data.get('bank_item_id')
    gl_entry_id = data.get('gl_entry_id')
    org_id = data.get('org_id')
    notes = data.get('notes', '')

    if not bank_item_id or not org_id:
        return jsonify({'error': 'bank_item_id and org_id are required'}), 400

    actor = session.get('user_email', 'session_user')
    payload = {
        'action': 'reconcile',
        'org_id': org_id,
        'bank_item_id': bank_item_id,
        'gl_entry_id': gl_entry_id,
        'notes': notes,
    }
    db = get_db()
    event_hash = _log_audit_event(db, org_id, bank_item_id, gl_entry_id, 'matched', notes, actor, payload)
    db.commit()

    return jsonify({'status': 'success', 'message': 'Reconciliation recorded', 'event_hash': event_hash})


@app.route('/api/reconciliations/<org_id>')
def get_reconciliations(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    db = get_db()
    rows = db.execute(
        'SELECT id, org_id, bank_item_id, gl_entry_id, status, notes, created_at FROM reconciliation_events WHERE org_id = ? ORDER BY created_at DESC',
        (org_id,),
    ).fetchall()
    return jsonify({'items': [dict(r) for r in rows]})


@app.route('/api/transaction-details/<org_id>/<bank_item_id>', methods=['GET', 'PATCH'])
def transaction_details(org_id, bank_item_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    if request.method == 'PATCH':
        role_error = _require_role('admin', 'accountant')
        if role_error:
            return role_error

    db = get_db()

    if request.method == 'PATCH':
        payload = request.json or {}
        notes = payload.get('notes', '')
        description = payload.get('description', '')
        comment = payload.get('comment', '')
        now = datetime.utcnow().isoformat()

        db.execute(
            '''
            INSERT INTO transaction_annotations (org_id, bank_item_id, notes, description, comment, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(org_id, bank_item_id)
            DO UPDATE SET notes=excluded.notes, description=excluded.description, comment=excluded.comment, updated_at=excluded.updated_at
            ''',
            (org_id, bank_item_id, notes, description, comment, now),
        )
        db.commit()

    details_row = db.execute(
        'SELECT notes, description, comment, updated_at FROM transaction_annotations WHERE org_id = ? AND bank_item_id = ?',
        (org_id, bank_item_id),
    ).fetchone()

    history = db.execute(
        'SELECT id, bank_item_id, gl_entry_id, status, notes, created_at FROM reconciliation_events WHERE org_id = ? AND bank_item_id = ? ORDER BY created_at DESC',
        (org_id, bank_item_id),
    ).fetchall()

    return jsonify({
        'annotation': dict(details_row) if details_row else {'notes': '', 'description': '', 'comment': '', 'updated_at': None},
        'history': [dict(r) for r in history],
    })


@app.route('/api/audit/verify/<org_id>')
def verify_audit_chain(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    role_error = _require_role('admin', 'auditor', 'accountant')
    if role_error:
        return role_error

    db = get_db()
    rows = db.execute(
        '''
        SELECT id, prev_hash, event_hash, payload_json
        FROM reconciliation_events
        WHERE org_id = ?
        ORDER BY id ASC
        ''',
        (org_id,),
    ).fetchall()

    expected_prev = ''
    broken = []
    for r in rows:
        payload = {}
        try:
            payload = json.loads(r['payload_json'] or '{}')
        except Exception:
            payload = {}
        expected_hash = _compute_event_hash(expected_prev, payload)
        if (r['prev_hash'] or '') != expected_prev or (r['event_hash'] or '') != expected_hash:
            broken.append({
                'id': r['id'],
                'expected_prev_hash': expected_prev,
                'actual_prev_hash': r['prev_hash'],
                'expected_event_hash': expected_hash,
                'actual_event_hash': r['event_hash'],
            })
        expected_prev = r['event_hash'] or expected_prev

    return jsonify({
        'org_id': org_id,
        'verified_at': datetime.utcnow().isoformat(),
        'total_events': len(rows),
        'valid': len(broken) == 0,
        'broken_count': len(broken),
        'broken_events': broken[:50],
    })


@app.route('/api/dashboard-summary/<org_id>')
def dashboard_summary(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {
        'Authorization': f'Bearer {session["xero_token"]}',
        'Xero-tenant-id': org_id,
    }

    tx_resp = _direct_session().get(
        f'{XERO_API_BASE}/BankTransactions',
        headers=headers,
        params={'where': 'Status=="AUTHORISED"', 'order': 'Date DESC'},
        timeout=30,
    )
    txs = []
    if tx_resp.status_code == 200:
        txs = (tx_resp.json() or {}).get('BankTransactions', [])

    db = get_db()
    recon_rows = db.execute('SELECT bank_item_id, created_at FROM reconciliation_events WHERE org_id = ?', (org_id,)).fetchall()
    recon_set = {r['bank_item_id'] for r in recon_rows}

    total = len(txs)
    matched = sum(1 for t in txs if t.get('BankTransactionID') in recon_set)
    pending = max(0, total - matched)

    current_balance = 0.0
    for t in txs:
        line_items = t.get('LineItems') or []
        amt = float(line_items[0].get('LineAmount', 0) if line_items else 0)
        if t.get('Type') == 'RECEIVE':
            current_balance += amt
        else:
            current_balance -= abs(amt)

    attention = []
    for t in txs[:200]:
        tid = t.get('BankTransactionID')
        if tid in recon_set:
            continue
        line_items = t.get('LineItems') or []
        amount = abs(float(line_items[0].get('LineAmount', 0) if line_items else 0))
        if amount >= 500:
            attention.append({
                'type': 'high_value_unreconciled',
                'bank_item_id': tid,
                'description': (line_items[0].get('Description') if line_items else 'Bank transaction') or 'Bank transaction',
                'amount': amount,
            })

    last_sync = datetime.utcnow().isoformat()
    return jsonify({
        'kpis': {
            'current_balance': round(current_balance, 2),
            'reconciled_count': matched,
            'pending_count': pending,
            'total_count': total,
            'last_sync': last_sync,
        },
        'attention': attention[:20],
    })


@app.route('/logout')
def logout():
    _log_login_event('logout', 'success', org_id=session.get('xero_tenant_id'))
    session.clear()
    return redirect('/')


@app.route('/disconnect', methods=['POST'])
def disconnect():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    role_error = _require_role('admin', 'accountant')
    if role_error:
        return role_error

    tenant_id = session.get('xero_tenant_id')
    details = {}
    try:
        if tenant_id:
            resp = _direct_session().delete(
                XERO_CONNECTIONS_URL,
                headers={
                    'Authorization': f'Bearer {session.get("xero_token")}',
                    'Xero-tenant-id': tenant_id,
                },
                timeout=15,
            )
            details = {'xero_disconnect_status': resp.status_code, 'xero_disconnect_body': resp.text[:300]}
        else:
            details = {'xero_disconnect_status': 'skipped_no_tenant'}
    except Exception as e:
        details = {'xero_disconnect_error': str(e)}

    _log_login_event('oauth_disconnect', 'success', org_id=tenant_id, details=details)
    session.pop('xero_token', None)
    session.pop('xero_refresh_token', None)
    session.pop('xero_tenant_id', None)
    return jsonify({'status': 'success', 'message': 'Disconnected from Xero'})


@app.route('/reconnect')
def reconnect():
    if 'xero_token' in session:
        _log_login_event('oauth_reconnect_start', 'success', org_id=session.get('xero_tenant_id'))
    session.pop('xero_token', None)
    session.pop('xero_refresh_token', None)
    session.pop('xero_tenant_id', None)
    return redirect('/login')


init_db()

if __name__ == '__main__':
    debug_enabled = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(debug=debug_enabled, port=5001)
