"""Nimmt alle Zeilen aus auftrag/*.json auf, die noch fehlen. Zeile: {"id", "t": Text, "wie": Beschreibung der Stimme und des Tonfalls, "mal": Zahl der Versuche}"""
import glob, json, os, platform, time, traceback
import soundfile as sf, torch

torch.set_num_threads(os.cpu_count() or 4)
os.makedirs('roh', exist_ok=True)
zeilen = [z for f in sorted(glob.glob('auftrag/*.json')) for z in json.load(open(f, encoding='utf-8'))]
offen = [(z, n) for z in zeilen for n in range(1, z.get('mal', 1) + 1) if not os.path.exists(f"roh/{z['id']}_{n}.flac")]
bericht = {'rechner': platform.processor() or platform.machine(), 'kerne': os.cpu_count(), 'torch': torch.__version__, 'zeilen': {}}
print(len(offen), 'Aufnahmen offen', flush=True)
if offen:
    t0 = time.time()
    try:
        from qwen_tts import Qwen3TTSModel
        modell = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
        bericht['laden'] = round(time.time() - t0); print('geladen nach', bericht['laden'], 's', flush=True)
        for z, n in offen:
            t1 = time.time(); name = f"{z['id']}_{n}"
            try:
                torch.manual_seed(1000 * n + sum(map(ord, z['id'])))
                ton, rate = modell.generate_voice_design(text=z['t'], language='German', instruct=z['wie'], max_new_tokens=512)
                sf.write(f'roh/{name}.flac', ton[0], rate)
                bericht['zeilen'][name] = {'ton': round(len(ton[0]) / rate, 2), 'zeit': round(time.time() - t1, 1)}
            except Exception as e:
                bericht['zeilen'][name] = {'fehler': repr(e)[:300]}; traceback.print_exc()
            print(name, bericht['zeilen'][name], flush=True)
    except Exception as e:
        bericht['fehler'] = traceback.format_exc()[-1500:]; traceback.print_exc()
json.dump(bericht, open('roh/bericht.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
