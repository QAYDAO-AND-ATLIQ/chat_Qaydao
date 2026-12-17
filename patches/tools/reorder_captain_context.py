#!/usr/bin/env python3
"""
2026-12-16 — نقل كتلة «Current Context» (رقم المحادثة وبيانات العميل — تتغير لكل محادثة)
من وسط برومبت الكابتن إلى نهايته، بلا أي تغيير في النص نفسه.

السبب: تخزين OpenAI المؤقت يعمل على البادئة المتطابقة فقط. وجود بيانات العميل قبل
الإرشادات والحواجز والسيناريوهات (الجزء الثابت والأكبر) يمنع تخزينها بين المحادثات
— نسبة القراءة من الكاش كانت 28.9% فقط.

الاستخدام: reorder_captain_context.py <in.liquid> <out.liquid>
"""
import os
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
text = open(src, encoding='utf-8').read()

start_pat = re.compile(r'\{%-? if conversation \|\| contact \|\| campaign\.id -?%\}')
m = start_pat.search(text)
if not m:
    sys.exit('START_NOT_FOUND')

# نتتبع تداخل if/endif حتى نغلق الكتلة الخارجية
tag = re.compile(r'\{%-?\s*(if|endif)\b[^%]*-?%\}')
depth, end = 0, None
for t in tag.finditer(text, m.start()):
    depth += 1 if t.group(1) == 'if' else -1
    if depth == 0:
        end = t.end()
        break
if end is None:
    sys.exit('END_NOT_FOUND')

block = text[m.start():end]
if '# Current Context' not in block:
    sys.exit('BLOCK_MISMATCH')

rest = text[:m.start()] + text[end:]
rest = re.sub(r'\n{3,}', '\n\n', rest).rstrip() + '\n'
out = rest + '\n' + block.strip() + '\n'

# حارس: نفس المحتوى حرفياً بعد إزالة الفراغات — إعادة ترتيب فقط
norm = lambda s: re.sub(r'\s+', '', s)
if sorted(norm(text)) != sorted(norm(out)) or len(norm(text)) != len(norm(out)):
    sys.exit('CONTENT_CHANGED')

tmp = dst + '.tmp'
with open(tmp, 'w', encoding='utf-8') as f:
    f.write(out)
os.replace(tmp, dst)
print(f'OK {os.path.basename(dst)} block_chars={len(block)} moved_from={m.start()} to_end')
