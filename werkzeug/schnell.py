# schnell.py : liest auftrag_schnell/auftrag.json, spricht die genannten Vorführseiten an. art=zeig: nur die Schnittstelle ausgeben
import json, os, shutil, time, traceback
from gradio_client import Client, handle_file
os.makedirs('raus', exist_ok=True)
for a in json.load(open('auftrag_schnell/auftrag.json')):
    t = time.time(); print('=====', a['seite'], a.get('art'), flush=True)
    try:
        c = Client(a['seite'], download_files='/tmp/dl'); 
        if a.get('art') == 'zeig': print(json.dumps(c.view_api(return_format='dict', print_info=False), ensure_ascii=False)[:9000]); continue
        for s in a['schritte']:
            w = [handle_file(x[5:]) if isinstance(x, str) and x.startswith('bild:') else x for x in s['werte']]; r = c.predict(*w, api_name=s['name']); print(s['name'], round(time.time() - t, 1), 's', str(r)[:600], flush=True)
            for q in (r if isinstance(r, (list, tuple)) else [r]):
                q = q.get('value') if isinstance(q, dict) and 'value' in q else q
                if isinstance(q, str) and os.path.isfile(q) and q.lower().endswith(('.glb', '.obj', '.ply', '.png', '.webp')): shutil.copy(q, f"raus/{a['id']}{os.path.splitext(q)[1]}"); print('Datei', q, os.path.getsize(q))
    except Exception as e: print('FEHLER', type(e).__name__, str(e)[:900]); traceback.print_exc(limit=2)
    print('Dauer', round(time.time() - t, 1), 's', flush=True)
