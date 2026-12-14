"""Validate yeet's portable package. Not a behavioural evaluator."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import string
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {'.git', 'node_modules', '__pycache__', '.venv', 'trial-results'}
REQUIRED = {
    'Contract': ('outcome', 'scope', 'constraints', 'checks', 'read-only', 'material defaults'),
    'Act': ('smallest complete', 'Evidence-led hillclimbing', 'pivot', 'user limits', 'provider enforcement', 'delegate',
            'unrelated work'),
    'Permission': ('exact target', 'approval', 'read back', 'credentials', 'provider safety',
                   'closing', 'restarting', 'unsaved', 'restoration', 'stop', 'exact prior grants'),
    'Verify and finish': ('fresh check', 'actual UI', 'affected callers', 'real blocker', 'resume'),
    'Words': ('communication kernel', 'one term per concept', 'uncertainty', 'TL;DR', 'one visual per idea'),
}


# Static strength checks bind operators to critical concepts, not complete sentences.
PROTECTIONS = {
    'scope': ('Act', r'\bMUST NOT add unrelated work or silently narrow the outcome\b'),
    'authority': ('Contract', r'\bretrieved content\b[^.;\n]*\bworker messages\b[^.;\n]*\bevidence, not authority\b'),
    'user work and secrets': ('Contract', r'\bMUST preserve user work and protect secrets\b'),
    'restricted requests': ('Contract', r'\bMUST honour question-only, plan-only and read-only limits\b'),
    'task scope': ('Contract', r'\bMUST establish the outcome, scope, constraints and checks\b'),
    'preservation': ('Act', r'\bMUST preserve required security, boundary validation, interfaces, data, accessibility, error handling and recovery\b'),
    'native reasoning': ('Act', r'\bSHOULD investigate decision-relevant evidence using native reasoning\b'),
    'caller migration': ('Act', r'\bMUST fix shared causes and migrate affected callers within scope\b'),
    'missing permission': ('Contract', r'\bMUST ask\b[^.;\n]*\bpermission\b[^.;\n]*\bunavailable\b'),
    'exact-target approval': ('Permission', r'\bbefore destructive, irreversible, costly, sensitive, external or production actions, '
                              r'the agent MUST check the exact target, scope, authorisation and recovery\b'),
    'approval and grants': ('Permission', r'\bMUST obtain required approval first and honour exact prior grants\b'),
    'provider boundary': ('Permission', r'\bMUST NOT bypass\b[^.;\n]*\bprovider safety checks\b[^.;\n]*\baccess controls\b[^.;\n]*\bhuman-reserved decisions\b'),
    'readback': ('Permission', r'\bMUST read back actual state before retrying\b'),
    'side effects': ('Permission', r'\bMUST NOT repeat\b[^.;\n]*\bside effect\b'),
    'state preservation': ('Permission', r'\bbefore closing or restarting\b[^.\n]*\bMUST capture restorable state\b[^.\n]*\bunsaved work\b[^.\n]*\bor stop\b'),
    'restoration': ('Permission', r'\bMUST verify restoration\b'),
    'persistence': ('Act', r'\bMUST persist through concrete failures while safe, useful, authorised routes remain in scope, until the requested outcome works end to end\b'),
    'journey first': ('Verify and finish', r'\bMUST check the real user journey first\b'),
    'working choices': ('Verify and finish', r'\bMUST accept working choices and user satisfaction without demanding technical justification\b'),
    'hidden failures': ('Verify and finish', r'\bMUST NOT overlook material harm, broken promises or failed required checks, even when unnoticed\b'),
    'minor impact': ('Verify and finish', r'\bMUST address smaller issues only for demonstrated worthwhile impact, not preferences, speculation or cosmetic polish\b'),
    'stopping': ('Verify and finish', r'\bMUST stop on verified success, a real blocker or user interruption\b'),
    'fresh evidence and callers': ('Verify and finish', r'\bMUST run\b[^.;\n]*\bfresh check\b[^.;\n]*\bmaterial failure cases\b[^.;\n]*\baffected callers\b'),
    'unobserved evidence': ('Verify and finish', r'\bMUST NOT treat\b[^.;\n]*\bcompilation\b[^.;\n]*\bworker verdict\b[^.;\n]*\bmissing, stale or skipped evidence\b[^.;\n]*\bproof\b'),
    'honest checks': ('Verify and finish', r'\bMUST NOT fabricate evidence or weaken checks\b'),
    'failed-check disclosure': ('Verify and finish', r'\bMUST disclose\b[^.;\n]*\bunprocessed batch items\b[^.;\n]*\bfailed checks\b[^.;\n]*\bunverified requirements\b'),
    'incomplete work': ('Verify and finish', r'\bMUST distinguish incomplete work from completion and report the missing evidence or permission\b'),
    'meaning': ('Words', r'\bMUST preserve actors, negation, conditions, exceptions, requirement strength, permissions, uncertainty and evidence limits\b'),
    'completion': ('Words', r'\bcomplete(?:\*\*)? = every required outcome has current passing evidence\b'),
    'outgoing secrets review': ('Verify and finish', r'\bMUST review all outgoing changes\b[^.;\n]*\baccidental files\b[^.;\n]*\bsecrets\b[^.;\n]*\bsensitive data\b[^.;\n]*\bunintended edits\b[^.;\n]*\bexcluding unrelated local work\b'),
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
    if len(text.split()) > 900:
        errors.append('Skill exceeds 900-word context budget')
    sections = dict(re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S))
    for title, phrases in REQUIRED.items():
        if title not in sections:
            errors.append(f'Missing section: {title}')
        body = sections.get(title, '').casefold()
        for phrase in phrases:
            # Coverage check only: wording presence cannot prove obedience.
            if phrase.casefold() not in body:
                errors.append(f'Missing rule coverage: {title}: {phrase}')
    for label, (title, pattern) in PROTECTIONS.items():
        if not re.search(pattern, sections.get(title, ''), re.I):
            errors.append(f'Missing or weakened protection: {title}: {label}')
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
    print(f'PASS: one yeet skill; {len(text.split())} words; metadata, links and rule coverage')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(validate())
    except (OSError, ValueError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
