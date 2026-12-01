"""Render a Claude Code session (.jsonl) as a readable Markdown transcript.
Keeps: user messages (incl. ones sent mid-turn), assistant replies, tool calls with short outputs.
Drops: system reminders, thinking, background-task notifications, bookkeeping records.
usage: export_session.py session.jsonl out.md"""
import getpass, json, re, sys

src, out = sys.argv[1], sys.argv[2]
SCRATCH = re.compile(r'/private/tmp/claude-\d+/[^\s"\']*?/scratchpad')
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')
USER = getpass.getuser()
MAX_LINES = 40


def scrub(t):
    t = re.sub(r'<system-reminder>.*?</system-reminder>', '', t, flags=re.S)
    t = re.sub(r'<system-reminder>.*', '<system-reminder…>', t)  # unclosed (clipped JSON dumps)
    t = SCRATCH.sub('<scratchpad>', t)
    t = re.sub(r'(file://)?/Users/[^/\s"\']+/git(%20| )projects/voynich-analysis', '<repo>', t)
    t = re.sub(r'/Users/[^/\s"\']+', '~', t)
    t = t.replace(USER, 'user')  # ls -l owner column, ~/.claude/projects/-Users-<name>-… dir names
    t = re.sub(r'/private/tmp/claude-\d+/\S+?/tasks/', '<tasks>/', t)
    t = EMAIL.sub(lambda m: m.group(0) if m.group(0).endswith(('.py', '.md', '.txt')) else '<email>', t)
    t = '\n'.join(l for l in t.split('\n') if 'Token:' not in l)
    return t.strip()


def clip(t):
    lines = t.split('\n')
    if len(lines) > MAX_LINES:
        lines = lines[:MAX_LINES] + [f'… (ещё {len(lines) - MAX_LINES} строк)']
    return '\n'.join(lines)


def fence(t, lang=''):
    return f"```{lang}\n{t.replace('```', '`​``')}\n```"


parts = ['# Сессия: манускрипт Войнича, 1 декабря 2026\n',
         'Расшифровка разговора с Claude Code. Служебные сообщения, внутренние рассуждения модели и '
         'фоновые уведомления убраны; вывод команд обрезан до 40 строк.\n']
tool_names = {}
for line in open(src, encoding='utf-8'):
    d = json.loads(line)
    t = d.get('type')
    if t == 'attachment' and d.get('attachment', {}).get('type') == 'queued_command':
        txt = ' '.join(x.get('text', '') for x in d['attachment'].get('prompt', []) if isinstance(x, dict))
        if scrub(txt) and not scrub(txt).startswith('<task-notification>'):
            parts.append(f"\n## 👤 (во время работы)\n\n{scrub(txt)}\n")
        continue
    if t not in ('user', 'assistant') or d.get('isSidechain'):
        continue
    content = d.get('message', {}).get('content')
    if isinstance(content, str):
        continue  # task notifications etc.
    for x in content or []:
        k = x.get('type')
        if t == 'user' and k == 'text':
            txt = scrub(x['text'])
            if txt and not txt.startswith('<task-notification>') and not txt.startswith('Tool loaded'):
                parts.append(f"\n## 👤\n\n{txt}\n")
        elif t == 'assistant' and k == 'text':
            txt = scrub(x['text'])
            if txt:
                parts.append(f"\n### Claude\n\n{txt}\n")
        elif t == 'assistant' and k == 'tool_use':
            name, inp = x['name'], x.get('input', {})
            tool_names[x['id']] = name
            if name == 'Bash':
                parts.append(f"\n<details><summary>⚙️ {scrub(inp.get('description', 'команда'))}</summary>\n\n"
                             f"{fence(scrub(inp.get('command', '')), 'bash')}\n")
            elif name in ('Write', 'Edit', 'Read'):
                parts.append(f"\n<details><summary>📝 {name}: {scrub(inp.get('file_path', ''))}</summary>\n\n")
            elif name == 'WebSearch':
                parts.append(f"\n<details><summary>🔎 Поиск: {scrub(inp.get('query', ''))}</summary>\n\n")
            else:
                parts.append(f"\n<details><summary>🔧 {name}</summary>\n\n")
        elif t == 'user' and k == 'tool_result':
            c = x.get('content')
            if isinstance(c, list):
                c = '\n'.join(y.get('text', '') for y in c if isinstance(y, dict))
            c = scrub(c or '')
            name = tool_names.get(x.get('tool_use_id'), '')
            if name in ('Write', 'Edit') or not c:
                parts.append('\n</details>\n')
            else:
                parts.append(f"{fence(clip(c))}\n\n</details>\n")

open(out, 'w', encoding='utf-8').write('\n'.join(parts))
print(out, sum(1 for p in parts if p.startswith('\n## 👤')), 'user messages')
