import re
from pathlib import Path

for path in Path('templates/waiter_ui').glob('*.html'):
    text = path.read_text(encoding='utf-8')
    # put every {% ... %} and {{ ... }} back on one line
    fixed = re.sub(r'\{%[^{}]*?%\}|\{\{[^{}]*?\}\}',
                   lambda m: re.sub(r'\s*\n\s*', ' ', m[0]), text)
    if fixed != text:
        path.write_text(fixed, encoding='utf-8')
        print('Fixed', path.name)