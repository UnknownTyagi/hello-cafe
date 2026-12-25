"""Run once (and again after adding new photos): makes big images small.
Originals are kept in the image_originals folder."""
import shutil
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

MAX_SIDE = 1000  # pixels, plenty for menu photos

for folder in ('static/img', 'media'):
    for path in Path(folder).rglob('*'):
        kind = {'.jpg': 'JPEG', '.jpeg': 'JPEG', '.png': 'PNG', '.webp': 'WEBP'}.get(path.suffix.lower())
        if not kind:
            continue
        with Image.open(path) as original:
            img = ImageOps.exif_transpose(original)
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            if kind == 'JPEG':
                img = img.convert('RGB')
            out = BytesIO()
            img.save(out, kind, quality=80, optimize=True)
        before, after = path.stat().st_size, out.tell()
        if after < before * 0.9:
            backup = Path('image_originals') / path
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                shutil.copy2(path, backup)
            path.write_bytes(out.getvalue())
            print(f'{path}: {before // 1024} KB -> {after // 1024} KB')