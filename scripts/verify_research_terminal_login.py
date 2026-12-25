"""Replay signing in to the Research Terminal against a simulated Supabase: no real account, no network.

The Magic Link case matters most. The link opens in a new tab, which does not have the PKCE verifier
that the first tab kept, so the callback page has to start the exchange again by itself."""
import base64
import json
import mimetypes
import time
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

SITE = 'https://conanxin.github.io'
SUPABASE = 'https://tkjuomnvossigbuvzbbq.supabase.co'
CONSENT = SITE + '/research-terminal/oauth/consent/?authorization_id=simulated'
USER = {'id': '00000000-0000-4000-8000-000000000001', 'aud': 'authenticated', 'role': 'authenticated',
        'email': 'reader@example.org', 'app_metadata': {}, 'user_metadata': {}, 'created_at': '2026-01-01T00:00:00Z'}
TOOLS = {'whoami': {'permission': 'OWNER'}, 'search_projects': {'projects': [{'id': 'p1', 'title': 'Simulated project'}]},
         'list_open_gates': {'gates': []}, 'search_entities': {'entities': []}, 'search_claims': {'claims': []}}


def new_session():
    part = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b'=').decode()
    token = '.'.join([part({'alg': 'HS256', 'typ': 'JWT'}), part({'sub': USER['id'], 'exp': int(time.time()) + 3600}), 'c2ln'])
    return {'access_token': token, 'token_type': 'bearer', 'expires_in': 3600, 'expires_at': int(time.time()) + 3600,
            'refresh_token': 'simulated', 'user': USER}


class Server:
    def __init__(self, root):
        self.root, self.request, self.exchanges = Path(root), {}, []

    def answer(self, route):
        url, path = route.request.url, urlsplit(route.request.url).path
        if url.startswith(SITE + '/'):
            file = self.root / unquote(path).lstrip('/')
            file = file / 'index.html' if file.is_dir() else file
            if not file.is_file():
                return route.fulfill(status=404, body='')
            return route.fulfill(body=file.read_bytes(), content_type=mimetypes.guess_type(file.name)[0] or 'text/plain')
        if not url.startswith(SUPABASE):
            return route.abort()
        body, query = route.request.post_data or '', {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if path.endswith('/oauth/authorize'):
            self.request = query
            return route.fulfill(body=f'<script>location.replace({json.dumps(CONSENT)})</script>', content_type='text/html')
        reply = {}
        if path.endswith('/oauth/token'):
            self.exchanges.append(parse_qs(body))
            reply = {'access_token': 'simulated', 'refresh_token': 'simulated', 'expires_in': 3600}
        elif path.endswith('/token'):
            reply = new_session()
        elif path.endswith('/user'):
            reply = USER
        elif '/oauth/authorizations/' in path:  # consent was given before, so Supabase answers with the redirect at once
            reply = {'redirect_url': f"{self.request['redirect_uri']}?code=simulated&state={self.request['state']}"}
        elif '/functions/' in path and body:
            call = json.loads(body)
            reply = {'jsonrpc': '2.0', 'id': call['id'], 'result': {'structuredContent': {'data': TOOLS[call['params']['name']]}}}
        route.fulfill(body=json.dumps(reply), content_type='application/json',
                      headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*, authorization'})


def check_research_terminal_login(browser, root):
    for way in ('password', 'magic link in a new tab'):
        server, context = Server(root), browser.new_context()
        context.route('**/*', server.answer)
        tab = context.new_page()
        tab.goto(SITE + '/research-terminal/')
        tab.click('#login')
        tab.wait_for_selector('#signin')
        tab.fill('#email', USER['email'])
        if way == 'password':
            tab.fill('#password', 'simulated')
            tab.click('#signin')
        else:
            tab.click('#magic')
            tab.wait_for_function("document.getElementById('msg').textContent.includes('已发送')")
            session, tab = new_session(), context.new_page()
            tab.goto(f"{CONSENT}#access_token={session['access_token']}&expires_at={session['expires_at']}"
                     '&expires_in=3600&refresh_token=simulated&token_type=bearer&type=magiclink')
        tab.wait_for_function("location.pathname==='/research-terminal/'&&document.body.innerText.includes('Research Terminal Online')", timeout=20000)
        assert len(server.exchanges) == 1 and server.exchanges[0].get('code_verifier'), (way, server.exchanges)
        context.close()
    print('RESEARCH_TERMINAL_LOGIN PASS')
