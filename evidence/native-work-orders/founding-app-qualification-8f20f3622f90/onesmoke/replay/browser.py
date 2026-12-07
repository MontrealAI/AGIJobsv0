import functools, hashlib, http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
app = Path(os.environ['ONEBOX_APP']).resolve()
out = Path(os.environ['ONEBOX_OUTPUT']).resolve()
h = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
requested = []
errors = []

def gitblob(path):
    data = path.read_bytes()
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\x00' + data).hexdigest()
expected = {'package.json': 'd49899c805df888d405e3c308fab17be5336d765', 'package-lock.json': '2a558272ccbe563465f4674190cb76876e50fecd', 'src/components/MermaidDiagram.tsx': 'd8b5c321b5a5d36f9f2218a3a487557d09921a2c'}
for path, blob in expected.items():
    assert gitblob(app / path) == blob, path
assert json.loads((app / 'node_modules/mermaid/package.json').read_text())['version'] == '10.9.8'

class Server(http.server.SimpleHTTPRequestHandler):

    def log_message(self, *args):
        pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Server, directory=str(app / 'served')))
thread = threading.Thread(target=srv.serve_forever, daemon=True)
thread.start()
url = 'http://127.0.0.1:' + str(srv.server_address[1])
print('Starting Chrome for Testing', flush=True)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ['CHROME_HEADLESS_SHELL'], headless=True, chromium_sandbox=False, args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-proxy-server'], timeout=30000)
        print('Current browser', b.version, flush=True)
        assert b.version == '151.0.7922.34'
        c = b.new_context(viewport={'width': 900, 'height': 360}, reduced_motion='reduce')
        pg = c.new_page()
        pg.set_default_timeout(25000)
        pg.on('pageerror', lambda e: errors.append(str(e)))

        def route(rt):
            target = rt.request.url
            if target.startswith(url + '/'):
                requested.append(target[len(url):])
                rt.continue_()
            else:
                errors.append('Unexpected request outside isolated fixture')
                rt.abort()
        pg.route('**/*', route)
        pg.goto(url + '/', wait_until='domcontentloaded')
        svg = pg.get_by_role('img', name='Work order dependency').locator('svg')
        svg.wait_for(state='visible')
        nodes = svg.locator('g.node')
        first = [x.strip() for x in nodes.all_text_contents()]
        assert first == ['Commission', 'Validate'], (first, errors, pg.locator('body').inner_text())
        oldid = svg.get_attribute('id')
        a = pg.evaluate('({...window.oneboxProbe})')
        assert a['sanitizerVersion'] == '3.5.0' and a['sanitizedElements'] > 0, a
        pg.get_by_role('button', name='Next diagram').click()
        pg.wait_for_function("document.querySelector('[role=img] svg')?.id !== " + json.dumps(oldid) + " && document.querySelector('[role=img] svg')?.textContent?.includes('Settle')")
        second = [x.strip() for x in svg.locator('g.node').all_text_contents()]
        assert second == ['Validate', 'Settle'], (second, errors)
        z = pg.evaluate('({...window.oneboxProbe})')
        rect = svg.bounding_box()
        assert rect and rect['width'] > 0 and (rect['height'] > 0) and (z['sanitizedElements'] > a['sanitizedElements']) and (not errors) and (pg.get_by_role('alert').count() == 0)
        pg.screenshot(path=str(out / 'rendered-component.png'))
        report = {'sourceCommit': '8f20f3622f909754c117db35a077d4fbe9c3efd5', 'componentGitBlob': 'd8b5c321b5a5d36f9f2218a3a487557d09921a2c', 'lockGitBlob': '2a558272ccbe563465f4674190cb76876e50fecd', 'lockSha256': h(app / 'package-lock.json'), 'componentSha256': h(app / 'src/components/MermaidDiagram.tsx'), 'browser': b.version, 'node': 'v22.23.3', 'npm': '10.8.2', 'mermaid': '10.9.8', 'dompurify': a['sanitizerVersion'], 'mode': 'Full npm ci; actual component mount and update in Chromium. Observational sanitizer hook. Local fixture only.', 'firstRenderedLabels': first, 'secondRenderedLabels': second, 'sanitizedElementsAfterMount': a['sanitizedElements'], 'sanitizedElementsAfterUpdate': z['sanitizedElements'], 'svgVisible': True, 'svgBoundingBox': rect, 'publicRequests': False, 'requestPaths': requested, 'pageErrors': errors, 'bundleSha256': h(app / 'served/bundle.js'), 'screenshotSha256': h(out / 'rendered-component.png')}
        (out / 'browser-receipt.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report), flush=True)
        b.close()
finally:
    srv.shutdown()
    srv.server_close()
