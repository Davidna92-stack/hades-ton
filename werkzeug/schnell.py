# schnell.py : liest auftrag_schnell/auftrag.json, spricht die genannten Vorführseiten an (offizielle Schnittstelle, ohne Konto). art=zeig: Schnittstelle kurz ausgeben, art=suche: laufende Seiten suchen
import json, os, shutil, time, traceback, urllib.request
from gradio_client import Client, handle_file
os.makedirs('raus', exist_ok=True)
def kurz(c):
    d = c.view_api(return_format='dict', print_info=False)['named_endpoints']
    for n, e in d.items(): print(n, '(', ', '.join(p['parameter_name'] + ('=' + str(p['parameter_default']) if p['parameter_has_default'] else '') for p in e['parameters']), ') ->', [r['label'] for r in e['returns']])
def datei(q):
    if isinstance(q, dict): q = q.get('value') or q.get('path') or q.get('video')
    return q if isinstance(q, str) and os.path.isfile(q) else None
for a in json.load(open('auftrag_schnell/auftrag.json')):
    t = time.time(); print('=====', a.get('id'), a.get('seite'), flush=True)
    try:
        if a.get('art') == 'suche':
            for w in a['worte']:
                for s in json.load(urllib.request.urlopen(f'https://huggingface.co/api/spaces?search={w}&limit=40&expand[]=runtime&expand[]=likes', timeout=60)): print(' ', w, s['id'], (s.get('runtime') or {}).get('stage'), ((s.get('runtime') or {}).get('hardware') or {}).get('current'), s.get('likes'))
            continue
        c = Client(a['seite'], download_files='/tmp/dl'); kurz(c)
        if a.get('art') == 'zeig': continue
        for s in a['schritte']:
            kw = {k: handle_file(x[5:]) if isinstance(x, str) and x.startswith('bild:') else x for k, x in s.get('kw', {}).items()}; t1 = time.time(); r = c.predict(**kw, api_name=s['name']); print(s['name'], round(time.time() - t1, 1), 's', str(r)[:500], flush=True)
            for q in (r if isinstance(r, (list, tuple)) else [r]):
                q = datei(q)
                if q and s.get('behalten'): shutil.copy(q, f"raus/{a['id']}{os.path.splitext(q)[1]}"); print('Datei', q, os.path.getsize(q))
    except Exception as e: print('FEHLER', type(e).__name__, str(e)[:900]); traceback.print_exc(limit=2)
    print('Dauer', round(time.time() - t, 1), 's', flush=True)
