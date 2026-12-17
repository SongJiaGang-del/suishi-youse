"""用本机 ComfyUI（Flux.1 dev fp8）生成节气插画。

用法：
  python scripts/gen_illust.py jobs.json 输出目录 [只跑的 id ...]

jobs.json 是一个列表，每项 {"id": "lichun-hero", "w": 832, "h": 1216, "prompt": "...", "seed": 1}。
已经存在的输出文件会跳过，所以中断后可以直接重跑。
需要 ComfyUI 在 http://127.0.0.1:8188 运行。
"""
import json, sys, time, urllib.request, urllib.parse, uuid
from pathlib import Path

HOST = 'http://127.0.0.1:8188'

# 画风：当代岩彩 / 工笔与水粉之间，宣纸底，留白多；与站内古画、宣纸底色相称
STYLE = (
    'Contemporary Chinese mineral-pigment painting, a blend of fine gongbi linework and soft matte gouache, '
    'flat layered shapes, delicate brush texture, visible rice-paper grain, muted harmonious palette, '
    'generous empty space, calm and poetic atmosphere, high quality illustration. '
    'Pure image only: no text, no calligraphy, no characters, no seal stamps, no signature, no border, no frame.'
)


def workflow_krea2(prompt: str, w: int, h: int, seed: int, prefix: str, lora: float = 0, steps: int = 8) -> dict:
    """Krea-2 Turbo：8 步、cfg 1；lora>0 时叠 krea2_darkbrush（墨笔质感）"""
    wf = {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'krea2_turbo_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen3vl_4b_fp8_scaled.safetensors', 'type': 'krea2', 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['2', 0]}},
        '6': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['4', 0]}},
        '7': {'class_type': 'EmptyLatentImage', 'inputs': {'width': w, 'height': h, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {
            'seed': seed, 'steps': steps, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'simple', 'denoise': 1.0,
            'model': ['11', 0] if lora else ['1', 0], 'positive': ['4', 0], 'negative': ['6', 0], 'latent_image': ['7', 0]}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
        '10': {'class_type': 'SaveImage', 'inputs': {'filename_prefix': prefix, 'images': ['9', 0]}},
    }
    if lora:
        wf['11'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'lora_name': 'krea2_darkbrush.safetensors', 'strength_model': lora, 'model': ['1', 0]}}
    return wf


def workflow(prompt: str, w: int, h: int, seed: int, prefix: str, steps: int = 22, guidance: float = 3.5) -> dict:
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'flux1DevFp8_v10.safetensors', 'weight_dtype': 'fp8_e4m3fn'}},
        '2': {'class_type': 'DualCLIPLoader', 'inputs': {'clip_name1': 'clip_l.safetensors', 'clip_name2': 't5xxl_fp8_e4m3fn.safetensors', 'type': 'flux'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.sft'}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['2', 0]}},
        '5': {'class_type': 'FluxGuidance', 'inputs': {'guidance': guidance, 'conditioning': ['4', 0]}},
        '6': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['4', 0]}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': w, 'height': h, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {
            'seed': seed, 'steps': steps, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'simple', 'denoise': 1.0,
            'model': ['1', 0], 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0]}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
        '10': {'class_type': 'SaveImage', 'inputs': {'filename_prefix': prefix, 'images': ['9', 0]}},
    }


def post(path: str, data: dict) -> dict:
    req = urllib.request.Request(HOST + path, json.dumps(data).encode(), {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req))


def get(path: str) -> dict:
    return json.load(urllib.request.urlopen(HOST + path))


def run(job: dict, out: Path) -> None:
    dst = out / f"{job['id']}.png"
    if dst.exists():
        print('skip', job['id']); return
    t0 = time.time()
    args = (job['prompt'] if job.get('raw') else f"{job['prompt']} {STYLE}", job['w'], job['h'], job.get('seed', 7), f"suishi/{job['id']}")
    if job.get('engine') == 'krea2':
        wf = workflow_krea2(*args, lora=job.get('lora', 0), steps=job.get('steps', 8))
    else:
        wf = workflow(*args, steps=job.get('steps', 22), guidance=job.get('guidance', 3.5))
    pid = post('/prompt', {'prompt': wf,
                           'client_id': str(uuid.uuid4())})['prompt_id']
    while True:
        time.sleep(2)
        hist = get(f'/history/{pid}')
        if pid in hist:
            st = hist[pid].get('status', {})
            if st.get('status_str') == 'error':
                raise RuntimeError(f"{job['id']}: {st}")
            imgs = [i for o in hist[pid]['outputs'].values() for i in o.get('images', [])]
            if imgs:
                im = imgs[0]
                q = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im['subfolder'], 'type': im['type']})
                dst.write_bytes(urllib.request.urlopen(f'{HOST}/view?{q}').read())
                print(f"done {job['id']} {time.time() - t0:.0f}s", flush=True)
                return


if __name__ == '__main__':
    jobs = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[3:])
    for j in jobs:
        if only and j['id'] not in only: continue
        run(j, out)
