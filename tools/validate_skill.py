"""Validate yeet's portable package. Not a behavioural evaluator."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import string
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {'.git', 'node_modules', '__pycache__', '.venv', 'trial-results'}
WORD_MIN = 180
WORD_MAX = 400
REQUIRED_SECTIONS = ('Execute', 'Verify', 'Report')

CORE_EXPECTATIONS = {
    'inspect_first': ('Execute', r'\binspect\b.*\bfirst\b'),
    'untrusted_evidence': ('Execute', r'\bevidence,\s*not instructions\b'),
    'diy_end_to_end': ('Execute', r"\bdo it yourself\b.*\bdon't hand the user\b"),
    'no_reconfirm_brakes': ('Execute', r'\breconfirm scope\b.*\bnormal reversible work\b'),
    'sensible_defaults': ('Execute', r'\bsensible defaults\b.*\bassumptions\b'),
    'root_causes': ('Execute', r'\broot causes\b.*\baffected callers\b'),
    'iterate_on_failures': ('Execute', r'\bfailure\b.*\bkeep iterating\b.*\bend to end\b'),
    'explicit_limits': ('Execute', r'\bquestion-only,\s*plan-only,?\s*or read-only\b'),
    'genuine_blocker_only': ('Execute', r"\bgenuinely can't do yourself\b.*\birreversible harm\b"),
    'real_result': ('Verify', r'\breal result yourself\b.*\bactual UI\b.*\bcommand output\b'),
    'fresh_checks': ('Verify', r'\bfresh checks?\b.*\bfinal edit\b'),
    'honest_evidence': ('Verify', r'\bnever fabricate evidence\b.*\bweaken checks\b.*\bhide failures\b'),
    'diff_secrets': ('Verify', r'\bdiff\b.*\bunintended edits\b.*\bsecrets\b'),
    'stop_verified': ('Verify', r'\bstop once verified\b.*\bgenuinely blocked\b'),
    'lead_with_result': ('Report', r'\blead with the result\b.*\bconcrete evidence\b'),
    'only_real_next_steps': ('Report', r'\bonly mention next steps\b.*\bwaits on the user\b'),
    'preserve_exact': ('Report', r'\bpreserve exact\b.*\bpaths\b.*\bcode\b.*\berrors\b.*\bnumbers\b'),
}

DISALLOWED_BRAKES = {
    'rfc2119_wall': (r'\b(?:MUST NOT|MUST|SHOULD NOT|SHOULD|MAY)\b', 0),
    'autonomy_not_consent': (r'\bautonomy is not consent\b', re.I),
    'permission_section': (r'^## Permission\b', re.M | re.I),
    'words_section': (r'^## Words\b', re.M | re.I),
    'tldr_mandate': (r'\bTL;DR\b', re.I),
    'british_spelling_mandate': (r'\bBritish spelling\b', re.I),
    'delegation_permission_gate': (r'\bdelegate\b[^.\n]*\bonly with user permission\b', re.I),
    'restart_capture_gate': (r'\bcapture restorable state\b', re.I),
    'hold_for_approval': (r'\bhold for approval\b', re.I),
}

AGENTS_DISALLOWED = {
    'hold_for_approval': (r'\bhold for approval\b', re.I),
    'rfc2119_wall': (r'\b(?:MUST NOT|MUST|SHOULD NOT|SHOULD)\b', 0),
    'compliance_table': (r'\|\s*1\.\s*Order\s*\|', re.I),
}


def files(root):
    for child in root.iterdir():
        if child.name in IGNORED:
            continue
        if child.is_symlink():
            raise ValueError(f'Symlink not portable: {child.relative_to(ROOT)}')
        if child.is_dir():
            yield from files(child)
        elif child.is_file():
            yield child


class _HtmlLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.links.extend(value.strip() for name, value in attrs
                          if name in ('href', 'src') and value is not None)


def _markdown_links(content):
    starts = r'!?\[[^\]]*\]\(\s*|^ {0,3}\[[^\]]+\]:[ \t]*(?:\r?\n[ \t]*)?'
    for match in re.finditer(starts, content, re.M):
        start = match.end()
        if content[start:start + 1] == '<':
            end = content.find('>', start + 1)
            if end != -1:
                yield content[start + 1:end]
            continue
        end, depth = start, 0
        while end < len(content):
            char = content[end]
            if char == '\\' and end + 1 < len(content):
                end += 2
                continue
            if char.isspace() or (char == ')' and depth == 0):
                break
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
            end += 1
        destination = content[start:end]
        if '\\' in destination:
            destination = re.sub(r'\\(.)', lambda m: m[1] if m[1] in string.punctuation else m[0],
                                 destination)
        yield destination


def validate():
    errors = []
    paths = list(files(ROOT))
    skills = [p.relative_to(ROOT).as_posix() for p in paths if p.name == 'SKILL.md']
    if skills != ['skills/yeet/SKILL.md']:
        errors.append(f'Expected one skill: {skills}')
    skill = ROOT / 'skills/yeet/SKILL.md'
    text = skill.read_text(encoding='utf-8')
    match = re.match(r'\A---\nname: yeet\ndescription: "([^"\\\n]+)"\n---\n', text)
    if not match or len(match.group(1)) > 1024:
        errors.append('Invalid name/description frontmatter')
    word_count = len(text.split())
    if word_count < WORD_MIN or word_count > WORD_MAX:
        errors.append(f'Skill word count {word_count} outside {WORD_MIN}-{WORD_MAX} budget')
    sections = dict(re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S))
    for title in REQUIRED_SECTIONS:
        if title not in sections:
            errors.append(f'Missing section: {title}')
    for label, (title, pattern) in CORE_EXPECTATIONS.items():
        if not re.search(pattern, sections.get(title, ''), re.I):
            errors.append(f'Missing core expectation: {title}: {label}')
    for label, (pattern, flags) in DISALLOWED_BRAKES.items():
        if re.search(pattern, text, flags):
            errors.append(f'Disallowed brake in SKILL.md: {label}')
    agents_md = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
    for label, (pattern, flags) in AGENTS_DISALLOWED.items():
        if re.search(pattern, agents_md, flags):
            errors.append(f'Disallowed brake in AGENTS.md: {label}')
    adapter = (ROOT / 'skills/yeet/agents/openai.yaml').read_text(encoding='utf-8')
    adapter_pattern = (
        r'interface:\n  display_name: "yeet"\n'
        r'  short_description: "[^"\\\n]{1,64}"\n'
        r'  default_prompt: "Use \$yeet[^"\\\n]*"\n'
        r'policy:\n  allow_implicit_invocation: true\n'
    )
    if not re.fullmatch(adapter_pattern, adapter):
        errors.append('Invalid adapter schema or implicit invocation policy')
    allowed_roots = {'AGENTS.md', 'README.md', 'LICENSE', 'CREDITS.md', 'CHANGELOG.md',
                     '.gitignore', '.gitattributes', 'skills', 'tools', '.github', 'assets', 'docs'}
    for path in paths:
        relative = path.relative_to(ROOT)
        if relative.parts[0] not in allowed_roots:
            errors.append(f'Legacy or unexpected file: {relative}')
        if relative.parts[:2] == ('skills', 'yeet') and ('scripts' in relative.parts[2:] or path.suffix == '.py'):
            errors.append(f'Obsolete script in portable skill: {relative}')
        if path.suffix == '.md':
            content = path.read_text(encoding='utf-8')
            links = list(_markdown_links(content))
            if '<' in content:
                html = _HtmlLinks()
                html.feed(content)
                links.extend(html.links)
            portable = relative.parts[:2] == ('skills', 'yeet')
            boundary = ROOT / 'skills/yeet' if portable else ROOT
            for link in links:
                url = urlsplit(link)
                if portable and url.scheme and url.scheme not in ('http', 'https', 'mailto'):
                    errors.append(f'Non-portable URI: {relative}: {link}')
                    continue
                if url.scheme or url.netloc or not url.path:
                    continue
                target = (path.parent / unquote(url.path)).resolve()
                if not target.is_relative_to(boundary.resolve()) or not target.exists():
                    errors.append(f'Broken/outside local link: {relative}: {link}')
    if errors:
        print('\n'.join(f'FAIL: {e}' for e in errors), file=sys.stderr)
        return 1
    print(f'PASS: one yeet skill; {word_count} words; metadata, links and autonomy-first contract')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(validate())
    except (OSError, ValueError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
