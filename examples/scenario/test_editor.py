"""Headless model acceptance for the source-only scenario editor."""
import json
from pathlib import Path
import tempfile
import unittest

from iot_fixturekit import FixtureError
from examples.scenario.editor import Editor, make_step
from examples.scenario.offline_regression import run_manifest


class EditorTests(unittest.TestCase):
    def test_author_reorder_update_and_run(self):
        editor = Editor('switch')
        editor.change(None, make_step('switch', '200', '1', 'on', '', '1000'))
        editor.change(None, make_step('switch', '503', '', 'unavailable', '', '2000'))
        self.assertEqual(editor.move(1, -1), 0)
        self.assertEqual(editor.document()['steps'][0]['response']['status'], 503)
        self.assertEqual(editor.run()['virtual_elapsed_ms'], 3000)
        editor.change(1, make_step('switch', '200', '1', 'off', '', '1000'))
        self.assertEqual(editor.run()['status'], 'fail')
        editor.remove(1)
        self.assertEqual(editor.run()['observations'], 1)

    def test_save_roundtrip_and_no_overwrite(self):
        editor = Editor()
        editor.change(None, make_step('climate', '200', '20', 'available', '20', ''))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'scenario.json'
            editor.save(path)
            before = path.read_bytes()
            self.assertEqual(run_manifest(path), editor.run())
            other = Editor('switch')
            other.replace(json.loads(before))
            self.assertEqual(other.document(), editor.document())
            with self.assertRaises(FileExistsError):
                editor.save(path)
            self.assertEqual(path.read_bytes(), before)

    def test_invalid_edit_is_transactional(self):
        editor = Editor()
        step = make_step('climate', '503', '', 'unavailable', '', '120000')
        for _ in range(5):
            editor.change(None, step)
        before = editor.document()
        with self.assertRaises(FixtureError):
            editor.change(None, step)
        self.assertEqual(editor.document(), before)
        before['steps'].clear()
        self.assertEqual(len(editor.steps), 5)
        with self.assertRaises(FixtureError):
            editor.replace({'schema_version': 1, 'steps': []})
        self.assertEqual(len(editor.steps), 5)

    def test_invalid_numeric_fields_and_type_drift(self):
        for value in ('true', 'null', 'NaN', '101'):
            with self.assertRaises((FixtureError, ValueError)):
                make_step('climate', '200', value, 'available', '20', '')
        editor = Editor()
        editor.change(None, make_step('climate', '200', '20', 'available', '20.0', ''))
        self.assertEqual(editor.run()['differences'], {'type_changes': 1})

    def test_empty_editor_cannot_save_or_pass(self):
        editor = Editor()
        self.assertEqual(editor.run()['status'], 'error')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'empty.json'
            with self.assertRaises(FixtureError):
                editor.save(path)
            self.assertFalse(path.exists())
