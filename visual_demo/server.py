"""Local browser interface for the existing dualcore_sim engine."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser
from threading import Timer
from dualcore_sim.scenarios import make_scenario, SCENARIO_NAMES
from dualcore_sim.assembler import disassemble

PAGE = Path(__file__).with_name('index.html')

def simulate(name):
    if name not in SCENARIO_NAMES:
        raise ValueError('Unknown scenario')
    s = make_scenario(name)
    programs = [[disassemble(w) for w in c.instructions.words] for c in s.cores]
    memories = [s.memory] if s.memory is not None else list(s.machine.memories)
    shared = len(s.cores) == 2 and s.machine.shared_memory is not None
    if shared: memories = [memories[0]]
    def snapshot(rows):
        return {'cores': [{'pc': c.pc.value, 'registers': list(c.registers.snapshot()), 'halted': c.halted} for c in s.cores], 'memories': [list(m.snapshot()) for m in memories], 'rows': rows}
    frames = [snapshot([])]
    while not s.halted:
        if len(frames) > 1000: raise RuntimeError('Cycle limit reached')
        frames.append(snapshot(s.tick()))
    s.validate(len(frames)-1)
    return {'name':name, 'programs':programs, 'shared':shared, 'frames':frames, 'summary':s.summary, 'validated':True}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path == '/':
                self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(PAGE.read_bytes()); return
            if self.path.startswith('/api/'): payload = simulate(self.path[5:])
            else: self.send_error(404); return
            status = 200
        except Exception as e:
            payload = {'error': str(e)}; status = 500
        self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(json.dumps(payload).encode())

def main():
    server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    url = 'http://127.0.0.1:8765/'
    print('Visual processor simulator: '+url+' (Ctrl+C to stop)')
    Timer(0.4, lambda: webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__ == '__main__': main()
