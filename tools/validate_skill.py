"""Validate yeet's portable package. Not a behavioural evaluator."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import string
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {'.git', 'node_modules', '__pycache__', '.venv', 'trial-results'}
WORD_MIN = 500
WORD_MAX = 900
REQUIRED_SECTIONS = ('Execute', 'Verify', 'Communication policy')

CORE_EXPECTATIONS = {
    'diy_end_to_end': ('Execute', r"\bdo it yourself\b.*\b(?:do not|don't) hand the user\b"),
    'no_reconfirm_brakes': ('Execute', r'\breconfirm scope\b.*\bnormal reversible work\b'),
    'sensible_defaults': ('Execute', r'\bsensible defaults\b.*\bassumptions\b'),
    'explicit_limits': ('Execute', r'\bquestion-only,\s*plan-only,?\s*or read-only\b'),
    'root_causes': ('Execute', r'\broot causes\b.*\baffected callers\b'),
    'iterate_on_failures': ('Execute', r'\bfailure\b.*\bkeep iterating\b.*\bend to end\b'),
    'host_permissions': ('Execute', r'\bhost harness handle permissions and sandboxing\b'),
    'genuine_blocker_only': ('Execute', r"\bgenuinely (?:cannot|can't) do yourself\b.*\birreversible harm\b"),
    'real_result': ('Verify', r'\breal UI,\s*command output,\s*tests,\s*or primary sources\b'),
    'fresh_checks': ('Verify', r'\bfresh checks?\b.*\bfinal edit\b'),
    'no_weak_proof': ('Verify', r'\bcompilation,\s*skipped checks,\s*or unverified subagent reports\b'),
    'diff_secrets': ('Verify', r'\bdiff\b.*\bunintended edits\b.*\bsecrets\b'),
    'stop_verified': ('Verify', r'\bstop once verified\b.*\bgenuinely blocked\b'),
    'always_active': ('Communication policy', r'\*\*Always active\.\*\*.*\bprecedence:\s*user/project rules,\s*then this kernel,\s*then the rest of yeet\b'),
    'layer_order': ('Communication policy', r'\|\s*1\.\s*Order\s*\|.*\*\*TL;DR\*\*.*one sentence:\s*one full stop,\s*25 words max.*\*\*Next\*\*.*`you` or `agent`,\s*or `Next: none`'),
    'layer_topic': ('Communication policy', r'\|\s*2\.\s*Topic\s*\|.*\bDITA\b.*\bDiataxis map\b'),
    'layer_chunk': ('Communication policy', r'\|\s*3\.\s*Chunk\s*\|.*\bMax 3 lines per paragraph,\s*5 bullets per list\b.*\bcheck/result table\b'),
    'layer_sentence': ('Communication policy', r'\|\s*4\.\s*Sentence\s*\|.*\b25 words max\b.*\bSentence-case headings\b'),
    'layer_term': ('Communication policy', r'\|\s*5\.\s*Term\s*\|.*\*\*MUST\*\*,\s*\*\*MUST NOT\*\*,\s*\*\*SHOULD\*\*,\s*\*\*SHOULD NOT\*\*,\s*\*\*MAY\*\*.*\bRFC 2119,\s*RFC 8174\b'),
    'read_evidence_first': ('Communication policy', r'\*\*Read evidence first\.\*\*.*\bbatch independent reads\b.*\bMUST NOT authorise work or waive a gate\b'),
    'verify_kernel': ('Communication policy', r'\*\*Verify\.\*\*.*\bseparate failure,\s*partial checks,\s*unrun checks and progress from verdict\b.*\bMUST NOT fabricate evidence,\s*weaken checks,\s*hide failures or gaps,\s*or invent estimates\b'),
    'preserve_meaning': ('Communication policy', r'\*\*Preserve meaning\.\*\*.*\bexact syntax,\s*labels,\s*quotes and formats\b.*\bBritish spelling\b'),
    'only_real_next_actions': ('Communication policy', r'\bNext: none\b.*\bMUST NOT invent homework for the user\b'),
}

DISALLOWED_BRAKES = {
    'autonomy_not_consent': (r'\bautonomy is not consent\b', re.I),
    'permission_section': (r'^## Permission\b', re.M | re.I),
    'words_section': (r'^## Words\b', re.M | re.I),
    'report_section': (r'^## Report\b', re.M | re.I),
    'delegation_permission_gate': (r'\bdelegate\b[^.\n]*\bonly with user permission\b', re.I),
    'restart_capture_gate': (r'\bcapture restorable state\b', re.I),
    'hold_for_approval': (r'\bhold for approval\b', re.I),
    'safe_state_checks': (r'\bsafe-state checks?\b', re.I),
    'repo_dependency': (r'\b(?:AGENTS\.md|docs/|tools/)', 0),
}

AGENTS_REQUIRED = {
    'always_active': r'\*\*Always active\.\*\*.*\bprecedence:\s*user/project rules,\s*then this kernel,\s*then the rest of yeet\b',
    'layer_order': r'\|\s*1\.\s*Order\s*\|.*\*\*TL;DR\*\*.*\*\*Next\*\*.*`you` or `agent`,\s*or `Next: none`',
    'layer_topic': r'\|\s*2\.\s*Topic\s*\|.*\bDITA\b',
    'layer_chunk': r'\|\s*3\.\s*Chunk\s*\|.*\bMax 3 lines per paragraph,\s*5 bullets per list\b',
    'layer_sentence': r'\|\s*4\.\s*Sentence\s*\|.*\b25 words max\b',
    'layer_term': r'\|\s*5\.\s*Term\s*\|.*\*\*MUST\*\*,\s*\*\*MUST NOT\*\*,\s*\*\*SHOULD\*\*,\s*\*\*SHOULD NOT\*\*,\s*\*\*MAY\*\*',
    'read_evidence_first': r'\*\*Read evidence first\.\*\*',
    'execute_autonomously': r'\*\*Execute autonomously \(DIY e2e\)\.\*\*.*\bMUST NOT hand the user checklists\b',
    'verify_kernel': r'\*\*Verify\.\*\*',
    'preserve_meaning': r'\*\*Preserve meaning\.\*\*.*\bBritish spelling\b',
    'self_contained_rule': r'Keep `skills/yeet/` self-contained and portable',
}

AGENTS_DISALLOWED = {
    'hold_for_approval': (r'\bhold for approval\b', re.I),
    'safe_state_checks': (r'\bsafe-state checks?\b', re.I),
    'autonomy_not_consent': (r'\bautonomy is not consent\b', re.I),
    'delegation_permission_gate': (r'\bdelegate\b[^.\n]*\bonly with user permission\b', re.I),
    'restart_capture_gate': (r'\bcapture restorable state\b', re.I),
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
    skill_bytes = skill.read_bytes()
    if b'\r' in skill_bytes:
        errors.append('Non-LF line endings in skills/yeet/SKILL.md')
    text = skill_bytes.decode('utf-8')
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
    for label, pattern in AGENTS_REQUIRED.items():
        if not re.search(pattern, agents_md, re.I):
            errors.append(f'Missing expectation in AGENTS.md: {label}')
    for label, (pattern, flags) in AGENTS_DISALLOWED.items():
        if re.search(pattern, agents_md, flags):
            errors.append(f'Disallowed brake in AGENTS.md: {label}')
    adapter_path = ROOT / 'skills/yeet/agents/openai.yaml'
    adapter_bytes = adapter_path.read_bytes()
    if b'\r' in adapter_bytes:
        errors.append('Non-LF line endings in skills/yeet/agents/openai.yaml')
    adapter = adapter_bytes.decode('utf-8')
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
    print(f'PASS: one yeet skill; {word_count} words; LF, metadata, links, autonomy-first DIY contract and 5-layer communication kernel')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(validate())
    except (OSError, ValueError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
