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
                def theme(value):
                    js("document.getElementById('theme').value=" + json.dumps(value) + ";document.getElementById('theme').dispatchEvent(new Event('change'))")
                    assert js("document.documentElement.dataset.theme") == value
                def wait_theme(value):
                    for _ in range(50):
                        if js("document.documentElement.dataset.theme") == value: return
                        time.sleep(.02)
                    raise AssertionError('System theme did not become ' + value)
                # Emulate system appearance with no explicit browser preference.
                call('Emulation.setEmulatedMedia', features=[dict(name='prefers-color-scheme', value='dark')])
                wait_theme('dark')
                call('Emulation.setEmulatedMedia', features=[dict(name='prefers-color-scheme', value='light')])
                wait_theme('light')
                assert js("(async()=>{await document.fonts.ready;return document.fonts.check('14px Inter') && document.fonts.check('20px \"Source Serif 4\"')})()")
                assert js("getComputedStyle(document.body).fontFamily").startswith('Inter')
                assert 'Source Serif 4' in js("getComputedStyle(document.querySelector('h1')).fontFamily")
                assert js("document.querySelectorAll('#graph g[role=button]').length") == 3
                assert js("document.querySelectorAll('#graph path[marker-end]').length") == 1
                assert js("new Set([...document.querySelectorAll('#graph g[role=button]')].map(n=>n.dataset.depth)).size") == 3
                before = js("document.querySelector('#graph g[role=button]').getAttribute('transform')")
                js("document.getElementById('graph').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))")
                assert js("document.querySelector('#graph g[role=button]').getAttribute('transform')") != before
                js("document.getElementById('zoom-in').click()")
                assert js('camera.zoom') == 1.2
                js("document.getElementById('fit').click()")
                assert js('camera.zoom') == 1
                bounds = js("(()=>{const r=document.getElementById('graph').getBoundingClientRect();return {x:r.x+30,y:r.y+30}})()")
                x, y = bounds['x'], bounds['y']
                yaw = js('camera.yaw')
                call('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', clickCount=1)
                call('Input.dispatchMouseEvent', type='mouseMoved', x=x+50, y=y+25, button='left', buttons=1)
                call('Input.dispatchMouseEvent', type='mouseReleased', x=x+50, y=y+25, button='left', clickCount=1)
                assert js('camera.yaw') != yaw, 'Drag must orbit'
                call('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', clickCount=1, modifiers=8)
                call('Input.dispatchMouseEvent', type='mouseMoved', x=x+30, y=y+15, button='left', buttons=1, modifiers=8)
                call('Input.dispatchMouseEvent', type='mouseReleased', x=x+30, y=y+15, button='left', clickCount=1, modifiers=8)
                assert js('camera.x') == 30, 'Shift drag must pan'
                call('Input.dispatchMouseEvent', type='mouseWheel', x=x, y=y, deltaX=0, deltaY=-80)
                for _ in range(30):
                    if js('camera.zoom') > 1: break
                    time.sleep(.05)
                else: raise AssertionError('Wheel must zoom')
                js("document.getElementById('fit').click()")
                js("document.getElementById('rotate').click()")
                initial_yaw = js('camera.yaw')
                time.sleep(.15)
                assert js('camera.yaw') != initial_yaw
                js("document.getElementById('rotate').click()")
                assert js("document.getElementById('rotate').getAttribute('aria-pressed')") == 'false'
                js("document.querySelector('#results button').click()")
                assert js("document.querySelector('#results button').getAttribute('aria-pressed')") == 'true'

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
                js("document.querySelector('#results button').click()")
                state=js("JSON.stringify([selected,camera,document.getElementById('query').value,document.getElementById('detail').textContent])")
                theme('dark')
                assert js("getComputedStyle(document.body).backgroundColor") in ('rgba(0, 0, 0, 0)', 'rgb(34, 38, 41)')
                assert js("getComputedStyle(document.documentElement).backgroundColor") == 'rgb(34, 38, 41)'
                assert js("JSON.stringify([selected,camera,document.getElementById('query').value,document.getElementById('detail').textContent])") == state
                (output / 'viewer-desktop-dark.png').write_bytes(base64.b64decode(call('Page.captureScreenshot', format='png')['data']))
                theme('light')
                assert js("getComputedStyle(document.documentElement).backgroundColor") == 'rgb(233, 231, 226)'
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
                js('draw()')
                assert js("document.getElementById('graph').viewBox.baseVal.width < 400")
                assert js("[...document.querySelectorAll('#graph g[role=button]')].every(n=>Number(n.getAttribute('opacity'))>=0.7)")
                assert js('document.documentElement.scrollWidth <= window.innerWidth'), 'Mobile viewport overflows'
                mobile = call('Page.captureScreenshot', format='png')['data']
                (output / 'viewer-mobile.png').write_bytes(base64.b64decode(mobile))
                theme('dark')
                assert js('document.documentElement.scrollWidth <= window.innerWidth')
                (output / 'viewer-mobile-dark.png').write_bytes(base64.b64decode(call('Page.captureScreenshot', format='png')['data']))
                js('window.themeReloadMarker=true')
                call('Page.reload')
                for _ in range(100):
                    if not js('window.themeReloadMarker') and js("document.getElementById('stats')?.textContent") == '3 captures · 1 connections' and js("document.documentElement.dataset.theme") == 'dark': break
                    time.sleep(.1)
                else: raise AssertionError('Dark theme did not persist after reload')
                # A saved choice overrides later system appearance changes.
                call('Emulation.setEmulatedMedia', features=[dict(name='prefers-color-scheme', value='dark')])
                call('Emulation.setEmulatedMedia', features=[dict(name='prefers-color-scheme', value='light')])
                assert js("document.documentElement.dataset.theme") == 'dark'
                theme('light')
                # R5/R6/R7: actual edit controls and HTTP persistence on temporary KB only.
                js('select('+json.dumps(first)+')')
                js("document.querySelector('[aria-label=Reviewer]').value='Browser reviewer';document.querySelector('[aria-label=Reason]').value='Fixture evidence';document.querySelector('[aria-label=Relation]').value='refines'")
                js("document.querySelector('[aria-label=\"Target capture\"]').value="+json.dumps(second))
                js("document.getElementById('add-edge').onclick()")
                assert any(e == dict(source=first,relation='refines',target=second) for e in Store(kb.path).edges())
                js('select('+json.dumps(first)+')')
                js("document.querySelector('[aria-label=Reviewer]').value='Browser reviewer';document.querySelector('[aria-label=Reason]').value='Duplicate';document.querySelector('[aria-label=Relation]').value='refines'")
                js("document.querySelector('[aria-label=\"Target capture\"]').value="+json.dumps(second))
                js("document.getElementById('add-edge').onclick()")
                assert js("document.querySelector('#detail [role=status]').textContent") == 'This directed edge already exists'
                assert js("document.getElementById('add-edge').disabled") is False
                js('window.confirm=()=>false;document.getElementById("delete-node").onclick()')
                assert len(Store(kb.path).search()) == 3
                js('window.confirm=()=>true;document.getElementById("delete-node").onclick()')
                assert js("document.getElementById('stats').textContent") == '2 captures · 0 connections'
                assert Store(kb.path).edges() == []
                assert (kb.path / node['content_file']).exists()
                assert js("document.getElementById('detail').textContent").find('Edit graph') < 0
                print('Chrome integration passed: edge creation, duplicate rejection, cancelled/confirmed deletion and persistence; white/dark themes, system appearance, reload persistence, local fonts, preserved state, 3D depth, pointer orbit/pan, wheel/keyboard zoom, fit/auto-rotate, selection, graph, Markdown file edits/details/source link, literal text, combined filters, empty state and mobile width.')
            finally:
                if ws: ws.close()
                browser.terminate()
                try: browser.wait(timeout=5)
                except subprocess.TimeoutExpired: browser.kill(); browser.wait()
                server.shutdown(); thread.join(3)


if __name__ == '__main__': main()
