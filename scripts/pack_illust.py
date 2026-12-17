"""把 gen_illust.py 生成的 PNG 原图压成网页用的 JPG，放进 public/illust/。

用法：python scripts/pack_illust.py 原图目录
"""
import sys
from pathlib import Path
from PIL import Image

src = Path(sys.argv[1])
dst = Path(__file__).resolve().parent.parent / 'public' / 'illust'
dst.mkdir(parents=True, exist_ok=True)
total = 0
for p in sorted(src.glob('*.png')):
    out = dst / f'{p.stem}.jpg'
    Image.open(p).convert('RGB').save(out, 'JPEG', quality=80, optimize=True, progressive=True)
    total += out.stat().st_size
    print(out.name, out.stat().st_size // 1024, 'KB')
print('total', total // 1024, 'KB')
