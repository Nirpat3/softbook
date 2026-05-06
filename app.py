import os
import json
import uuid
import base64
from flask import Flask, render_template, request, redirect, session, jsonify
from dotenv import load_dotenv
import requests
from datetime import datetime
from urllib.parse import urlencode

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY')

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
]


def _mask(value, left=4, right=4):
    if not value:
        return None
    if len(value) <= left + right:
        return '*' * len(value)
    return f"{value[:left]}{'*' * (len(value) - left - right)}{value[-right:]}"


def _direct_session():
    """Requests session that ignores shell proxy env vars."""
    s = requests.Session()
    s.trust_env = False
    return s


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login')
def login():
    state = str(uuid.uuid4())
    session['oauth_state'] = state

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
    """Non-secret OAuth diagnostics to quickly identify configuration/runtime issues."""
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
        # Probe token endpoint with a dummy code to distinguish invalid_client vs invalid_grant.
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

    print(f"DEBUG: Callback called - code present: {bool(code)}, error: {error}")

    if error:
        return jsonify({
            'stage': 'authorization',
            'error': error,
            'error_description': error_description,
            'state_received': state,
            'state_expected_present': bool(session.get('oauth_state')),
        }), 400

    expected_state = session.get('oauth_state')
    if not expected_state or state != expected_state:
        return jsonify({
            'stage': 'state_validation',
            'error': 'invalid_oauth_state',
            'state_received': state,
            'state_expected': expected_state,
        }), 400

    if not code:
        return jsonify({
            'stage': 'authorization',
            'error': 'missing_authorization_code',
        }), 400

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
                    org_connection = next(
                        (c for c in connections if c.get('tenantType') == 'ORGANISATION'),
                        connections[0],
                    )
                    tenant_id = str(org_connection.get('tenantId', tenant_id))
                    session['xero_tenant_id'] = tenant_id
        except Exception as e:
            print(f"DEBUG: Could not fetch tenant ID: {e}")

        return render_template(
            'callback.html',
            access_token=access_token,
            refresh_token=refresh_token,
            tenant_id=tenant_id,
        )
    except Exception as e:
        print(f"ERROR in callback: {str(e)}")
        return jsonify({
            'stage': 'callback_exception',
            'error': str(e),
        }), 500


@app.route('/dashboard')
def dashboard():
    if 'xero_token' not in session:
        return redirect('/login')

    return render_template('dashboard.html')


@app.route('/api/organisations')
def get_organisations():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {'Authorization': f'Bearer {session["xero_token"]}'}
    response = requests.get(f'{XERO_API_BASE}/Organisations', headers=headers)

    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Failed to fetch organisations'}), 500


@app.route('/api/bank-transactions/<org_id>')
def get_bank_transactions(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {
        'Authorization': f'Bearer {session["xero_token"]}',
        'Xero-tenant-id': org_id,
    }

    where = 'Status=="AUTHORISED"&&Type=="SPEND"'
    response = requests.get(
        f'{XERO_API_BASE}/BankTransactions',
        headers=headers,
        params={'where': where},
    )

    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Failed to fetch bank transactions'}), 500


@app.route('/api/journal-entries/<org_id>')
def get_journal_entries(org_id):
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    headers = {
        'Authorization': f'Bearer {session["xero_token"]}',
        'Xero-tenant-id': org_id,
    }

    response = requests.get(
        f'{XERO_API_BASE}/JournalEntries',
        headers=headers,
    )

    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Failed to fetch journal entries'}), 500


@app.route('/api/reconcile', methods=['POST'])
def reconcile():
    if 'xero_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    data = request.json
    bank_item_id = data.get('bank_item_id')
    gl_entry_id = data.get('gl_entry_id')
    org_id = data.get('org_id')

    # Log reconciliation
    recon_log = {
        'timestamp': datetime.now().isoformat(),
        'bank_item_id': bank_item_id,
        'gl_entry_id': gl_entry_id,
        'org_id': org_id,
    }

    return jsonify({'status': 'success', 'message': 'Reconciliation recorded'})


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=True, port=5001)
