"""Read-only handover validation. No app imports, database or site commands."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / 'docs/project-context'
APP = ROOT / 'custom_apps/led_planning/led_planning'
BENCH = ROOT.parent
DOC_NAMES = (
    'HANDOVER.md', 'CURRENT_STATE.md', 'SYSTEM_ARCHITECTURE.md',
    'PROCESS_INTEGRATION.md', 'CODE_NAVIGATION.md', 'DECISION_LOG.md',
    'DEVELOPMENT_RUNBOOK.md', 'CLAUDE_SETUP.md', 'CLAUDE_ONBOARDING.md',
    'HANDOVER_VALIDATION.md',
)
ALLOWED_EXISTING = {
    '.gitignore', '.specify/integration.json', 'README.md',
    *('docs/project-context/' + name for name in (
        'SOURCE_INDEX.md', 'PROJECT_OVERVIEW.md', 'SYSTEM_ARCHITECTURE.md',
        'PROCESS_INTEGRATION.md', 'DATA_AND_PERMISSIONS.md',
        'FUNCTIONAL_BASELINE.md', 'TEST_AND_RESEARCH_BASELINE.md', 'KNOWN_LIMITATIONS.md',
    )),
}
ALLOWED_NEW = {
    'CLAUDE.md', 'led-handover.code-workspace', 'scripts/verify_handover.py',
    '.specify/integrations/claude.manifest.json',
    *('docs/project-context/' + name for name in DOC_NAMES),
}


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def symbols(path):
    tree = ast.parse(path.read_text())
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        if isinstance(node, ast.ClassDef):
            names.update(node.name + '.' + item.name for item in node.body
                         if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)))
        if isinstance(node, ast.Assign):
            names.update(target.id for target in node.targets if isinstance(target, ast.Name))
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path,
                        help='Original external preservation baseline; never regenerated here.')
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text())
    checks = {}

    def check(label, value):
        checks[label] = bool(value)

    docs = [ROOT / 'CLAUDE.md', *(CONTEXT / name for name in DOC_NAMES)]
    check('All handover documents exist', all(p.is_file() for p in docs))
    bad_links, bad_symbols, refs = [], [], set()
    for doc in docs:
        if not doc.is_file():
            continue
        text = doc.read_text()
        for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', text):
            if target.startswith(('https://', 'http://', '#')):
                continue
            local = target.split('#', 1)[0]
            if not (doc.parent / local).exists():
                bad_links.append(str(doc.relative_to(ROOT)) + ': ' + target)
        for source, symbol in re.findall(r'\b([PD]/[\w./-]+\.(?:py|js))(?::([\w.]+))?', text):
            path = (APP if source.startswith('P/') else APP / 'led_planning') / source[2:]
            refs.add((source, symbol))
            if not path.is_file() or (symbol and path.suffix == '.py' and symbol not in symbols(path)):
                bad_symbols.append(source + (':' + symbol if symbol else ''))
    check('Handover Markdown link targets', not bad_links)
    check('Documented Python symbols and source/test paths', not bad_symbols)
    javascript = {
        'generate_forecast': ('generate', 'save', 'invalidate', 'evaluationFit'),
        'forecast_evaluation': ('render', 'run', 'loadSaved', 'prior'),
        'demand_forecast_explorer': ('loadForecast', 'renderForecast', 'loadMaterials', 'renderMaterials', 'documentAction'),
        'production_control': ('load', 'addComparison', 'comparisonPresentation'),
    }
    js_bad = []
    for page, names in javascript.items():
        source = (APP / f'led_planning/page/{page}/{page}.js').read_text()
        for name in names:
            if not re.search(r'function\s+' + re.escape(name) + r'\s*\(', source):
                js_bad.append(page + ':' + name)
    check('Documented JavaScript entry functions', not js_bad)
    check('Six Page entry points', all('on_page_load' in p.read_text()
          for p in (APP / 'led_planning/page').glob('*/*.js')))
    native_files = [
        'stock/doctype/material_request/material_request.py',
        'buying/doctype/purchase_order/purchase_order.py',
        'stock/doctype/purchase_receipt/purchase_receipt.py',
        'manufacturing/doctype/work_order/work_order.py',
        'manufacturing/doctype/job_card/job_card.py',
        'stock/doctype/stock_entry/stock_entry.py',
    ]
    check('Native source navigation paths', all((BENCH / 'apps/erpnext/erpnext' / s).is_file() for s in native_files)
          and all((BENCH / 'apps/frappe/frappe' / s).is_file() for s in ['handler.py', 'model/document.py']))
    check('Current DocType count is nine', len(list((APP / 'led_planning/doctype').glob('*/*.json'))) == 9)
    all_changed, all_missing = [], []
    for name, expected in baseline['worktrees'].items():
        location = BENCH / name
        check(name + ' HEAD', git(location, 'rev-parse', 'HEAD').decode().strip() == expected['head'])
        check(name + ' branch', git(location, 'branch', '--show-current').decode().strip() == expected['branch'])
        changed, missing = [], []
        for filename, original in expected['files'].items():
            path = location / filename
            if not path.is_file():
                missing.append(filename)
            elif sha(path) != original:
                changed.append(filename)
        if location == ROOT:
            check('Only allowed existing handover files changed', set(changed) <= ALLOWED_EXISTING)
            all_changed = changed
            current = set(git(ROOT, 'ls-files', '-z').decode().split('\0')) | set(
                git(ROOT, 'ls-files', '--others', '--exclude-standard', '-z').decode().split('\0'))
            current.discard('')
            new = current - set(expected['files'])
            check('Only handover/integration files added', all(
                n in ALLOWED_NEW or re.fullmatch(r'\.claude/skills/speckit-[\w-]+/SKILL\.md', n) for n in new))
        else:
            check(name + ' original status', git(location, 'status', '--porcelain=v1', '--untracked-files=all').decode() == expected['status'])
            check(name + ' original tracked diff', hashlib.sha256(git(location, 'diff', 'HEAD', '--binary')).hexdigest() == expected['diff_sha256'])
            check(name + ' original file bytes', not changed)
        check(name + ' no original files removed', not missing)
        all_missing.extend(missing)
    check('All Git refs unchanged', git(ROOT, 'show-ref').decode() == baseline['protected_refs'])
    check('All protected site/common configuration hashes unchanged', all(
        Path(p).is_file() and sha(Path(p)) == h for p, h in baseline['protected_configs'].items()))
    check('Main app mapping unchanged', str((BENCH / 'apps/led_planning').resolve()) == baseline['app_mapping'])
    for name, commit in [('frappe', '49789a1711d4dde2be9c6888efe35651465f4b64'),
                         ('erpnext', '495380b59c8701629f25089bd3807e6ddf7f26c6')]:
        location = BENCH / 'apps' / name
        check(name + ' native commit/clean source', git(location, 'rev-parse', 'HEAD').decode().strip() == commit
              and not git(location, 'status', '--porcelain'))
    original_app = {k: v for k, v in baseline['worktrees'][ROOT.name]['files'].items() if k.startswith('custom_apps/')}
    check('All application/test/research bytes unchanged', all(sha(ROOT / p) == h for p, h in original_app.items()))
    original_specs = {k: v for k, v in baseline['worktrees'][ROOT.name]['files'].items() if k.startswith('specs/')}
    check('All feature artifacts/evidence/checklist markers unchanged', all(sha(ROOT / p) == h for p, h in original_specs.items()))
    pointer = json.loads((ROOT / '.specify/feature.json').read_text())
    check('Active Feature 004 pointer', pointer['feature_directory'] == 'specs/004-intelligent-forecast-planning')
    feature = ROOT / pointer['feature_directory']
    checklist = (feature / 'checklists/design-review.md').read_text()
    check('24 reviewer checklist items remain open', len(re.findall(r'^- \[ \]', checklist, re.M)) == 24)
    tasks = (feature / 'tasks.md').read_text()
    check('33 completed implementation tasks preserved', len(re.findall(r'^- \[[xX]\] T\d+', tasks, re.M)) == 33
          and not re.search(r'^- \[ \] T\d+', tasks, re.M))
    checksum_count, checksum_bad = 0, []
    manifests = [feature / 'SHA256SUMS', *(APP / f'research_data/integrated/exp0{n}/manifest.sha256' for n in [2, 3])]
    for manifest in manifests:
        for line in manifest.read_text().splitlines():
            if not line.strip():
                continue
            digest, filename = line.split(maxsplit=1)
            path = manifest.parent / filename.lstrip('*')
            checksum_count += 1
            if not path.is_file() or sha(path) != digest:
                checksum_bad.append(str(path))
    check('Feature and frozen-research manifest checksums', not checksum_bad)
    integration = json.loads((ROOT / '.specify/integration.json').read_text())
    check('Spec Kit 1.4.5 co-install preserves default', integration['version'] == '1.4.5'
          and set(integration['installed_integrations']) == {'codex', 'claude'}
          and integration['default_integration'] == 'codex')
    claude = json.loads((ROOT / '.specify/integrations/claude.manifest.json').read_text())
    check('Nine official Claude skills match manifest', len(claude['files']) == 9 and all(
        sha(ROOT / p) == h for p, h in claude['files'].items()))
    check('Claude invocation is explicit', all('disable-model-invocation: true' in (ROOT / p).read_text()
          and 'user-invocable: true' in (ROOT / p).read_text() for p in claude['files']))
    check('No extensions or hooks introduced', not (ROOT / '.specify/extensions').exists()
          and not (ROOT / '.specify/extensions.yml').exists())
    hidden_result = subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '--stdin'],
                                   input='\n'.join(['CLAUDE.md', 'scripts/verify_handover.py',
                                   'led-handover.code-workspace', *claude['files']]) + '\n',
                                   text=True, capture_output=True)
    check('Handover instructions and skills visible to Git', hidden_result.returncode == 1 and not hidden_result.stdout)
    check('Private Claude config and local feature pointer stay ignored', all(
        subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '-q', p]).returncode == 0
        for p in ['.claude/settings.local.json', '.claude/settings.json', '.specify/feature.json']))
    archive = args.baseline.parent / 'feature004-before-handover.tar.gz'
    archive_manifest = json.loads(Path(str(archive) + '.manifest.json').read_text())
    with tarfile.open(archive) as tar:
        check('Original 466-file source archive hashes', len(archive_manifest) == 466 and all(
            hashlib.sha256(tar.extractfile(m['path']).read()).hexdigest() == m['sha256'] for m in archive_manifest))
        check('Required ignored feature pointer/CSS preserved', all(
            tar.extractfile(p).read() == (ROOT / p).read_bytes() for p in [
                '.specify/feature.json', 'custom_apps/led_planning/led_planning/public/dist/css/led_planning.bundle.FEATURE02.css']))
    failed = [k for k, v in checks.items() if not v]
    result = {'passed': sum(checks.values()), 'failed': len(failed), 'checks': checks,
              'source_references_checked': len(refs), 'checksum_entries_checked': checksum_count,
              'protected_configurations_checked': len(baseline['protected_configs']),
              'existing_files_changed': all_changed, 'bad_links': bad_links,
              'bad_source_references': bad_symbols, 'bad_js_symbols': js_bad,
              'bad_checksums': checksum_bad, 'missing_original_files': all_missing,
              'database_access': 'none; no app imports or database/site commands'}
    print(json.dumps(result, indent=2))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
