"""R7: real Chrome/HTTP integration. Requires Chrome and websocket-client."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mykb.store import Store
from mykb.server import make_server


def main():
    import websocket
    chrome = shutil.which('google-chrome') or shutil.which('chromium')
    if not chrome: raise RuntimeError('Chrome is required')
    output = ROOT / '.assurance'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='mykb-browser-') as tmp:
        kb = Store.initialize(Path(tmp) / 'kb')
        first = kb.capture('Ontology storage', 'Graph storage evidence', 'test:browser', 'concept')['node']['id']
        second = kb.capture('Storage practice', 'Graph storage practice', 'test:browser', 'best-practice')['node']['id']
        kb.capture('<script>inert</script>', 'Unrelated meeting minutes', 'test:browser', 'meeting')
        kb.decide(kb.propose_link(second, 'supports', first, 'Fixture evidence'), True, 'test fixture')
        with make_server(kb.path, 0) as server:
            thread = Thread(target=server.serve_forever, daemon=True); thread.start()
            browser = subprocess.Popen([chrome, '--headless', '--no-sandbox', '--disable-gpu',
                '--remote-debugging-port=0', '--user-data-dir=' + str(Path(tmp) / 'chrome'), 'about:blank'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            ws = None
            try:
                portfile = Path(tmp) / 'chrome/DevToolsActivePort'
                for _ in range(100):
                    if portfile.exists(): break
                    if browser.poll() is not None: raise RuntimeError('Chrome exited before startup')
                    time.sleep(.1)
                port = int(portfile.read_text().splitlines()[0])
                with urlopen(f'http://127.0.0.1:{port}/json/list', timeout=3) as response:
                    page = next(p for p in json.load(response) if p['type'] == 'page')
                ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=10, suppress_origin=True)
                sequence = 0
                def call(method, **params):
                    nonlocal sequence
                    sequence += 1
                    ws.send(json.dumps(dict(id=sequence, method=method, params=params)))
                    while True:
                        result = json.loads(ws.recv())
                        if result.get('id') == sequence:
                            if 'error' in result: raise RuntimeError(result['error'])
                            return result['result']
                def js(expression):
                    result = call('Runtime.evaluate', expression=expression, returnByValue=True, awaitPromise=True)
                    if 'exceptionDetails' in result: raise RuntimeError(result['exceptionDetails'])
                    return result['result'].get('value')
                call('Emulation.setDeviceMetricsOverride', width=1440, height=1100, deviceScaleFactor=1, mobile=False)
                call('Page.navigate', url=f'http://127.0.0.1:{server.server_port}/')
                for _ in range(100):
                    if js("document.getElementById('stats')?.textContent") == '3 captures · 1 connections': break
                    time.sleep(.1)
                else: raise AssertionError('Graph did not render')
                assert js("document.querySelectorAll('#graph g').length") == 3
                assert js("document.querySelectorAll('#graph line[marker-end]').length") == 1
                js("document.querySelector('#results button').click()")
                assert js("document.querySelector('#detail h2').textContent")
                assert js("document.querySelector('#detail a').textContent") == 'Open Markdown source'
                assert js("(async()=>{const r=await fetch(document.querySelector('#detail a').href);return (await r.text())===document.querySelector('#detail pre').textContent})()")
                node = kb.search('Ontology', node_type='concept')[0]
                (kb.path / node['content_file']).write_text('# Revised Markdown\nUniqueFileContent', encoding='utf-8')
                js("document.getElementById('query').value='UniqueFileContent';load()")
                assert js("document.getElementById('stats').textContent") == '1 captures · 0 connections'
                js("document.querySelector('#results button').click()")
                assert js("document.querySelector('#detail pre').textContent") == '# Revised Markdown\nUniqueFileContent'
                js("document.getElementById('query').value='';load()")
                assert js("document.querySelectorAll('#results script').length") == 0
                desktop = call('Page.captureScreenshot', format='png')['data']
                (output / 'viewer-desktop.png').write_bytes(base64.b64decode(desktop))
                js("document.getElementById('relation').value='supports';load()")
                # load returns a promise, awaited by Runtime.evaluate.
                assert js("document.getElementById('stats').textContent") == '2 captures · 1 connections'
                js("document.getElementById('query').value='Ontology';document.getElementById('type').value='concept';load()")
                assert js("document.getElementById('stats').textContent") == '1 captures · 0 connections'
                js("document.getElementById('query').value='no-matching-token';load()")
                assert js("document.getElementById('empty').hidden") is False
                js("document.getElementById('reset').click()")
                for _ in range(50):
                    if js("document.getElementById('stats').textContent") == '3 captures · 1 connections': break
                    time.sleep(.1)
                else: raise AssertionError('Reset did not reload the graph')
                call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True)
                assert js('document.documentElement.scrollWidth <= window.innerWidth'), 'Mobile viewport overflows'
                mobile = call('Page.captureScreenshot', format='png')['data']
                (output / 'viewer-mobile.png').write_bytes(base64.b64decode(mobile))
                print('Chrome integration passed: graph, Markdown file edits/details/source link, literal text, combined filters, empty state and mobile width.')
            finally:
                if ws: ws.close()
                browser.terminate()
                try: browser.wait(timeout=5)
                except subprocess.TimeoutExpired: browser.kill(); browser.wait()
                server.shutdown(); thread.join(3)


if __name__ == '__main__': main()
