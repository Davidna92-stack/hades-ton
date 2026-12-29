# privat.py (läuft auf dem Rechner von GitHub): Einmalschlüssel veröffentlichen, verschlüsseltes Bild abwarten, an die Vorführseite schicken, Ergebnis verschlüsselt ablegen. Gibt nie Inhalte aus.
import json, os, subprocess, sys, tempfile, time
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
A = json.load(open('auftrag_privat/auftrag.json')); G = lambda *a: subprocess.run(['git', *a], check=True, capture_output=True, text=True).stdout; OA = padding.OAEP(padding.MGF1(hashes.SHA256()), hashes.SHA256(), None)
k = rsa.generate_private_key(65537, 3072); lauf = os.environ['GITHUB_RUN_ID']; D = tempfile.mkdtemp()
def lege(name, daten, text):      # Zweig privat besteht immer nur aus einem einzigen Stand, Altes verschwindet
    b = subprocess.run(['git', 'hash-object', '-w', '--stdin'], input=daten, capture_output=True, check=True).stdout.decode().strip(); t = subprocess.run(['git', 'mktree'], input=f'100644 blob {b}\t{name}\n'.encode(), capture_output=True, check=True).stdout.decode().strip(); c = G('commit-tree', t, '-m', text).strip(); G('push', '-q', '-f', 'origin', f'{c}:refs/heads/privat')
lege(f'schluessel_{lauf}.pem', k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo), 'Schlüssel'); print('Schlüssel liegt bereit', flush=True)
e = None
for _ in range(120):
    time.sleep(5)
    try: G('fetch', '-q', 'origin', 'privat'); e = subprocess.run(['git', 'show', f'FETCH_HEAD:eingang_{lauf}.bin'], capture_output=True, check=True).stdout; break
    except subprocess.CalledProcessError: pass
if not e: sys.exit('kein Eingang')
n = int.from_bytes(e[:2], 'big'); s = k.decrypt(e[2:2 + n], OA); P = json.loads(AESGCM(s).decrypt(e[2 + n:14 + n], e[14 + n:], lauf.encode())); print('Eingang entschlüsselt', len(e), flush=True)
import base64
from gradio_client import Client, handle_file
raus = {}
for q in P['bilder']:
    f = f"{D}/{q['id']}.png"; open(f, 'wb').write(base64.b64decode(q['b64'])); t = time.time()
    try:
        c = Client(A['seite'], download_files=D, verbose=False); kw = dict(A['kw']); kw['image'] = handle_file(f); r = c.predict(**kw, api_name=A['name']); r = r[0] if isinstance(r, (list, tuple)) else r; r = r.get('value') if isinstance(r, dict) else r; raus[q['id']] = base64.b64encode(open(r, 'rb').read()).decode(); print(q['id'], 'fertig nach', round(time.time() - t, 1), 's', flush=True)
    except Exception as x: print(q['id'], 'FEHLER', type(x).__name__, str(x)[:300], flush=True)
nn = os.urandom(12); lege(f'ausgang_{lauf}.bin', nn + AESGCM(s).encrypt(nn, json.dumps(raus).encode(), lauf.encode()), 'Ergebnis'); print('abgelegt')
