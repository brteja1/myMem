#!/usr/bin/env python3
"""Local evidence checks; review mode validates a receipt, not reviewer identity."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['dependency', 'review', 'live-http'])
    a = p.parse_args()
    if a.mode == 'dependency':
        expected = json.loads((ROOT / 'docs/dependency-files.json').read_text())
        base = ROOT / 'deps/ONTFS'
        actual = {str(f.relative_to(base)): hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in base.rglob('*') if f.is_file() and '__pycache__' not in f.parts and '.git' not in f.parts}
        if actual != expected: p.exit(1, 'ONTFS source differs from pinned tracked-source snapshot\n')
        print(f'Pinned ONTFS snapshot: {len(actual)} files verified')
    elif a.mode == 'review':
        review = json.loads((ROOT / 'docs/review.json').read_text())
        if set(review['requirementsReviewed']) != {f'R{i}' for i in range(1,11)} or not review['limitations']:
            p.exit(1, 'Review receipt is incomplete\n')
        print('Recorded review: ' + review['reviewer'] + '. This checks receipt structure only.')
    else:
        import tempfile
        from mykb.store import Store
        from mykb.server import make_server
        from threading import Thread
        from urllib.request import urlopen
        try:
            with tempfile.TemporaryDirectory() as tmp:
                Store.initialize(tmp)
                with make_server(tmp, 0) as server:
                    t = Thread(target=server.serve_forever, daemon=True); t.start()
                    try:
                        with urlopen(f'http://127.0.0.1:{server.server_port}/api/graph', timeout=3) as response:
                            if json.load(response)['nodes'] != []: raise ValueError('Unexpected graph')
                    finally:
                        server.shutdown(); t.join(3)
            print('Live loopback HTTP check passed')
        except OSError as error:
            p.exit(1, 'Live HTTP check blocked: ' + str(error) + '\n')


if __name__ == '__main__': main()
