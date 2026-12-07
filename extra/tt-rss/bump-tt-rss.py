#!/usr/bin/env python3
"""Build and release tt-rss at the latest upstream default-branch commit.

Run from the tt-rss package checkout, which must have no tracked changes.
updpkgsums updates the Git repository in makepkg's SRCDEST before the build.
Review advisory links and the release commit message in your Git editor.
If a build or release fails, inspect the package checkout before retrying.
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

PACKAGE = Path.cwd()
ADVISORY = re.compile(r'\bGHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}\b', re.IGNORECASE)
ADVISORY_URL = 'https://github.com/tt-rss/tt-rss/security/advisories/'

def run(*args: str, cwd: Path, capture: bool = False, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None, env=env)
    return result.stdout.strip() if capture else ''

def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()

    if run('git', 'status', '--porcelain', '--untracked-files=no', cwd=PACKAGE, capture=True):
        raise RuntimeError('tt-rss has tracked changes; commit or clean them before running')

    # Check the package checkout and record its current upstream commit.
    pkgbuild = PACKAGE / 'PKGBUILD'
    contents = pkgbuild.read_text()
    matches = list(re.finditer(r'^_commit=([0-9a-f]{40})$', contents, re.MULTILINE))
    if len(matches) != 1:
        raise RuntimeError('expected exactly one full _commit hash in PKGBUILD')
    old_commit = matches[0].group(1)

    # Refresh the source cache and find the latest upstream commit.
    config = Path.home() / '.config/pacman/makepkg.conf'
    srcdest = run('bash', '-c', 'source "$1" && printf "%s" "$SRCDEST"',
                  'bash', str(config), cwd=PACKAGE, capture=True)
    if not srcdest:
        raise RuntimeError(f'SRCDEST is not set in {config}')
    repo = Path(srcdest).expanduser() / 'tt-rss'
    run('updpkgsums', cwd=PACKAGE)
    new_commit = run('git', '-c', 'safe.bareRepository=all', 'rev-parse',
                     'HEAD^{commit}', cwd=repo, capture=True)
    if new_commit == old_commit:
        print('tt-rss is already up to date')
        return

    # Collect security advisories from the intervening upstream commits.
    run('git', '-c', 'safe.bareRepository=all', 'merge-base', '--is-ancestor',
        old_commit, new_commit, cwd=repo)
    messages = run('git', '-c', 'safe.bareRepository=all', 'log', '--format=%B',
                   f'{old_commit}..{new_commit}', cwd=repo, capture=True)
    advisory_ids = dict.fromkeys('GHSA-' + match[5:].lower() for match in ADVISORY.findall(messages))
    advisories = [ADVISORY_URL + advisory_id for advisory_id in advisory_ids]
    print(f'Updating tt-rss from {old_commit} to {new_commit}', flush=True)
    if advisories:
        print('Upstream security advisories:', *advisories, sep='\n', flush=True)

    # Bump the commit and build the package.
    contents = pkgbuild.read_text()
    pkgbuild.write_text(contents.replace(f'_commit={old_commit}', f'_commit={new_commit}', 1))
    # updpkgsums calculated checksums for the old commit before the bump.
    run('pkgctl', 'build', '-o', '--update-checksums', cwd=PACKAGE)

    # Prepare the release message for review and release the package.
    git_editor = run('git', 'var', 'GIT_EDITOR', cwd=PACKAGE, capture=True)
    with tempfile.TemporaryDirectory(prefix='tt-rss-bump-') as tmp:
        tmpdir = Path(tmp)
        # Preserve commitpkg's versioned subject and issue-closing message,
        # then let the usual Git editor review the complete message.
        editor = tmpdir / 'editor'
        editor.write_text(
            '#!/bin/sh\n'
            'if [ -n "$TT_RSS_ADVISORIES" ]; then\n'
            '  printf "\\n%s\\n" "$TT_RSS_ADVISORIES" >> "$1"\n'
            'fi\n'
            'exec sh -c "$TT_RSS_EDITOR \\\"\\$@\\\"" tt-rss-editor "$@"\n'
        )
        editor.chmod(0o700)
        env = os.environ.copy()
        env['GIT_EDITOR'] = str(editor)
        env['TT_RSS_EDITOR'] = git_editor
        env['TT_RSS_ADVISORIES'] = '\n'.join(advisories)
        run('pkgctl', 'release', cwd=PACKAGE, env=env)

if __name__ == '__main__':
    main()
