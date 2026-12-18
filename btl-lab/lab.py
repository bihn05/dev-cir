from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
import xml.etree.ElementTree as ET
import json, mimetypes, sys, webbrowser
from configure_circuitjs import MODULE_DIRS, configured_war
from quiescent import fixture
import overview
import experiment04e1
from experiment03b import buffered_fixture
from experiment04a import DISTORTION_AMPLITUDES, DISTORTION_LOADS, LOADS, load_fixture
from experiment04d3 import PHASE_POINTS, POINTS as D3_POINTS, TIMESTEPS_US, fixture as d3_fixture

ROOT = Path(__file__).resolve().parent
WAR = configured_war()
CIRCUITJS_ASSET_PREFIXES = tuple(f'/{name}/' for name in (*MODULE_DIRS, 'font'))
# Slider order in the saved XML. The second rail has opposite amplitude.
GROUPS = [('bias',0,12), ('maxv',.1,5), ('r',1000,100000), ('maxv',0,1.4)]

def circuit(values):
    root = ET.parse(ROOT/'btlamp.xml').getroot()
    for i, adj in enumerate(root.findall('adj')):
        group = int(adj.get('ss',i))
        key, low, high = GROUPS[group]
        if str(group) in values:
            v = float(values[str(group)][0])
            if not low <= v <= high:
                raise ValueError('Outside slider range')
            target = root[int(adj.get('e'))]
            assert key in target.attrib
            target.set(key,str(-v if group == 1 and float(adj.get('mx')) < 0 else v))
    return ET.tostring(root,encoding='utf-8')

def resource(url):
    u = urlsplit(url)
    path = unquote(u.path)
    if path == '/':
        return 'text/html', overview.home(ROOT).encode()
    if path == '/README.md':
        notes = overview.notes((ROOT / 'README.md').read_text(encoding='utf-8'))
        return 'text/html', overview.detail('操作说明', notes).encode()
    if path.startswith('/results/'):
        return 'text/html', overview.results(ROOT, path[len('/results/'):]).encode()
    if path.endswith('.csv'):
        file = overview.csv_files(ROOT).get(path[1:])
        if file is None:
            raise FileNotFoundError
        return 'text/csv', file.read_bytes()
    if path == '/loads04a':
        return 'application/json', json.dumps(LOADS).encode()
    if path == '/points04d2':
        return 'application/json', json.dumps({
            'loads': DISTORTION_LOADS, 'amplitudes': DISTORTION_AMPLITUDES,
        }).encode()
    if path == '/points04d3':
        return 'application/json', json.dumps(D3_POINTS).encode()
    if path == '/points04d3plus':
        return 'application/json', json.dumps({'points': PHASE_POINTS, 'timesteps_us': TIMESTEPS_US}).encode()
    if path == '/points04e1':
        return 'application/json', json.dumps({'loads': experiment04e1.LOADS, 'amplitudes': experiment04e1.AMPLITUDES,
                                               'rout_ohm': experiment04e1.ROUT_OHM}).encode()
    if path == '/load04e1':
        q = parse_qs(u.query)
        load = q.get('r', ['open'])[0]
        amplitude = float(q.get('amplitude', ['0.02'])[0])
        return 'text/plain', experiment04e1.fixture(None if load == 'open' else float(load), amplitude)
    if path in ('/load04d3', '/load04d3plus'):
        q = parse_qs(u.query)
        return 'text/plain', d3_fixture(float(q.get('r', ['22'])[0]), float(q.get('amplitude', ['0'])[0]),
                                        phase=path.endswith('plus'), timestep_us=float(q.get('dt', ['20'])[0]))
    if path == '/load04d2':
        q = parse_qs(u.query)
        resistance = float(q.get('r', ['6.8'])[0])
        amplitude = float(q.get('amplitude', ['1.227'])[0])
        if resistance not in DISTORTION_LOADS or amplitude not in DISTORTION_AMPLITUDES:
            raise ValueError('Expected a configured 04D-2 load and amplitude')
        return 'text/plain', load_fixture(resistance, amplitude, amplitude_limit=4)
    if path == '/load04d1':
        q = parse_qs(u.query)
        value = q.get('r', ['6.8'])[0]
        amplitude = float(q.get('amplitude', ['1.227'])[0])
        if amplitude not in (1.227, .5, .1):
            raise ValueError('Expected 1.227, 0.5 or 0.1 V input peak')
        return 'text/plain', load_fixture(None if value == 'open' else float(value), amplitude)
    if path == '/load04a':
        value = parse_qs(u.query).get('r', ['6.8'])[0]
        return 'text/plain', load_fixture(None if value == 'open' else float(value))
    if path in ('/bias03', '/bias03b'):
        q = parse_qs(u.query)
        feed = float(q.get('feed', ['100'])[0])
        amplitude = float(q.get('amplitude', ['0'])[0])
        generator = buffered_fixture if path == '/bias03b' else fixture
        return 'text/plain', generator(feed=feed, amplitude=amplitude)
    if path == '/idle':
        q = parse_qs(u.query)
        return 'text/plain', fixture(float(q.get('re',['1'])[0]))
    if path == '/case':
        return 'text/plain', circuit(parse_qs(u.query))
    if path == '/sim.html':
        if WAR is None:
            raise FileNotFoundError
        html = (WAR/'circuitjs.html').read_text()
        return 'text/html', '\n'.join(line for line in html.splitlines()
            if 'dropbox.com' not in line and 'manifest.json' not in line).encode()
    if path.startswith(CIRCUITJS_ASSET_PREFIXES) or path == '/lz-string.min.js':
        if WAR is None:
            raise FileNotFoundError
        file = (WAR/path[1:]).resolve()
        asset_root = WAR / path.split('/', 2)[1]
        if not file.is_relative_to(asset_root):
            raise FileNotFoundError
    elif path in ('/overview.css', '/result-charts.mjs', '/quiescent.html', '/lab.mjs', '/analysis.mjs',
                  '/spectrum.html', '/idle.mjs', '/03.html', '/03b.html', '/03.mjs', '/04a.html', '/04c.html', '/04d1.html', '/04d2.html', '/04a.mjs',
                  '/04d3.html', '/04d3.mjs', '/04d3plus.html', '/04d3plus-charts.mjs',
                  '/04e2.html', '/experiment04e2-drive.png', '/experiment04e2-output.png',
                  '/04e34.html', '/experiment04e3-harmonics.png', '/experiment04e3-tracks.png',
                  '/04e5.html', '/experiment04e5-output.png', '/experiment04e5-loss.png',
                  '/04e6.html', '/04e6.mjs', '/experiment04e6-map.png', '/experiment04e6-locus.png',
                  '/experiment04e5-eta_DC.png', '/experiment04e5-eta_total.png',
                  '/experiment04e4-conduction.png',
                  '/04e1.html', '/04e1.mjs', '/04e1-charts.mjs', '/experiment04e1-reference.json',
                  '/experiment04e1-contours.png', '/experiment04e1-rout.png',
                  '/experiment04e1-residual.png', '/experiment04e1-overlay.png',
                  '/adjusted.xml', '/btlamp.xml', '/experiment04b.png',
                  '/experiment04d3.pdf'):
        file = ROOT / path[1:]
    else:
        raise FileNotFoundError
    return mimetypes.guess_type(file.name)[0] or 'application/octet-stream', file.read_bytes()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            mime, data = resource(self.path)
        except OSError:
            return self.send_error(404)
        except ValueError as err:
            return self.send_error(400,str(err))
        self.send_response(200)
        self.send_header('Content-Type',mime + ('; charset=utf-8' if mime.startswith('text/') else ''))
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)

    def log_message(self,*args):
        pass

if __name__ == '__main__':
    if WAR is None:
        print('To enable simulation, run python3 configure_circuitjs.py PATH.', file=sys.stderr)
    with ThreadingHTTPServer(('127.0.0.1',0), Handler) as server:
        url = 'http://127.0.0.1:%d/' % server.server_port
        print(url, flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
