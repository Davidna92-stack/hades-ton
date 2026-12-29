"""Nimmt alle Zeilen aus auftrag/*.json auf, die noch fehlen.
Zeile: {"id", "t": Text, "wie": Beschreibung der Stimme und des Tonfalls, "mal": Zahl der Versuche}
   oder {"id", "t": Text, "klon": "roh/NAME.flac", "kt": Wortlaut dieser Aufnahme, "mal"} : dieselbe Stimme wie in der Aufnahme.
TEIL und TEILE: mehrere Rechner teilen sich die Zeilen."""
import gc, glob, json, os, platform, time, traceback
import soundfile as sf, torch

torch.set_num_threads(os.cpu_count() or 4)
os.makedirs('roh', exist_ok=True)
teil, teile = int(os.environ.get('TEIL', 0)), int(os.environ.get('TEILE', 1))
zeilen = [z for f in sorted(glob.glob('auftrag/*.json')) for z in json.load(open(f, encoding='utf-8'))]
offen = [(z, n) for z in zeilen for n in range(1, z.get('mal', 1) + 1) if not os.path.exists(f"roh/{z['id']}_{n}.flac")]
art = {'entwurf': [q for q in offen if 'klon' not in q[0]], 'klon': [q for q in offen if 'klon' in q[0]]}
if teile > 1:  # die letzten Rechner nehmen nur Klone, die ersten nur Entwürfe: so lädt jeder nur ein Modell
    ke = min(teile - 1, max(1, round(teile * len(art['entwurf']) / max(1, len(offen))))) if art['klon'] and art['entwurf'] else (teile if art['entwurf'] else 0)
    art = {'entwurf': art['entwurf'][teil::ke] if teil < ke else [], 'klon': art['klon'][teil - ke::teile - ke] if teil >= ke else []}
bericht = {'rechner': platform.processor() or platform.machine(), 'kerne': os.cpu_count(), 'torch': torch.__version__, 'zeilen': {}}
MODELL = {'entwurf': 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', 'klon': 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'}
for was, liste in art.items():
    print(was, len(liste), 'Aufnahmen offen', flush=True)
    if not liste: continue
    t0 = time.time()
    try:
        from qwen_tts import Qwen3TTSModel
        modell = Qwen3TTSModel.from_pretrained(MODELL[was], device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
        bericht['laden_' + was] = round(time.time() - t0); print('geladen nach', bericht['laden_' + was], 's', flush=True); vorlage = {}
        for z, n in liste:
            t1 = time.time(); name = f"{z['id']}_{n}"
            try:
                torch.manual_seed(1000 * n + sum(map(ord, z['id'])))
                if was == 'klon':
                    k = z['klon']
                    if k not in vorlage: vorlage[k] = modell.create_voice_clone_prompt(ref_audio=k, ref_text=z['kt'], x_vector_only_mode=False)
                    ton, rate = modell.generate_voice_clone(text=z['t'], language='German', voice_clone_prompt=vorlage[k], max_new_tokens=z.get('laenge', 200))
                else:
                    ton, rate = modell.generate_voice_design(text=z['t'], language='German', instruct=z['wie'], max_new_tokens=z.get('laenge', 512))
                sf.write(f'roh/{name}.flac', ton[0], rate)
                bericht['zeilen'][name] = {'ton': round(len(ton[0]) / rate, 2), 'zeit': round(time.time() - t1, 1)}
            except Exception as e:
                bericht['zeilen'][name] = {'fehler': repr(e)[:300]}; traceback.print_exc()
            print(name, bericht['zeilen'][name], flush=True)
        del modell; gc.collect()
    except Exception as e:
        bericht['fehler_' + was] = traceback.format_exc()[-1500:]; traceback.print_exc()
json.dump(bericht, open(f'roh/bericht_{teil}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
