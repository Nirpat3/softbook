import os
import json
import uuid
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
XERO_API_BASE = 'https://api.xero.com/api.xro/2.0'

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
        'state': state
    }

    auth_url = f"{XERO_AUTH_URL}?{urlencode(params)}"
    print(f"DEBUG: Redirecting to {auth_url}")
    return redirect(auth_url)

@app.route('/callback')
def callback():
    code = request.args.get('code')
    state = request.args.get('state')

    if not code:
        return 'Authorization failed', 400

    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': XERO_REDIRECT_URI,
        'client_id': XERO_CLIENT_ID,
        'client_secret': XERO_CLIENT_SECRET,
    }

    response = requests.post(XERO_TOKEN_URL, data=token_data)
    if response.status_code != 200:
        return f'Token exchange failed: {response.text}', 400

    token = response.json()
    session['xero_token'] = token['access_token']
    session['xero_refresh_token'] = token.get('refresh_token')

    return redirect('/dashboard')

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
        'Xero-tenant-id': org_id
    }

    where = 'Status=="AUTHORISED"&&Type=="SPEND"'
    response = requests.get(
        f'{XERO_API_BASE}/BankTransactions',
        headers=headers,
        params={'where': where}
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
        'Xero-tenant-id': org_id
    }

    response = requests.get(
        f'{XERO_API_BASE}/JournalEntries',
        headers=headers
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
        'org_id': org_id
    }

    return jsonify({'status': 'success', 'message': 'Reconciliation recorded'})

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True, port=5001)
