# gewichte.py GÜTE art … : holt die Modelldateien von Hugging Face nach models/. GÜTE = q4, q8 oder voll. art = trellis (ein Bild) oder pixal (vier Ansichten).
import json, os, sys, urllib.request, subprocess
G, ART = sys.argv[1], sys.argv[2:]
def liste(repo):
    try: return [(x['path'], x.get('size', 0)) for x in json.load(urllib.request.urlopen(f'https://huggingface.co/api/models/{repo}/tree/main?recursive=true', timeout=60)) if x.get('type') == 'file']
    except Exception as e: print('kein Zugriff', repo, e); return []
def hole(repo, pfad, ziel):
    if os.path.exists(ziel): return
    r = subprocess.run(['curl', '-sSL', '--fail', '--retry', '5', '-o', ziel, f'https://huggingface.co/{repo}/resolve/main/{pfad}']); print('geholt' if not r.returncode else 'FEHLER', repo, pfad, os.path.getsize(ziel) if os.path.exists(ziel) else 0, flush=True)
T = 'ilintar/trellis2-gguf'; L = liste(T); print('\n'.join(f'{T} {p} {s / 1e6:.0f} MB' for p, s in L))
if 'trellis' in ART:
    klein = '1024' not in ART; brauch = ['dinov3.gguf', 'ss_flow.gguf', 'ss_dec.gguf', 'shape_flow_512.gguf', 'shape_dec.gguf', 'tex_dec.gguf', 'birefnet.gguf'] + (['tex_flow_512.gguf'] if klein else ['shape_flow_1024.gguf', 'tex_flow_1024.gguf'])
    P = {p for p, _ in L}
    for n in brauch: hole(T, f'{G}/{n}' if f'{G}/{n}' in P else n, 'models/' + n)
if 'pixal' in ART or 'suche' in ART:
    R = json.load(urllib.request.urlopen('https://huggingface.co/api/models?search=pixal3d&limit=60', timeout=60)); print('Pixal3D auf Hugging Face:', [r['id'] for r in R]); best = None
    for r in R:
        F = liste(r['id']); q = [p for p, _ in F if p.endswith('.gguf')]
        if q: print(r['id'], [(p, f'{s / 1e6:.0f} MB') for p, s in F if p.endswith('.gguf')])
        if any('mv' in p for p in q) and not best: best = (r['id'], q)
    if best and 'suche' not in ART:
        rep, q = best; print('nehme', rep)
        for p in q:
            n = os.path.basename(p)
            if 'mv' in n or n in ('dinov3.gguf', 'pixal3d_naf.gguf', 'ss_dec.gguf', 'shape_dec.gguf', 'tex_dec.gguf'): hole(rep, p, 'models/' + n)
    if 'suche' not in ART:
        for n in ('dinov3.gguf', 'ss_dec.gguf', 'shape_dec.gguf', 'tex_dec.gguf'): hole(T, n, 'models/' + n)
print(subprocess.run('ls -la models; df -h / | tail -1', shell=True, capture_output=True, text=True).stdout)
