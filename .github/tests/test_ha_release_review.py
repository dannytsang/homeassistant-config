"""Offline regression tests; no network or credentials are used."""
import http.client
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))


def http_response(headers, body, status=b'200 OK'):
    socket = Mock()
    socket.makefile.return_value = io.BytesIO(b'HTTP/1.1 ' + status + b'\r\n' + headers + b'\r\n\r\n' + body)
    response = http.client.HTTPResponse(socket)
    response.begin()
    return response


def fixed_length(body, extra=0):
    return http_response(f'Content-Length: {len(body) + extra}'.encode(), body)


class ReleaseReviewTest(unittest.TestCase):
    def setUp(self):
        self.review = importlib.import_module('ha_release_review')
        self.sha = '1' * 40
        self.site = '2' * 40
        self.tag = '2026.12.0'
        self.month = {'tag_name': self.tag, 'draft': False, 'prerelease': False,
                      'published_at': '2026-12-02T18:57:16Z', 'body':
                      'Notes [here](https://www.home-assistant.io/blog/2026/12/02/release-202612/).'}
        self.notes = ('---\ntitle: 2026.12\n---\n## Backward-incompatible changes\n'
                      '{% details "MQTT" %}\nCheck MQTT.\n{% enddetails %}\n'
                      '## All changes\n[Full changelog](/changelogs/core-2026.12)\n')
        self.changelog = ('---\ntitle: Full changelog for Home Assistant 2026.12\n---\n## All changes\n'
                          '- [Backend](#backend)\n- [Frontend](#frontend)\n'
                          '### Backend\n- Change MQTT settings ([@maintainer] - [#123456])\n'
                          '### Frontend\n- Refresh dashboard controls ([@maintainer] - [frontend#12345])\n')
        self.config = ['mqtt', 'openid']

    def response(self, findings='{"findings":[[1,"breaking"]]}', reason='STOP'):
        return {'candidates': [{'finishReason': reason, 'content': {'parts': [{'text': findings}]}}]}

    def github(self, path, **_):
        if '/issues?' in path:
            return []
        if path.endswith(('/releases/latest', '/releases/tags/' + self.tag)):
            return self.month
        if path.endswith('/commits/current'):
            return {'sha': self.site}
        if '/actions/' in path:
            return {'workflow_runs': []}
        self.fail(path)

    def test_automatic_and_manual_exact_use_correct_stable_endpoints(self):
        for requested, suffix in [('', '/releases/latest'), (self.tag, '/releases/tags/' + self.tag)]:
            gh = Mock(side_effect=self.github)
            self.assertEqual(self.review.release(gh, requested), self.month)
            self.assertTrue(gh.call_args.args[0].endswith(suffix))

    def test_rejects_non_core_noncanonical_or_unreleased_tags(self):
        for tag in ('2026.0.1', '2026.12.01', '2026.12.0b1', 'v2026.12.0', '2026.12.0\n', '--'):
            with self.assertRaises(self.review.Closed):
                self.review.release(Mock(), tag)
        for field in ('draft', 'prerelease'):
            with self.assertRaises(self.review.Closed):
                self.review.release(Mock(return_value={**self.month, field: True}), '')

    def test_analysis_uses_pinned_sources_and_never_publishes_source_or_model_prose(self):
        raw = Mock(side_effect=[self.notes.replace('Check MQTT.', 'Check MQTT. INJECT @someone.'), self.changelog])
        model = Mock(return_value=self.response())
        packet = self.review.analyse(self.github, raw, model, self.sha, '', self.config)
        self.assertTrue(all(self.site in call.args[0] for call in raw.call_args_list))
        title, body = self.review.render(packet, self.sha, self.config)
        self.assertEqual(title, 'Home Assistant Core 2026.12.0 release review')
        self.assertIn('mqtt', body)
        self.assertIn('#L4-L7', body)
        self.assertIn('HACS', body)
        self.assertNotIn('INJECT', body)
        self.assertNotIn('@someone', json.dumps(packet))
        self.assertIn('INJECT', json.dumps(model.call_args.args))

    def test_patch_uses_monthly_sources_and_exact_patch_notes(self):
        tag = '2026.12.1'
        exact = {**self.month, 'tag_name': tag, 'body': '- Repair MQTT regression ([#123456]).'}
        gh = Mock(side_effect=lambda p: exact if p.endswith('/tags/' + tag) else self.github(p))
        model = Mock(return_value=self.response('{"findings":[[1,"notable"]]}'))
        packet = self.review.analyse(gh, Mock(side_effect=[self.notes, self.changelog]), model,
                                     self.sha, tag, self.config)
        self.assertIn('Repair MQTT regression', json.dumps(model.call_args.args))
        self.assertIn('Exact patch notes', self.review.render(packet, self.sha, self.config)[1])
        evidence = json.loads(model.call_args.args[0]['contents'][0]['parts'][0]['text'])['evidence']
        self.assertEqual({label for label, _, _ in evidence}, {'Exact patch notes'})
        tampered = {**packet, 'findings': [['mqtt', 'notes', 4, 7, 'breaking']]}
        with self.assertRaises(self.review.Closed):
            self.review.render(tampered, self.sha, self.config)

    def test_historical_monthly_prompt_excludes_later_notes_and_changelog_sections(self):
        notes = self.notes.replace('## Backward-', '## Patch releases\n'
                                   '### 2026.12.3 - December 21\n- LATER_POST MQTT ([#900003]).\n'
                                   '## Backward-')
        notes += '## 2026.12.4 - December 28\n- LATER_HEADING MQTT ([#900004]).\n'
        log = self.changelog + '## 2026.12.3 - December 21\n### Backend\n- LATER_LOG MQTT ([#900003]).\n'
        model = Mock(return_value=self.response())
        packet = self.review.analyse(self.github, Mock(side_effect=[notes, log]), model,
                                     self.sha, self.tag, self.config)
        sent = json.dumps(model.call_args.args)
        self.assertNotIn('LATER_', sent)
        self.assertIn('Change MQTT settings', sent)
        start = notes.splitlines().index('## Backward-incompatible changes') + 1
        self.assertEqual(packet['findings'], [['mqtt', 'notes', start, start + 3, 'breaking']])

    def test_historical_format_uses_unpadded_slug_and_flat_base_changelog_only(self):
        tag = '2026.9.0'
        exact = {**self.month, 'tag_name': tag, 'published_at': '2026-09-02T18:57:16Z',
                 'body': 'https://www.home-assistant.io/blog/2026/09/02/release-20269/'}
        gh = Mock(side_effect=lambda p: exact if p.endswith('/tags/' + tag) else self.github(p))
        notes = self.notes.replace('2026.12', '2026.9')
        log = ('---\ntitle: Full changelog for Home Assistant 2026.9\n---\n## All changes\n\n'
               '- Update MQTT discovery ([@maintainer] - [#100004])\n'
               '## Release 2026.9.1 - September 5\n- LATER MQTT fix ([@maintainer] - [#100005])\n')
        raw = Mock(side_effect=[notes, log])
        model = Mock(return_value=self.response())
        packet = self.review.analyse(gh, raw, model, self.sha, tag, self.config)
        self.assertTrue(raw.call_args_list[0].args[0].endswith('/2026-09-02-release-20269.markdown'))
        sent = json.dumps(model.call_args.args)
        self.assertIn('Update MQTT discovery', sent)
        self.assertNotIn('LATER', sent)
        self.assertEqual(packet['version'], tag)

    def test_exact_earlier_patch_cannot_cite_base_or_later_patch_evidence(self):
        tag = '2026.12.1'
        exact = {**self.month, 'tag_name': tag, 'body': '- Repair MQTT regression ([@maintainer] - [#123457]).'}
        gh = Mock(side_effect=lambda p: exact if p.endswith('/tags/' + tag) else self.github(p))
        later = '## 2026.12.3 - December 21\n- LATER MQTT removal ([@maintainer] - [#123458]).\n'
        # The later MQTT section must not produce a second match reference.
        model = Mock(return_value=self.response('{"findings":[[2,"breaking"]]}'))
        with self.assertRaisesRegex(self.review.Closed, 'allowlist'):
            self.review.analyse(gh, Mock(side_effect=[self.notes + later, self.changelog + later]),
                                model, self.sha, tag, self.config)
        sent = json.dumps(model.call_args.args)
        self.assertIn('Repair MQTT regression', sent)
        self.assertNotIn('LATER', sent)
        self.assertNotIn('Change MQTT settings', sent)

    def test_bad_or_incomplete_source_never_calls_model(self):
        for notes, changelog in [('pointer only', self.changelog), (self.notes, 'placeholder'),
                                 (self.notes.replace('Backward-incompatible changes', 'Unfinished'), self.changelog)]:
            model = Mock()
            with self.assertRaises(self.review.Closed):
                self.review.analyse(self.github, Mock(side_effect=[notes, changelog]), model,
                                    self.sha, '', self.config)
            model.assert_not_called()

    def test_heading_only_or_placeholder_sources_stop_analysis_cli_before_model(self):
        cases = [
            (self.notes.replace('{% details "MQTT" %}\nCheck MQTT.\n{% enddetails %}\n', ''), self.changelog),
            (self.notes.replace('Check MQTT.', 'TODO: Add details.'), self.changelog),
            (self.notes.replace('{% enddetails %}\n', ''), self.changelog),
            (self.notes, self.changelog.split('### Backend')[0]),
            (self.notes, self.changelog.replace('- Change MQTT settings ([@maintainer] - [#123456])', '- TBD')),
            (self.notes, self.changelog.split('### Frontend')[0]),
        ]
        env = {'GITHUB_REPOSITORY': self.review.REPO, 'GITHUB_REF': 'refs/heads/main',
               'GITHUB_SHA': self.sha, 'GH_TOKEN': 'reader'}
        for i, (notes, log) in enumerate(cases):
            with (self.subTest(i=i), tempfile.TemporaryDirectory() as tmp,
                  patch.dict(os.environ, {**env, 'GITHUB_OUTPUT': str(Path(tmp) / 'packet')}, clear=True),
                  patch.object(self.review, 'inventory', return_value=self.config),
                  patch.object(self.review, 'github', return_value=self.github),
                  patch.object(self.review, 'raw_text', side_effect=[notes, log]),
                  patch.object(self.review, 'gemini', return_value=Mock(return_value=self.response('{"findings":[]}'))) as model,
                  patch.object(sys, 'argv', ['review', 'analyse']),
                  patch.object(sys, 'stdout', io.StringIO()), patch.object(sys, 'stderr', io.StringIO())):
                self.assertEqual(self.review.main(), 1)
                model.assert_not_called()
                self.assertFalse((Path(tmp) / 'packet').exists())

    def test_analysis_cli_rejects_early_eof_after_parseable_changelog(self):
        log = ('---\ntitle: Full changelog for Home Assistant 2026.12\n---\n## All changes\n'
               '- Revise MQTT café settings ([#123456])\n').encode()
        model = Mock(return_value=self.response())
        with tempfile.TemporaryDirectory() as tmp:
            for extra, expected in [(200, 1), (0, 0)]:
                output = Path(tmp) / f'packet-{extra}'
                env = {'GITHUB_REPOSITORY': self.review.REPO, 'GITHUB_REF': 'refs/heads/main',
                       'GITHUB_SHA': self.sha, 'GH_TOKEN': 'reader', 'GITHUB_OUTPUT': str(output)}
                model.reset_mock()
                stderr = io.StringIO()
                with (self.subTest(extra=extra), patch.dict(os.environ, env, clear=True),
                      patch.object(self.review, 'inventory', return_value=self.config),
                      patch.object(self.review, 'github', return_value=self.github),
                      patch.object(self.review.OPENER, 'open', side_effect=[
                          fixed_length(self.notes.encode()), fixed_length(log, extra)]),
                      patch.object(self.review, 'gemini', return_value=model),
                      patch.object(sys, 'argv', ['review', 'analyse']),
                      patch.object(sys, 'stdout', io.StringIO()), patch.object(sys, 'stderr', stderr)):
                    self.assertEqual(self.review.main(), expected)
                    if extra:
                        self.assertFalse(output.exists())
                        model.assert_not_called()
                        self.assertIn('Official notes: incomplete response', stderr.getvalue())
                        self.assertNotIn('café', stderr.getvalue())
                    else:
                        self.assertTrue(output.read_text().startswith('packet='))
                        model.assert_called_once()

    def test_writer_refuses_incomplete_issue_inventory_before_post(self):
        packet = self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                     Mock(return_value=self.response()), self.sha, '', self.config)
        with patch.object(self.review.OPENER, 'open', side_effect=[fixed_length(b'[]', 15)]) as opener:
            with self.assertRaisesRegex(self.review.Closed, 'GitHub: incomplete response'):
                self.review.publish(self.review.github('writer'), packet, self.sha, self.config)
            opener.assert_called_once()
            self.assertEqual(opener.call_args.args[0].get_method(), 'GET')

    def test_wire_rejects_ambiguous_or_unverifiable_framing(self):
        cases = [(b'Content-Type: application/json', b'200 OK'),
                 (b'Content-Length: 2\r\nContent-Length: 2', b'200 OK'),
                 (b'Content-Length: +2', b'200 OK'),
                 (b'Content-Length: 2\r\nTransfer-Encoding: chunked', b'200 OK'),
                 (b'Content-Length: 2', b'206 Partial Content')]
        for headers, status in cases:
            with (self.subTest(headers=headers, status=status),
                  patch.object(self.review.OPENER, 'open', return_value=http_response(headers, b'[]', status)),
                  self.assertRaises(self.review.Closed)):
                self.review.github()('/synthetic')

    def test_wire_requires_complete_chunked_data_and_terminal_trailers(self):
        complete = b'2;trace=ok\r\n[]\r\n0\r\nX-Trace: ok\r\n\r\n'
        headers = b'Transfer-Encoding: chunked'
        for body in (complete, complete[:-2], b'2\r\n[]\r\n', b'3\r\n[]', b'2\r\n[]XX0\r\n\r\n'):
            with (self.subTest(body=body),
                  patch.object(self.review.OPENER, 'open', return_value=http_response(headers, body))):
                if body == complete:
                    self.assertEqual(self.review.github()('/synthetic'), [])
                else:
                    with self.assertRaises(self.review.Closed):
                        self.review.github()('/synthetic')

    def test_wire_enforces_cap_for_both_framing_modes(self):
        for response in (fixed_length(b'abc'), http_response(b'Transfer-Encoding: chunked', b'3\r\nabc\r\n0\r\n\r\n')):
            with (patch.object(self.review.OPENER, 'open', return_value=response),
                  self.assertRaisesRegex(self.review.Closed, 'response exceeded its limit')):
                self.review.wire('https://example.invalid', 'Synthetic', limit=2, as_json=False)

    def test_explicit_no_breaking_changes_with_substantive_changelog_is_valid(self):
        notes = self.notes.replace('{% details "MQTT" %}\nCheck MQTT.\n{% enddetails %}',
                                   'There are no backward-incompatible changes in this release.')
        packet = self.review.analyse(self.github, Mock(side_effect=[notes, self.changelog]),
                                     Mock(return_value=self.response('{"findings":[]}')),
                                     self.sha, '', self.config)
        self.assertEqual(packet['findings'], [])
        self.assertIn('This does not establish compatibility.', self.review.render(packet, self.sha, self.config)[1])

    def test_wire_offers_only_lexically_grounded_pairs_and_decodes_source_coordinates(self):
        config = ['mqtt', 'zigbee', 'device_tracker']
        chunks = [
            ('notes', 1, 2, 'preMQTT mqtt_bridge zhab device_trackerish'),
            ('notes', 4, 7, '{% details "ZHA" %}\nUpdate MQTT and device tracker.'),
            ('changes', 30, 37, '- Fix MQTT ([#12345]); DEVICE_TRACKER also changed.'),
        ]
        envelope = self.response('{"findings":[[2,"breaking"],[5,"compatibility"]]}')
        with patch.object(self.review.OPENER, 'open',
                          return_value=fixed_length(json.dumps(envelope).encode())) as opener:
            findings = self.review.model_findings(self.review.gemini('synthetic-key'), config, chunks)
        self.assertEqual(findings, [['zigbee', 'notes', 4, 7, 'breaking'],
                                    ['device_tracker', 'changes', 30, 37, 'compatibility']])
        opener.assert_called_once()
        wire = json.loads(opener.call_args.args[0].data)
        self.assertEqual(json.loads(wire['contents'][0]['parts'][0]['text']), {'evidence': [
            ['Official monthly release notes', chunks[0][3], []],
            ['Official monthly release notes', chunks[1][3], [[1, 'mqtt'], [2, 'zigbee'], [3, 'device_tracker']]],
            ['Official monthly changelog', chunks[2][3], [[4, 'mqtt'], [5, 'device_tracker']]],
        ]})

    def test_gemini_request_uses_same_typed_schema_at_realistic_inventory_and_section_scale(self):
        large_config = ['mqtt', *(f'synthetic_{n:02}' for n in range(56)), 'zigbee']
        large_chunks = [('changes', n, n, 'ZHA and MQTT update' if n in (203, 500)
                         else f'Unrelated changelog entry {n}') for n in range(1, 501)]
        schemas = []
        for config, chunks in [(self.config, [('patch', 4, 5, 'MQTT update')]),
                               (large_config, large_chunks[:203]), (large_config, large_chunks)]:
            refs = [[1, 'mqtt']]
            rows = [[1, 'notable']]
            if config is large_config:
                last_ref = 4 if len(chunks) == 500 else 2
                rows = [[last_ref - 1, 'notable'], [last_ref, 'compatibility']]
                refs.extend([[2, 'zigbee']])
            response = self.response(json.dumps({'findings': rows}))
            with patch.object(self.review.OPENER, 'open',
                              return_value=fixed_length(json.dumps(response).encode())) as opener:
                findings = self.review.model_findings(self.review.gemini('synthetic-key'), config, chunks)
            opener.assert_called_once()
            request = json.loads(opener.call_args.args[0].data)
            prompt = json.loads(request['contents'][0]['parts'][0]['text'])
            generation = request['generationConfig']
            self.assertEqual(generation['responseMimeType'], 'application/json')
            schema = generation.get('responseJsonSchema')
            self.assertIsNotNone(schema, 'JSON MIME type alone does not constrain the findings')
            schemas.append(schema)
            self.assertEqual(set(prompt), {'evidence'})
            self.assertEqual([entry[:2] for entry in prompt['evidence']],
                             [[self.review.DOC_NAMES[doc], text] for doc, _, _, text in chunks])
            expected_refs = {203: refs, 500: [[3, 'mqtt'], [4, 'zigbee']]} if config is large_config else {1: refs}
            self.assertEqual([entry[2] for entry in prompt['evidence']],
                             [expected_refs.get(n, []) for n in range(1, len(chunks) + 1)])
            self.assertEqual(schema['type'], 'object')
            self.assertFalse(schema['additionalProperties'])
            self.assertEqual(schema['required'], ['findings'])
            array = schema['properties']['findings']
            self.assertEqual(set(array), {'type', 'items', 'maxItems'})
            self.assertEqual(array['maxItems'], 24)
            self.assertEqual(array['type'], 'array')
            row = array['items']
            self.assertEqual((row['type'], row['minItems'], row['maxItems']), ('array', 2, 2))
            match_ref, category = row['prefixItems']
            self.assertEqual(match_ref, {'type': 'integer'})
            self.assertEqual(category['type'], 'string')
            self.assertCountEqual(category['enum'], ['breaking', 'notable', 'compatibility'])
            doc, start, end, _ = chunks[-1]
            names = [['mqtt', doc, start, end, 'notable']]
            if config is large_config:
                names.append(['zigbee', doc, start, end, 'compatibility'])
            self.assertEqual(findings, names)
        for schema in schemas[1:]:
            self.assertEqual(schemas[0], schema)

    def test_gemini_http_errors_stop_cli_with_only_allowlisted_diagnostics(self):
        sentinel = 'SYNTHETIC_PRIVATE_VALUE'

        def envelope(status, code: int | float = 400, message=sentinel):
            return json.dumps({'error': {'code': code, 'status': status, 'message': message,
                                         'details': [{'reason': sentinel}]}}).encode()

        body = envelope('INVALID_ARGUMENT')
        chunked = f'{len(body):x}\r\n'.encode() + body + b'\r\n0\r\n\r\n'
        cases = [
            (400, envelope('INVALID_ARGUMENT'), 0, ' (INVALID_ARGUMENT)'),
            (400, envelope('FAILED_PRECONDITION'), 0, ' (FAILED_PRECONDITION)'),
            (400, envelope(sentinel), 0, ''),
            (400, envelope(['INVALID_ARGUMENT']), 0, ''),
            (400, envelope('INVALID_ARGUMENT', code=429), 0, ''),
            (400, envelope('INVALID_ARGUMENT', code=400.0), 0, ''),
            (400, envelope('INVALID_ARGUMENT', message=sentinel * 5000), 0, ''),
            (400, envelope('INVALID_ARGUMENT'), 2, ''),
            (400, b'{"error":{"code":400,"status":"INVALID_ARGUMENT","status":"INVALID_ARGUMENT"}}', 0, ''),
            (400, b'<html>' + sentinel.encode() + b'</html>', 0, ''),
            (400, b'\xff', 0, ''),
            (400, chunked, None, ' (INVALID_ARGUMENT)'),
            (400, chunked[:-2], None, ''),
            (403, envelope('INVALID_ARGUMENT', code=403), 0, ''),
            (429, envelope('FAILED_PRECONDITION', code=429), 0, ''),
        ]
        for i, (code, body, extra, suffix) in enumerate(cases):
            framing = 'Transfer-Encoding: chunked' if extra is None else f'Content-Length: {len(body) + extra}'
            response = http_response(f'{framing}\r\nX-Private: {sentinel}'.encode(), body, f'{code} {sentinel}'.encode())
            # Exercise the same stdlib HTTPError wrapping used by the real opener.
            def reject(request, **_):
                urllib.request.HTTPDefaultErrorHandler().http_error_default(
                    request, response, code, sentinel, response.headers)

            stdout, stderr = io.StringIO(), io.StringIO()
            with self.subTest(case=i), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / 'packet'
                env = {'GITHUB_REPOSITORY': self.review.REPO, 'GITHUB_REF': 'refs/heads/main',
                       'GITHUB_SHA': self.sha, 'GH_TOKEN': sentinel, 'GEMINI_API_KEY': sentinel,
                       'GITHUB_OUTPUT': str(output)}
                github = Mock(side_effect=self.github)
                with (patch.dict(os.environ, env, clear=True),
                      patch.object(self.review, 'github', return_value=github),
                      patch.object(self.review, 'inventory', return_value=self.config),
                      patch.object(self.review, 'raw_text', side_effect=[self.notes, self.changelog]),
                      patch.object(self.review.OPENER, 'open', side_effect=reject) as opener,
                      patch.object(sys, 'argv', ['review', 'analyse']),
                      patch.object(sys, 'stdout', stdout), patch.object(sys, 'stderr', stderr)):
                    self.assertEqual(self.review.main(), 1)
                self.assertFalse(output.exists())
                opener.assert_called_once()
                self.assertTrue(response.closed)
                self.assertTrue(all(not call.kwargs for call in github.call_args_list))
                self.assertEqual(stdout.getvalue(), '')
                self.assertEqual(stderr.getvalue(), f'Release review stopped: Gemini: HTTP {code}{suffix}\n')

    def test_invalid_findings_report_only_row_and_reason(self):
        chunks = [('notes', 1, 1, 'MQTT update')]
        cases = [
            ({'match_ref': 'PRIVATE'}, 'expected a two-item array'),
            ([1], 'expected a two-item array'),
            ([1, 1, 'breaking'], 'expected a two-item array'),
            ([None, 'breaking'], 'match reference must be an integer'),
            ([[1], 'breaking'], 'match reference must be an integer'),
            (['MQTT', 'breaking'], 'match reference must be an integer'),
            (['PRIVATE', 'breaking'], 'match reference must be an integer'),
            (['1', 'breaking'], 'match reference must be an integer'),
            ([True, 'breaking'], 'match reference must be an integer'),
            ([1.0, 'breaking'], 'match reference must be an integer'),
            ([0, 'breaking'], 'match reference is out of range'),
            ([2, 'breaking'], 'match reference is out of range'),
            ([1, None], 'category must be a string'),
            ([1, 'PRIVATE'], 'category is not allowed'),
        ]
        for invalid, reason in cases:
            with self.subTest(reason=reason, invalid=invalid):
                envelope = self.response(json.dumps({'findings': [invalid]}))
                with self.assertRaises(self.review.Closed) as exc:
                    self.review.model_findings(Mock(return_value=envelope), self.config, chunks)
                self.assertEqual(str(exc.exception), f'Gemini finding 1 violated the evidence allowlist: {reason}')

    def test_mixed_findings_stop_analysis_without_packet_or_private_logs(self):
        sentinel = 'SYNTHETIC_PRIVATE_VALUE'
        config = ['mqtt', *(f'synthetic_{n:02}' for n in range(56)), 'zigbee']
        chunks = [('changes', n, n, 'MQTT update') for n in range(1, 204)]
        row_error = 'Gemini finding 2 violated the evidence allowlist: '
        cases = [
            *[([value, 'notable'], row_error + 'match reference must be an integer')
              for value in ('zigbee', 'zha', 'ZIGBEE', '203', sentinel, True, 203.0)],
            *[([value, 'notable'], row_error + 'match reference is out of range') for value in (-1, 0, 204)],
            ([1, sentinel], row_error + 'category is not allowed'),
            ([58, 203, 'notable'], row_error + 'expected a two-item array'),
            ([2, 'notable'], 'Gemini returned duplicate evidence matches'),
        ]
        for ordinal, (invalid, reason) in enumerate(cases):
            with self.subTest(case=ordinal), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / 'packet'
                env = {'GITHUB_REPOSITORY': self.review.REPO, 'GITHUB_REF': 'refs/heads/main', 'GITHUB_SHA': self.sha,
                       'GH_TOKEN': sentinel, 'GEMINI_API_KEY': sentinel, 'GITHUB_OUTPUT': str(output)}
                envelope = self.response(json.dumps({'findings': [[2, 'breaking'], invalid]}))
                response = fixed_length(json.dumps(envelope).encode())
                github = Mock(side_effect=self.github)
                stdout, stderr = io.StringIO(), io.StringIO()
                with (patch.dict(os.environ, env, clear=True), patch.object(self.review, 'github', return_value=github),
                      patch.object(self.review, 'inventory', return_value=config),
                      patch.object(self.review, 'evidence', return_value=(self.site, 2, chunks)),
                      patch.object(self.review.OPENER, 'open', return_value=response) as opener,
                      patch.object(sys, 'argv', ['review', 'analyse']), patch.object(sys, 'stdout', stdout),
                      patch.object(sys, 'stderr', stderr)):
                    self.assertEqual(self.review.main(), 1)
                self.assertFalse(output.exists())
                opener.assert_called_once()
                self.assertTrue(all(not call.kwargs for call in github.call_args_list))
                self.assertEqual(stdout.getvalue(), '')
                self.assertEqual(stderr.getvalue(), f'Release review stopped: {reason}\n')

    def test_no_unvalidated_model_content_crosses_to_writer(self):
        for response in [self.response(reason='MAX_TOKENS'), self.response('{"findings":[],"text":"@all"}'),
                         self.response('{"findings":[["@user","breaking"]]}'),
                         self.response('{"findings":[[1000,"breaking"]]}'),
                         self.response('{"findings":[[1,"leak"]]}'),
                         self.response('{"findings":[[true,"breaking"]]}'),
                         self.response('{"findings":[],"findings":[]}'),
                         self.response('{"findings":[[1,"notable"],[1,"breaking"]]}')]:
            with self.subTest(response=response), self.assertRaises(self.review.Closed):
                self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                    Mock(return_value=response), self.sha, '', self.config)

    def test_analyse_enforces_findings_cap_even_if_provider_ignores_schema(self):
        sentinel = 'SYNTHETIC_PRIVATE_VALUE'
        config = ['mqtt', *(f'synthetic_{n:02}' for n in range(57))]
        chunks = [('notes', n, n, 'MQTT update ' + sentinel) for n in range(1, 204)]
        rows = [[n, 'notable'] for n in range(1, 36)]
        overflow = 'Gemini returned more than 24 findings'
        shape = 'Gemini response must be an object containing only a findings array'
        cases = [
            ('exact cap', {'findings': rows[:24]}, None),
            ('one over', {'findings': rows[:25]}, overflow),
            ('observed overflow size', {'findings': rows}, overflow),
            ('overflow with untrusted tail', {'findings': rows[:-1] + [sentinel]}, overflow),
            ('not an object', [sentinel], shape),
            ('missing findings', {}, shape),
            ('extra key', {'findings': [], sentinel: True}, shape),
            ('not an array', {'findings': sentinel}, shape),
        ]
        for case, data, error in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / 'outputs'
                env = {'GITHUB_REPOSITORY': self.review.REPO, 'GITHUB_REF': 'refs/heads/main',
                       'GITHUB_SHA': self.sha, 'GH_TOKEN': sentinel, 'GEMINI_API_KEY': sentinel,
                       'GITHUB_OUTPUT': str(output)}
                github = Mock(side_effect=self.github)
                envelope = json.dumps(self.response(json.dumps(data))).encode()
                stdout, stderr = io.StringIO(), io.StringIO()
                with (patch.dict(os.environ, env, clear=True),
                      patch.object(self.review, 'github', return_value=github),
                      patch.object(self.review, 'inventory', return_value=config),
                      patch.object(self.review, 'evidence', return_value=(self.site, 2, chunks)),
                      patch.object(self.review.OPENER, 'open', return_value=fixed_length(envelope)) as opener,
                      patch.object(sys, 'argv', ['review', 'analyse']),
                      patch.object(sys, 'stdout', stdout), patch.object(sys, 'stderr', stderr)):
                    self.assertEqual(self.review.main(), 1 if error else 0)
                opener.assert_called_once()
                self.assertTrue(all(not call.kwargs for call in github.call_args_list))
                if error:
                    self.assertFalse(output.exists())
                    self.assertEqual(stdout.getvalue(), '')
                    self.assertEqual(stderr.getvalue(), f'Release review stopped: {error}\n')
                else:
                    self.assertEqual(stderr.getvalue(), '')
                    packet = output.read_text()
                    self.assertNotIn(sentinel, packet + stdout.getvalue())
                    self.assertEqual(json.loads(packet.removeprefix('packet='))['findings'],
                                     [['mqtt', 'notes', n, n, 'notable'] for n in range(1, 25)])

    def test_model_cannot_invent_a_match_even_with_a_schema_valid_integer(self):
        chunks = [('notes', 1, 1, 'MQTT update'), ('notes', 5, 5, 'Unavailable openidish update')]
        envelope = self.response('{"findings":[[2,"notable"]]}')
        with (patch.object(self.review.OPENER, 'open', return_value=fixed_length(json.dumps(envelope).encode())),
              self.assertRaisesRegex(self.review.Closed, 'match reference is out of range')):
            self.review.model_findings(self.review.gemini('synthetic-key'), self.config, chunks)

    def test_writer_rejects_tampering_before_issue_api(self):
        packet = self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                     Mock(return_value=self.response()), self.sha, '', self.config)
        for data in [{**packet, 'site': 'https://evil.example'}, {**packet, 'config': self.site},
                     {**packet, 'findings': [['mqtt', 'notes', 4, 5, '@everyone']]},
                     {**packet, 'raw': '@everyone'}]:
            gh = Mock()
            with self.assertRaises(self.review.Closed):
                self.review.publish(gh, data, self.sha, self.config)
            gh.assert_not_called()

    def test_closed_issue_on_second_page_prevents_model_and_write(self):
        issue = {'number': 12, 'state': 'closed', 'body': self.review.marker(self.tag),
                 'user': {'id': 41898282}}
        gh = Mock(side_effect=lambda p: ([{}] * 100 if p.endswith('&page=1') else [issue])
                  if '/issues?' in p else self.github(p))
        model = Mock()
        self.assertIsNone(self.review.analyse(gh, Mock(), model, self.sha, '', self.config))
        model.assert_not_called()
        packet = self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                     Mock(return_value=self.response()), self.sha, '', self.config)
        self.assertEqual(self.review.publish(gh, packet, self.sha, self.config), 12)
        self.assertTrue(all(not call.kwargs for call in gh.call_args_list))

    def test_marker_with_unknown_author_or_issue_identity_aborts_writer(self):
        exact_marker = {'number': 12, 'state': 'closed', 'body': self.review.marker(self.tag)}
        packet = self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                     Mock(return_value=self.response()), self.sha, '', self.config)
        for row in [exact_marker, {**exact_marker, 'user': None}, {**exact_marker, 'user': {'id': '1'}},
                    {**exact_marker, 'user': {'id': 0}},
                    {**exact_marker, 'user': {'id': self.review.BOT}, 'number': None}]:
            with self.subTest(row=row):
                api = Mock(return_value=[row])
                with self.assertRaisesRegex(self.review.Closed, 'matching issue marker'):
                    self.review.publish(api, packet, self.sha, self.config)
                api.assert_called_once_with(f'/repos/{self.review.REPO}/issues?state=all&per_page=100&page=1')

    def test_affirmatively_non_bot_marker_does_not_block_publishing(self):
        packet = self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                     Mock(return_value=self.response()), self.sha, '', self.config)
        title, body = self.review.render(packet, self.sha, self.config)
        impostor = {'number': 12, 'state': 'closed', 'body': self.review.marker(self.tag), 'user': {'id': 42}}
        api = Mock(side_effect=[[impostor], {'number': 13},
                               {'number': 13, 'title': title, 'body': body, 'user': {'id': self.review.BOT}}])
        self.assertEqual(self.review.publish(api, packet, self.sha, self.config), 13)
        self.assertIn('payload', api.call_args_list[1].kwargs)

    def test_no_eligible_pairs_still_requires_a_valid_explicit_empty_response(self):
        chunks = [('notes', 1, 1, 'Unrelated update')]
        empty = Mock(return_value=self.response('{"findings":[]}'))
        self.assertEqual(self.review.model_findings(empty, self.config, chunks), [])
        empty.assert_called_once()
        invalid = Mock(return_value=self.response())
        with self.assertRaisesRegex(self.review.Closed, 'match reference is out of range'):
            self.review.model_findings(invalid, self.config, chunks)
        invalid.assert_called_once()

    def test_both_cli_modes_pass_validated_packet_without_crossing_tokens(self):
        issue_api = Mock(side_effect=[[], {'number': 42}, {}])
        common = {'GITHUB_REPOSITORY': self.review.REPO, 'GITHUB_REF': 'refs/heads/main', 'GITHUB_SHA': self.sha}
        with tempfile.TemporaryDirectory() as tmp, patch.object(self.review, 'inventory', return_value=self.config):
            output = Path(tmp) / 'outputs'
            analysis_env = {**common, 'GH_TOKEN': 'reader', 'GEMINI_API_KEY': 'gemini-test-key',
                            'GITHUB_OUTPUT': str(output)}
            with (patch.dict(os.environ, analysis_env, clear=True), patch.object(sys, 'argv', ['tool', 'analyse']),
                  patch.object(self.review, 'github', return_value=self.github) as gh,
                  patch.object(self.review, 'raw_text', side_effect=[self.notes, self.changelog]),
                  patch.object(self.review, 'wire', return_value=self.response()) as wire,
                  patch.object(sys, 'stdout', io.StringIO())):
                self.assertEqual(self.review.main(), 0)
                gh.assert_called_once_with('reader')
                wire.assert_called_once()
                self.assertEqual(wire.call_args.args[1:3], ('Gemini', {'x-goog-api-key': 'gemini-test-key'}))
            output_text = output.read_text()
            for value in ('reader', 'gemini-test-key', 'Check MQTT.'):
                self.assertNotIn(value, output_text)
            self.assertTrue(output_text.startswith('packet='))
            packet = output_text.removeprefix('packet=').strip()
            title, body = self.review.render(json.loads(packet), self.sha, self.config)
            issue_api.side_effect = [[], {'number': 42}, {'number': 42, 'title': title, 'body': body,
                                                         'user': {'id': 41898282}}]
            with (patch.dict(os.environ, {**common, 'GH_TOKEN': 'writer', 'REVIEW_PACKET': packet}, clear=True),
                  patch.object(sys, 'argv', ['tool', 'publish']),
                  patch.object(self.review, 'github', return_value=issue_api) as gh,
                  patch.object(self.review, 'gemini') as model, patch.object(sys, 'stdout', io.StringIO())):
                self.assertEqual(self.review.main(), 0)
                gh.assert_called_once_with('writer')
                model.assert_not_called()

    def test_writer_posts_once_then_reads_back_exact_issue(self):
        packet = self.review.analyse(self.github, Mock(side_effect=[self.notes, self.changelog]),
                                     Mock(return_value=self.response()), self.sha, '', self.config)
        title, body = self.review.render(packet, self.sha, self.config)
        issue = {'number': 7, 'body': body, 'title': title, 'user': {'id': 41898282}}
        gh = Mock(side_effect=[[], {'number': 7}, issue])
        self.assertEqual(self.review.publish(gh, packet, self.sha, self.config), 7)
        self.assertEqual(gh.call_args_list[1].kwargs['payload'], {'title': title, 'body': body})
        self.assertTrue(gh.call_args.args[0].endswith('/issues/7'))
        with self.assertRaises(self.review.Closed):
            self.review.publish(Mock(side_effect=[[], {'number': 7}, {**issue, 'title': 'Wrong'}]),
                                packet, self.sha, self.config)

    def test_missing_or_blank_key_refuses_before_model_request(self):
        for key in ('', ' \t'):
            with self.subTest(key=key), patch.object(self.review, 'wire') as wire:
                with self.assertRaisesRegex(self.review.Closed, r'^GEMINI_API_KEY is missing$'):
                    self.review.gemini(key)
                wire.assert_not_called()

    def test_http_429_is_sanitized_and_not_retried(self):
        error = urllib.error.HTTPError('https://example.invalid', 429, 'private-marker', Message(), io.BytesIO(b'secret'))
        with patch.object(self.review.OPENER, 'open', side_effect=error) as opener:
            with self.assertRaisesRegex(self.review.Closed, r'^Gemini: HTTP 429$'):
                self.review.gemini('mock-key')({})
        opener.assert_called_once()
        request = opener.call_args.args[0]
        self.assertNotIn('mock-key', request.full_url)
        self.assertEqual(request.get_header('X-goog-api-key'), 'mock-key')
        self.assertNotIn('Authorization', request.headers)

    def test_redirect_handler_does_not_forward_credentials(self):
        self.assertIsNone(self.review.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://other.invalid'))

    def test_ci_verifies_exact_commit_and_dated_stable_job(self):
        run = {'id': 55, 'head_sha': self.sha, 'event': 'push', 'status': 'completed', 'run_attempt': 2}
        job = {'id': 99, 'head_sha': self.sha, 'run_id': 55, 'status': 'completed',
               'name': self.review.STABLE_JOB, 'conclusion': 'success', 'completed_at': '2026-12-05T01:37:31Z'}
        gh = Mock(side_effect=[{'workflow_runs': [{**run, 'head_sha': self.site}, run]}, {'jobs': [job]}])
        self.assertEqual(self.review.ci_evidence(gh, self.sha), [55, 99, '2026-12-05T01:37:31Z'])
        gh = Mock(side_effect=[{'workflow_runs': [run]}, {'jobs': [{**job, 'completed_at': None}]}])
        self.assertIsNone(self.review.ci_evidence(gh, self.sha))

    def test_git_runs_without_path_lookup(self):
        with patch.dict(os.environ, {'PATH': os.devnull}):
            self.assertTrue(self.review.git('--version').startswith('git version '))

    def test_inventory_uses_names_not_raw_values_or_arbitrary_stems(self):
        files = {'configuration.yaml': 'mqtt:\n  password: secret-marker\n',
                 '.github/ci/external-integrations.json': '{"integrations":[{"domain":"openid","repository":"cavefire/hass-openid"}]}'}
        with patch.object(self.review, 'git', side_effect=lambda *args: (
                'packages/integrations/sonoff.yaml\0packages/integrations/private_marker.yaml\0'
                if args[0] == 'ls-tree' else files[args[-1].split(':', 1)[1]])):
            self.assertEqual(self.review.inventory(self.sha), ['mqtt', 'openid', 'sonoff'])
        files['.github/ci/external-integrations.json'] = '{"integrations":[{"domain":"secret_marker","repository":"a/b"}]}'
        with patch.object(self.review, 'git', side_effect=lambda *args: (
                'packages/integrations/sonoff.yaml\0' if args[0] == 'ls-tree' else files[args[-1].split(':', 1)[1]])):
            with self.assertRaises(self.review.Closed):
                self.review.inventory(self.sha)

    def test_workflow_wires_separate_token_permissions_and_main_only(self):
        workflow = (Path(__file__).resolve().parents[1] / 'workflows/ha-release-review.yml').read_text()
        analysis, writer = workflow.split('\n  publish:\n')
        self.assertIn('schedule:', analysis)
        self.assertIn('workflow_dispatch:', analysis)
        self.assertIn("github.ref == 'refs/heads/main'", analysis)
        self.assertIn('issues: read', analysis)
        self.assertNotIn('issues: write', analysis)
        self.assertIn('issues: write', writer)
        self.assertIn('needs: analyse', writer)
        self.assertNotIn('GEMINI_API_KEY', writer)
        self.assertNotIn('deployment', workflow.lower())
