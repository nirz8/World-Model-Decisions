import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from wmd.comparison_execution import expected_branches, validate_trace


class ComparisonExecution(unittest.TestCase):
    def rows(self, count, success):
        return [{'actual_action': [0.] * 11 + [-1.], 'episode_action_index': i + 1,
                 'step': i + 11, 'sim_time': .55 + i / 20, 'success': success and i == count - 1}
                for i in range(count)]

    def test_unknown_is_not_failure_and_success_stops_immediately(self):
        branch = {'actions': 5, 'valid_start': True, 'completed': True, 'success': True}
        self.assertTrue(validate_trace(self.rows(5, True), branch)['known_outcome'])
        with self.assertRaises(ValueError):
            validate_trace(self.rows(5, False), {**branch, 'success': False})
        self.assertTrue(validate_trace(self.rows(500, False), {**branch, 'actions': 500, 'success': False})['known_outcome'])
        invalid = {'actions': 0, 'valid_start': False, 'completed': False, 'success': None}
        self.assertFalse(validate_trace([], invalid)['known_outcome'])
        with self.assertRaises(ValueError):
            validate_trace([], {**invalid, 'success': False})

    def test_bad_action_timing_and_early_success_cannot_pass_audit(self):
        branch = {'actions': 5, 'valid_start': True, 'completed': True, 'success': True}
        for mutation in ('action', 'time', 'success', 'index'):
            rows = self.rows(5, True)
            if mutation == 'action':
                rows[0]['actual_action'][-1] = 0.
            elif mutation == 'time':
                rows[1]['sim_time'] += .1
            elif mutation == 'success':
                rows[1]['success'] = True
            else:
                rows[2]['step'] += 1
            with self.assertRaises(ValueError):
                validate_trace(rows, branch)

    def test_fixed_panel_has_exactly_78_slots_including_technical_checks(self):
        protocol = {'environment_seeds': list(range(198, 206)), 'candidate_seeds': [195, 196, 197],
                    'continuation_seeds': [195, 196, 197], 'technical_duplicate_origins': [198, 199],
                    'technical_duplicate_seed': 195}
        blocks = [expected_branches(protocol, b) for b in range(4)]
        self.assertEqual([len(b) for b in blocks], [24, 18, 18, 18])
        self.assertEqual(len(set.union(*blocks)), 78)
        self.assertEqual(sum(not address[-1] for b in blocks for address in b), 72)

    def test_export_extraction_rejects_traversal_and_never_overwrites(self):
        from scripts.watch_comparison_outputs import extract
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('../private', '/private', 'other-run/result.json'):
                archive = root / 'bad.tar'
                with tarfile.open(archive, 'w') as tar:
                    item = tarfile.TarInfo(name)
                    item.size = 1
                    tar.addfile(item, io.BytesIO(b'x'))
                with self.assertRaises(ValueError):
                    extract(archive, root / 'out', 'b0-01')
            archive = root / 'good.tar'
            with tarfile.open(archive, 'w') as tar:
                item = tarfile.TarInfo('b0-01/run.json')
                item.size = 2
                tar.addfile(item, io.BytesIO(b'{}'))
            extract(archive, root / 'out', 'b0-01')
            with self.assertRaises(ValueError):
                extract(archive, root / 'out', 'b0-01')

    def test_terminal_audit_keeps_invalid_unknown_slots_and_rejects_missing_jobs(self):
        from wmd.comparison_execution import audit_block
        from wmd.comparison import admit_start
        from wmd.core import digest
        from wmd.assets import sha256_file
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            protocol = json.loads(Path('configs/comparison-bank-2026-11-05.json').read_text())
            def write(path, value):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            config = root / 'configs/comparison-bank-2026-11-05.json'
            write(config, protocol)
            run = root / 'outputs/comparison_bank_2026-11-05/b0-01'
            artifacts = root / 'outputs/dgx_limits_2026-11-04'
            private, physics = {'controller': 1}, {'qpos': [0.]}
            images = {'max_abs': 0, 'changed_channels': 0, 'proprio_exact': True, 'views_distinct': True}
            def job(name):
                write(root / 'outputs/jobs' / name / 'result.json', {'state': 'succeeded'})
            def manifest(path, kind, **extra):
                path.mkdir(parents=True, exist_ok=True)
                file = 'candidate.npz' if kind == 'candidate' else 'observation.npz'
                # Identity-only unit fixture; array shape checks belong to the isolated worker.
                (path / file).write_bytes(b'unit-fixture')
                m = {'schema_version': f'wmd.{kind}.v1', 'file': file, 'sha256': sha256_file(path / file), 'bytes': 12, **extra}
                m['digest'] = digest(m)
                write(path / 'manifest.json', m)
                return m
            records, branches = {}, []
            for origin in (198, 199):
                name = f'anchor{origin}'
                anchor = manifest(run / 'observations' / name, 'observation', provenance={'seed': origin})
                ajob = f'anchor{origin}'
                job(ajob)
                write(artifacts / ajob / 'initial-private-state.json', private)
                write(artifacts / ajob / 'initial-physics.json', physics)
                proposals = {}
                for c in protocol['candidate_seeds']:
                    cname = f'e{origin}-c{c}'
                    m = manifest(run / 'candidates' / cname, 'candidate', seed=c, input_digest=anchor['digest'])
                    proposals[str(c)] = {'candidate': cname, 'manifest': m}
                records[str(origin)] = {'anchor': {'observation': name, 'initial_success': False},
                                        'anchor_job': ajob, 'proposals': proposals,
                                        'sensitivity_proposals': dict(proposals), 'sensitivity_input': name}
                for repeat in range(4):
                    stream = [195, 196, 197, 195][repeat]
                    job(f'cb-b0-01-e{origin}-r{repeat}-model')
                    for c in protocol['candidate_seeds']:
                        sname = f'e{origin}-c{c}-r{repeat}'
                        sjob = f'cb-b0-01-{sname}-sim'
                        job(sjob)
                        m = manifest(run / 'observations' / sname, 'observation', provenance={'seed': origin})
                        valid = not (origin == 198 and repeat == 0 and c == 195)
                        current = private if valid else {'controller': 2}
                        check = admit_start(private, physics, current, physics, images, protocol)
                        write(artifacts / sjob / 'initial-private-state.json', current)
                        write(artifacts / sjob / 'initial-physics.json', physics)
                        write(run / f'e{origin}-r{repeat}/sim-replies' / sname / 'ready.json',
                              {'image_comparison': images, 'initial_success': False, 'observation_manifest': m})
                        row = {'origin': origin, 'candidate_seed': c, 'continuation_seed': stream,
                               'technical_duplicate': repeat == 3, 'repeat': repeat, 'sim_job': sjob,
                               'initial_observation': sname, 'initial_check': check, 'valid_start': valid,
                               'actions': 1 if valid else 0, 'completed': valid, 'success': True if valid else None,
                               'nominal32_image_available': False}
                        write(artifacts / sjob / 'episode.json', {'actions_executed': row['actions'], 'success': row['success']})
                        steps = self.rows(row['actions'], valid)
                        (artifacts / sjob / 'steps.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in steps))
                        branches.append(row)
            job('coordinator')
            write(run / 'run.json', {'protocol_sha256': sha256_file(config), 'protocol': protocol, 'block': 0})
            write(run / 'result.json', {'status': 'completed', 'block': 0, 'branches': branches, 'origins': records})
            summary, _, _, _ = audit_block(root, 'b0-01', 0, 'coordinator')
            self.assertEqual(summary['worker_jobs_checked'], 34)
            self.assertEqual(summary['invalid_or_unknown_retained'], 1)
            self.assertEqual(summary['successful'], 23)
            (root / 'outputs/jobs/cb-b0-01-e199-r3-model/result.json').unlink()
            with self.assertRaises(FileNotFoundError):
                audit_block(root, 'b0-01', 0, 'coordinator')


if __name__ == '__main__':
    unittest.main()
