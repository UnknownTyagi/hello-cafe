"""Run once: deletes the menu and logo animation blocks from your CSS."""
import re
from pathlib import Path

for path in Path('static/css').glob('*.css'):
    text = path.read_text(encoding='utf-8')
    new = re.sub(r'/\* -+ scene:(?:work-gather|promise-stack) -+ \*/.*?(?=/\* -+ |\Z)', '', text, flags=re.S)
    if new != text:
        path.with_suffix('.css.bak').write_text(text, encoding='utf-8')
        path.write_text(new, encoding='utf-8')
        print('Cleaned', path.name)