"""Offline workflow regression; exercised through the YAML's actual Bash step.

Requires PyYAML, jq, and Bash. Run from repo root:
    python3 -B .github/tests/test_pr_labeler.py
The fake gh checks the request and supplies only synthetic pages; never calls GitHub.
"""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


WORKFLOW = Path('.github/workflows/labeler.yml')
UPSTREAM = 'actions/labeler@bf12e9b00b37c5c0ca2b87b79b2daf7891dbda13'
FAKE_GH = '''#!/usr/bin/env python3
import os
from pathlib import Path
import sys
assert sys.argv[1:] == [
    'api', '--paginate', 'repos/dannytsang/homeassistant-config/pulls?state=open&per_page=100',
], sys.argv[1:]
sys.stdout.write(Path(os.environ['FIXTURE']).read_text())
sys.exit(int(os.environ['FIXTURE_EXIT']))
'''


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = WORKFLOW.read_text()
        cls.workflow = yaml.load(cls.source, Loader=yaml.BaseLoader)

    def test_only_scheduled_runs_on_canonical_main(self):
        self.assertEqual(self.workflow['on'], {'schedule': [{'cron': '17 * * * *'}]})
        self.assertEqual(set(self.workflow['jobs']), {'discover', 'labeler'})
        condition = self.workflow['jobs']['discover']['if']
        self.assertEqual(condition, "github.repository == 'dannytsang/homeassistant-config'"
                         " && github.ref == 'refs/heads/main'")
        self.assertEqual(self.workflow['concurrency']['cancel-in-progress'], 'false')

    def test_least_privilege_and_no_code_or_untrusted_expression_in_shell(self):
        workflow = self.workflow
        self.assertEqual(workflow['permissions'], {})
        read, write = (workflow['jobs'][job] for job in ('discover', 'labeler'))
        self.assertEqual(read['permissions'], {'pull-requests': 'read'})
        self.assertEqual(write['permissions'], {'contents': 'read', 'pull-requests': 'write'})
        self.assertNotIn('secrets.', self.source)
        self.assertEqual(len(read['steps']), 1)
        discovery = read['steps'][0]
        self.assertEqual(discovery['shell'], 'bash')  # Actions enables pipefail.
        self.assertEqual(discovery['env'], {'GH_TOKEN': '${{ github.token }}'})
        self.assertEqual(read['outputs'], {'pr-numbers':
                         '${{ steps.' + discovery['id'] + '.outputs.pr-numbers }}'})
        self.assertNotIn('${{', discovery['run'])
        self.assertEqual(len(write['steps']), 1)
        self.assertEqual(write['steps'][0]['uses'], UPSTREAM)
        self.assertEqual(write['steps'][0]['with']['sync-labels'], 'true')
        self.assertEqual(write['steps'][0]['with']['pr-number'],
                         '${{ needs.discover.outputs.pr-numbers }}')
        self.assertEqual(write['needs'], 'discover')
        self.assertIn("needs.discover.outputs.pr-numbers != ''", write['if'])

    def run_discovery(self, pages, exit_code=0):
        self.assertIn('discover', self.workflow['jobs'], 'workflow has no discovery job')
        script = self.workflow['jobs']['discover']['steps'][0]['run']
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            fake = directory / 'gh'
            fake.write_text(FAKE_GH)
            fake.chmod(0o700)
            fixture = directory / 'pages'
            fixture.write_text('\n'.join(json.dumps(page) for page in pages))
            output = directory / 'output'
            output.touch()
            env = dict(PATH=f'{temp}{os.pathsep}{os.defpath}', FIXTURE=str(fixture),
                       FIXTURE_EXIT=str(exit_code), GITHUB_OUTPUT=str(output),
                       GITHUB_STEP_SUMMARY=str(directory / 'summary'))
            result = subprocess.run(['bash', '--noprofile', '--norc', '-eo', 'pipefail', '-c', script],
                                    env=env, cwd=directory, capture_output=True, text=True, timeout=10)
            return result, output.read_text()

    def test_collects_all_open_prs_without_using_fork_title_branch_or_draft(self):
        marker = 'untrusted PR text\n::notice::ignored'
        result, output = self.run_discovery([
            [{'number': 41, 'title': marker, 'head': {'repo': {'fork': True}, 'ref': marker}}],
            [{'number': 42, 'head': {'repo': {'fork': False}}}, {'number': 43, 'draft': True}],
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(output, r'\Apr-numbers<<([^\n]+)\n41\n42\n43\n\1\n\Z')
        for fragment in marker.splitlines():
            self.assertNotIn(fragment, result.stdout + result.stderr + output)

    def test_pagination_overlap_does_not_reconcile_same_pr_twice(self):
        result, output = self.run_discovery([[{'number': 41}], [{'number': 41}]])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output.splitlines()[1:-1], ['41'])

    def test_empty_list_does_not_produce_any_pr_number(self):
        result, output = self.run_discovery([[]])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(output, ('', 'pr-numbers=\n'))

    def test_invalid_identifiers_fail_closed_even_after_a_valid_page(self):
        for number in ('41', '41\n42', True, None, 0, -1, 4.5, 9007199254740992):
            with self.subTest(number=number):
                result, output = self.run_discovery([[{'number': 41}], [{'number': number}]])
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(output, '')

    def test_api_failure_does_not_publish_partial_list(self):
        result, output = self.run_discovery([[{'number': 41}]], exit_code=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(output, '')

    def test_missing_or_unexpected_page_fails_closed(self):
        for pages in ([], [[{'number': 41}], {'message': 'not a page'}]):
            with self.subTest(pages=pages):
                result, output = self.run_discovery(pages)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(output, '')


if __name__ == '__main__':
    unittest.main()
