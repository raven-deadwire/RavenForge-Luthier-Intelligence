#!/usr/bin/env python3
"""Check that GitHub Pages serves every published file of this checkout intact.

Usage: python3 tools/check_pages_integrity.py LIVE_ROOT [--rounds N] [--wait SECONDS]

On 2026-12-13 two successful Pages deployments served hundreds of files as
HTTP 200 with an empty body (index.html and scripts among them) for twelve
hours. Nothing reported it: the build was green and the files were fine in git.

Every tracked file that Pages publishes is fetched and compared byte for byte
with the checkout. The CDN keeps a response for ten minutes, so a file that is
empty or different is fetched again in later rounds before it counts:

  empty      200 with no body although the file has content        -> failure
  different  200 with other content after the last round           -> failure
  error      5xx or a network error after the last round           -> failure
  missing    404; files Pages does not publish (reported, allowed
             except for the pages every visitor loads)
"""
import argparse, concurrent.futures, hashlib, json, os, pathlib, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

# Never published: dot and underscore paths (Pages drops them) and node_modules.
SKIPPED_PARTS = ('.', '_')
SKIPPED_ROOTS = ('node_modules/',)
# A 404 for one of these is a broken site, not an unpublished file.
REQUIRED = ('index.html', 'ko.html', 'de.html', '404.html', 'configurator.html', 'manual/chimera.html')


def published(paths):
    for name in paths:
        if name.startswith(SKIPPED_ROOTS) or any(part.startswith(SKIPPED_PARTS) for part in name.split('/')):
            continue
        yield name


def fetch(root, name):
    url = root + urllib.parse.quote(name, safe='/')
    request = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'User-Agent': 'ravenforge-pages-integrity'})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, b''
    except Exception as error:  # timeouts, resets
        return 0, str(error).encode()


def classify(name, expected, status, body):
    if status == 404:
        return 'missing'
    if status != 200:
        return 'error'
    if body == expected:
        return 'ok'
    return 'empty' if not body and expected else 'different'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root')
    parser.add_argument('--rounds', type=int, default=4)
    parser.add_argument('--wait', type=int, default=240)
    parser.add_argument('--report')
    args = parser.parse_args()
    root = args.root.rstrip('/') + '/'
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], text=True).split('\0')
    paths = [name for name in published(tracked) if name]
    assert 'index.html' in paths, 'run from the repository root'
    state, seen_empty, history = {}, set(), []
    pending = paths
    for round_number in range(1, args.rounds + 1):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda name: fetch(root, name), pending))
        problems = []
        for name, (status, body) in zip(pending, results):
            expected = pathlib.Path(name).read_bytes()
            state[name] = classify(name, expected, status, body)
            if state[name] == 'empty':
                seen_empty.add(name)
            if state[name] in ('empty', 'different', 'error'):
                # What came back: the HTTP status, or the network error when there was none.
                detail = f'HTTP {status}, {len(body)} of {len(expected)} bytes' if status else body.decode(errors='replace')[:160]
                problems.append({'round': round_number, 'file': name, 'kind': state[name], 'detail': detail})
        history.extend(problems)
        pending = [name for name in pending if state[name] in ('empty', 'different', 'error')]
        counts = {kind: sum(1 for value in state.values() if value == kind) for kind in ('ok', 'empty', 'different', 'error', 'missing')}
        print(f'round {round_number}/{args.rounds}: {counts}', flush=True)
        # Name every file that is not right in this round, also the ones a later round clears.
        for problem in problems[:50]:
            print(f"  {problem['kind']}: {problem['file']} ({problem['detail']})", flush=True)
        if len(problems) > 50:
            print(f'  ... and {len(problems) - 50} more, all in the report', flush=True)
        if not pending or round_number == args.rounds:
            break
        time.sleep(args.wait)
    by_kind = {kind: sorted(name for name, value in state.items() if value == kind) for kind in ('empty', 'different', 'error', 'missing')}
    missing_required = [name for name in by_kind['missing'] if name in REQUIRED]
    report = {'root': root, 'commit': sha, 'checked': len(paths), 'ok': sum(1 for value in state.values() if value == 'ok'),
              'recovered_after_empty': sorted(seen_empty - set(by_kind['empty'])), **by_kind, 'missing_required': missing_required,
              # Every problem seen in any round, with what the server answered.
              'rounds': history}
    if args.report:
        pathlib.Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.report).write_text(json.dumps(report, indent=2) + '\n')

    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            for kind in ('empty', 'different', 'error'):
                output.write(f'{kind}={len(by_kind[kind])}\n')
            output.write(f'missing_required={len(missing_required)}\n')

    def shown(names):
        return ', '.join(names[:12]) + (f' (+{len(names) - 12} more)' if len(names) > 12 else '')

    if by_kind['missing']:
        print(f"::notice title=Not published::{len(by_kind['missing'])} tracked files answer 404: {shown(by_kind['missing'])}")
    final = set(by_kind['empty']) | set(by_kind['different']) | set(by_kind['error'])
    retried = sorted({problem['file'] for problem in history if problem['kind'] == 'error'} - final)
    if retried:
        print(f"::warning title=Requests failed at first::{len(retried)} files needed another round: {shown(retried)}")
    if report['recovered_after_empty']:
        print(f"::warning title=Empty responses recovered::{len(report['recovered_after_empty'])} files were served empty at first: {shown(report['recovered_after_empty'])}")
    failed = False
    for kind, title in (('empty', 'Pages serves empty files'), ('different', 'Pages content differs from the commit'), ('error', 'Pages requests failed')):
        if by_kind[kind]:
            failed = True
            print(f"::error title={title}::{len(by_kind[kind])} of {len(paths)} files on {root} for {sha[:12]}: {shown(by_kind[kind])}")
    if missing_required:
        failed = True
        print(f"::error title=Required pages are missing::{shown(missing_required)}")
    if failed:
        print('The workflow publishes the site again when files are empty; otherwise rerun the latest "pages build and deployment" run and then this check.')
        return 1
    print(f"::notice title=Pages is intact::{report['ok']} published files on {root} match {sha[:12]}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
