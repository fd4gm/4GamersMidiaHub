import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from midiahub.names import classify, proposed
from midiahub.files import plan, execute, rollback, scan, media_path
from midiahub.storage import ProjectStore
from midiahub.settings import Settings, COMMAND
from midiahub.prompts import prepare


class CoreTests(unittest.TestCase):
    def test_custom_variables_in_prompt_and_output_path(self):
        settings = Settings(self.root / 'settings.json')
        settings.data['variables'] = {'biblioteca': str(self.root / 'library'), 'exports_gerais': str(self.root / 'exports')}
        settings.data['templates']['Motion'] = '{biblioteca}\n{pasta_saida}\n{projeto}'
        self.state['destinations']['Motion'] = '{exports_gerais}/Motion'
        media = self.root / 'render.mp4'
        media.write_bytes(b'media')
        run = prepare(self.root, self.state, settings.data, 'Motion', [str(media)])
        self.assertIn(str(self.root / 'library'), run['prompt'])
        self.assertTrue((self.root / run['output']).is_relative_to(self.root / 'exports/Motion'))
        settings.data['templates']['Motion'] = '{missing_variable}'
        before = set((self.root / 'exports/Motion').iterdir())
        with self.assertRaises(ValueError):
            prepare(self.root, self.state, settings.data, 'Motion', [str(media)])
        self.assertEqual(before, set((self.root / 'exports/Motion').iterdir()))

    def test_variable_names_cannot_override_runtime_values(self):
        from midiahub.prompt_variables import validate_variables
        for variables in ({'projeto': 'override'}, {'nome com espaço': 'path'}, {'ok': ''}):
            with self.subTest(variables=variables), self.assertRaises(ValueError):
                validate_variables(variables)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / '26-11-25_Ads'
        (self.root / 'Midia').mkdir(parents=True)
        self.store = ProjectStore(self.root)
        self.state = self.store.load()

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def media(self, name, content=b'fake-media'):
        (self.root / 'Midia' / name).write_bytes(content)
        item = classify(str(Path('Midia') / name))
        item['take'] = 1
        return item

    def test_names_unicode_and_idempotence(self):
        item = self.media('Nova Gravação_543-final.m4a')
        name = proposed(item)
        self.assertEqual(name, 'Take1_AudioMicrofone-Geral_Nova Gravação_543-final.m4a')
        self.assertEqual(proposed(classify(name)), name)
        self.assertEqual(classify(name)['original'], item['original'])
        video = self.media('MVI_2911.MP4')
        video['camera_focus'] = 'Rodrigo'
        self.assertEqual(proposed(video), 'Take1_CameraCanonEosR3-Rodrigo_AudioCamera-Geral_MVI_2911.MP4')

    def test_missing_original_blocks(self):
        with self.assertRaises(ValueError):
            proposed(classify('Take4_AudioMicrofone-Rodrigo_.m4a'))

    def test_proxy_and_escape(self):
        (self.root / 'Midia' / 'Proxies').mkdir()
        (self.root / 'Midia' / 'Proxies' / 'proxy.mp4').write_bytes(b'x')
        self.assertEqual(scan(self.root, []), [])
        for name in ('Midia/Proxies/proxy.mp4', '../outside.mp4', 'Exports/video.mp4'):
            with self.assertRaises(ValueError):
                media_path(self.root, name)

    def test_case_insensitive_collision(self):
        item = self.media('sample.mp4')
        (self.root / 'Midia' / proposed(item).upper()).write_bytes(b'keep')
        with self.assertRaises(ValueError):
            plan(self.root, [item])
        self.assertEqual((self.root / 'Midia' / 'sample.mp4').read_bytes(), b'fake-media')

    def test_rename_and_undo(self):
        items = [self.media('a.mp4', b'video'), self.media('b.wav', b'audio')]
        ops = plan(self.root, items)
        journal_path = self.store.folder / 'rename.json'
        journal = execute(self.root, ops, journal_path)
        for item, op in zip(items, ops):
            self.assertFalse((self.root / op['source']).exists())
            item['path'] = op['target']
        self.assertEqual(plan(self.root, items), [])
        rollback(self.root, journal, journal_path)
        self.assertEqual((self.root / 'Midia/a.mp4').read_bytes(), b'video')
        self.assertEqual((self.root / 'Midia/b.wav').read_bytes(), b'audio')

    def test_interrupted_rename_recovery(self):
        items = [self.media('a.mp4', b'video'), self.media('b.wav', b'audio')]
        ops = plan(self.root, items)
        journal_path = self.store.folder / 'rename.json'
        from midiahub.files import move_no_replace
        calls = 0
        def interrupted(source, target):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise PermissionError('Simulated lock')
            move_no_replace(source, target)
        with patch('midiahub.files.move_no_replace', interrupted):
            with self.assertRaises(PermissionError):
                execute(self.root, ops, journal_path)
        journal = json.loads(journal_path.read_text(encoding='utf-8'))
        rollback(self.root, journal, journal_path)
        self.assertEqual((self.root / 'Midia/a.mp4').read_bytes(), b'video')
        self.assertEqual((self.root / 'Midia/b.wav').read_bytes(), b'audio')

    def test_crash_before_journal_update(self):
        ops = plan(self.root, [self.media('a.mp4')])
        from midiahub.files import move_no_replace
        def crash(source, target):
            move_no_replace(source, target)
            raise RuntimeError('Crash after move')
        journal_path = self.store.folder / 'rename.json'
        with patch('midiahub.files.move_no_replace', crash):
            with self.assertRaises(RuntimeError):
                execute(self.root, ops, journal_path)
        rollback(self.root, json.loads(journal_path.read_text(encoding='utf-8')), journal_path)
        self.assertTrue((self.root / 'Midia/a.mp4').exists())

    def test_changed_source_blocks(self):
        item = self.media('a.mp4')
        ops = plan(self.root, [item])
        (self.root / item['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            execute(self.root, ops, self.store.folder / 'rename.json')
        self.assertEqual((self.root / item['path']).read_bytes(), b'changed')

    def test_store_lock_and_external_conflict(self):
        self.assertEqual(self.state['profile'], 'Anúncios')
        self.store.save(self.state)
        with self.assertRaises(ValueError):
            ProjectStore(self.root)
        self.store.path.write_text('{}', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.store.save(self.state)

    def test_manifest_filters_and_commands(self):
        included = self.media('a.mp4')
        ignored = self.media('b.wav')
        ignored['ignored'] = True
        unknown = self.media('c.mp4')
        unknown['take'] = None
        self.state['media'] = [included, ignored, unknown]
        settings = Settings(self.root / 'settings.json').data
        run = prepare(self.root, self.state, settings)
        self.assertTrue(run['prompt'].startswith(COMMAND))
        manifest = json.loads((self.root / run['manifest']).read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['files']), 1)
        for kind, command in [('Motion', '/motion-curtos-fellipe'), ('Cortes', '/melhores-cortes-fellipe:melhores-cortes-fellipe')]:
            result = prepare(self.root, self.state, settings, kind, [str(self.root / included['path'])], 'Formato: 9:16')
            self.assertTrue(result['prompt'].startswith(command))
            self.assertIn('9:16', result['prompt'])
            self.assertNotEqual(run['output'], result['output'])
        settings['templates']['Motion'] = ''
        with self.assertRaises(ValueError):
            prepare(self.root, self.state, settings, 'Motion', [str(self.root / included['path'])])

    def test_online_placeholder_does_not_open_content(self):
        from midiahub.files import available
        from types import SimpleNamespace
        with patch.object(Path, 'stat', return_value=SimpleNamespace(st_file_attributes=0x1000)), patch.object(Path, 'open') as opened:
            with self.assertRaises(ValueError):
                available(Path('online.mp4'))
            opened.assert_not_called()

    def test_custom_prompt_and_renamed_builtin_keep_stable_keys(self):
        item = self.media('export.mp4')
        settings = Settings(self.root / 'settings.json')
        settings.data['template_meta']['Motion']['name'] = 'Motion novo nome'
        settings.data['templates']['custom_test'] = '/custom\n{projeto}\n{arquivos_selecionados}\n{pasta_saida}'
        settings.data['template_meta']['custom_test'] = dict(name='Legendas', mode='export', destination='Legendas')
        settings.save()
        loaded = Settings(settings.path).data
        export = str(self.root / item['path'])
        run = prepare(self.root, self.state, loaded, 'custom_test', [export])
        self.assertEqual(run['template_name'], 'Legendas')
        self.assertTrue(run['prompt'].startswith('/custom'))
        self.assertTrue(run['output'].startswith('Legendas'))
        motion = prepare(self.root, self.state, loaded, 'Motion', [export])
        self.assertTrue(motion['prompt'].startswith('/motion-curtos-fellipe'))
        self.assertEqual(motion['template_name'], 'Motion novo nome')


if __name__ == '__main__':
    unittest.main()
