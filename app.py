from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from pathlib import Path
from html import escape
import csv
from trip_planner import recommend, estimate, itinerary, save_trip, DESTINATIONS

BASE = Path(__file__).resolve().parent
HISTORY = BASE / 'trips.csv'

def money(n):
    return f'₹{n:,}'

def page(content='', budget=10000, days=3, preference='heritage'):
    options = ''.join(f'<option {"selected" if p == preference else ""}>{p}</option>' for p in ('heritage','nature','beach','any'))
    return (BASE/'index.html').read_text(encoding='utf-8').replace('{{budget}}',str(budget)).replace('{{days}}',str(days)).replace('{{options}}',options).replace('{{content}}',content)

def hidden(budget, days, preference, name):
    return ''.join(f'<input type="hidden" name="{k}" value="{escape(str(v), quote=True)}">' for k,v in [('budget',budget),('days',days),('preference',preference),('destination',name)])

def results(budget, days, preference):
    items = recommend(budget, days, preference)
    if not items:
        minimum = min(sum(estimate(d,days).values()) for d in DESTINATIONS)
        return f'<section class="notice">No affordable destinations. Minimum estimated budget: {money(minimum)}.</section>'
    cards = ''
    for i,r in enumerate(items,1):
        d = r['destination']
        cards += f'''<article class="card"><div class="tag">#{i} · {d[1].title()}</div><h2>{d[0]}</h2><div class="price">{money(r['cost'])}</div><p>Remaining: {money(budget-r['cost'])}</p><progress value="{r['score']}" max="100"></progress><small>Match score {r['score']:.1f}/100</small><form method="post" action="/details">{hidden(budget,days,preference,d[0])}<button>View itinerary</button></form></article>'''
    return f'<h2>{len(items)} affordable destinations</h2><div class="grid">{cards}</div>'

def details(r,budget,days,preference):
    d=r['destination']
    costs=''.join(f'<li>{k.title()} <strong>{money(v)}</strong></li>' for k,v in estimate(d,days).items())
    plan=''.join(f'<li>{escape(line)}</li>' for line in itinerary(d,days))
    return f'''<h2>Your trip to {d[0]}</h2><div class="grid"><article class="card"><h3>Budget breakdown</h3><ul>{costs}</ul><h2>{money(r['cost'])}</h2><p>Remaining: {money(budget-r['cost'])}</p></article><article class="card"><h3>Day-wise itinerary</h3><ol>{plan}</ol><form method="post" action="/save">{hidden(budget,days,preference,d[0])}<button>Save trip</button></form></article></div>'''

class App(BaseHTTPRequestHandler):
    def send(self, body, kind='text/html; charset=utf-8', status=200):
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.end_headers()
        self.wfile.write(body.encode('utf-8'))

    def do_GET(self):
        if self.path == '/style.css':
            self.send((BASE/'style.css').read_text(), 'text/css'); return
        if self.path == '/history':
            rows=''
            try:
                with HISTORY.open(encoding='utf-8',newline='') as f:
                    for row in csv.DictReader(f):
                        rows += '<tr>'+''.join('<td>'+escape(row.get(k,''))+'</td>' for k in ('date','destination','days','budget','cost','preference'))+'</tr>'
            except FileNotFoundError:
                pass
            self.send(page('<h2>Saved trips</h2><div class="card scroll">'+('<table><tr><th>Date</th><th>Destination</th><th>Days</th><th>Budget (₹)</th><th>Cost (₹)</th><th>Preference</th></tr>'+rows+'</table>' if rows else 'No saved trips yet.')+'</div>')); return
        if self.path == '/':
            self.send(page(results(10000,3,'heritage'))); return
        self.send('Not found',status=404)

    def do_POST(self):
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0 < length <= 8192: raise ValueError()
            data=parse_qs(self.rfile.read(length).decode())
            budget=int(data['budget'][0]); days=int(data['days'][0]); preference=data['preference'][0]
            if budget <= 0 or not 1 <= days <= 14 or preference not in ('heritage','nature','beach','any'): raise ValueError()
            if self.path == '/plan':
                content=results(budget,days,preference)
            elif self.path in ('/details','/save'):
                r=next((r for r in recommend(budget,days,preference) if r['destination'][0]==data['destination'][0]),None)
                if r is None: raise ValueError()
                content=details(r,budget,days,preference)
                if self.path == '/save':
                    save_trip(r,days,budget,preference,HISTORY)
                    self.send_response(303); self.send_header('Location','/history'); self.end_headers(); return
            else:
                self.send('Not found',status=404); return
            self.send(page(content,budget,days,preference))
        except (ValueError,KeyError,UnicodeError):
            self.send(page('<div class="notice">Please enter a positive whole-number budget, 1–14 days and a valid preference.</div>'),status=400)
        except OSError:
            self.send(page('<div class="notice">Unable to save trip. Check folder permissions.</div>'),status=500)

if __name__ == '__main__':
    print('Open http://127.0.0.1:8000 in your browser. Press Ctrl+C to stop.')
    HTTPServer(('127.0.0.1',8000),App).serve_forever()
