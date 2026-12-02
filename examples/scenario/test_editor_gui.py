"""Explicit graphical-session smoke test; not headless model acceptance."""
import unittest

from examples.scenario.editor import build_window


class EditorGuiTests(unittest.TestCase):
    def test_unapplied_fields_cannot_produce_a_stale_pass_or_save(self):
        import tkinter as tk
        from tkinter import ttk

        class Dialogs:
            def asksaveasfilename(self, *args, **kwargs):
                raise AssertionError('save dialog opened on unapplied fields')

        class Messages:
            def __init__(self):
                self.errors = []

            def showerror(self, *args, **kwargs):
                self.errors.append(args)

            def askyesno(self, *args, **kwargs):
                return False

        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        messages = Messages()
        build_window(root, tk, ttk, Dialogs(), messages)
        root.update()

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        buttons = {w.cget('text'): w for w in descendants(root) if isinstance(w, ttk.Button)}
        entries = [w for w in descendants(root) if isinstance(w, ttk.Entry)
                   and not isinstance(w, ttk.Combobox)]
        report = next(w for w in descendants(root) if isinstance(w, tk.Text))
        tree = next(w for w in descendants(root) if isinstance(w, ttk.Treeview))

        def click(label):
            buttons[label].invoke()
            root.update()

        def change(widget, value):
            widget.delete(0, 'end')
            widget.insert(0, value)
            root.update()

        click('Add')
        click('Add')
        click('Run')
        self.assertIn('"status": "pass"', report.get('1.0', 'end'))
        change(entries[1], '99')
        click('Run')
        self.assertNotIn('"status": "pass"', report.get('1.0', 'end'))
        self.assertEqual(len(messages.errors), 1)
        click('Save new…')
        self.assertEqual(len(messages.errors), 2)
        tree.selection_set('0')
        root.update()
        self.assertEqual(tree.selection(), ('1',))
        self.assertEqual(entries[1].get(), '99')
        click('Update')
        click('Run')
        self.assertIn('"status": "fail"', report.get('1.0', 'end'))
        change(entries[1], '20')
        click('Reset fields')
        self.assertEqual(entries[1].get(), '99')
        click('Run')
        self.assertIn('"status": "fail"', report.get('1.0', 'end'))

    def test_close_protects_applied_unsaved_steps_and_failed_save(self):
        from pathlib import Path
        import tempfile
        import tkinter as tk
        from tkinter import ttk
        from unittest.mock import Mock, patch

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'scenario.json'
            dialogs = Mock()
            dialogs.asksaveasfilename.return_value = str(path)
            dialogs.askopenfilename.return_value = str(path)
            messages = Mock()
            messages.askyesno.return_value = False
            root = tk.Tk()
            root.withdraw()
            self.addCleanup(root.destroy)
            model = build_window(root, tk, ttk, dialogs, messages)
            root.update()

            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)

            buttons = {w.cget('text'): w for w in descendants(root) if isinstance(w, ttk.Button)}
            def click(label):
                buttons[label].invoke()
                root.update()

            def attempt_close(expect_destroy):
                messages.askyesno.reset_mock()
                with patch.object(root, 'destroy') as destroy:
                    root.tk.call(root.protocol('WM_DELETE_WINDOW'))
                    self.assertEqual(destroy.called, expect_destroy)
                    self.assertEqual(messages.askyesno.called, not expect_destroy)

            attempt_close(True)
            click('Add')
            attempt_close(False)
            self.assertEqual(len(model.steps), 1)
            click('Save new…')
            self.assertTrue(path.exists())
            attempt_close(True)
            click('Add')
            click('Save new…')  # existing filename must not mark the document saved
            messages.showerror.assert_called()
            attempt_close(False)
            click('New')
            self.assertEqual(len(model.steps), 2)
            click('Open…')
            self.assertEqual(len(model.steps), 2)
            messages.askyesno.return_value = True
            click('Open…')
            self.assertEqual(len(model.steps), 1)
            messages.askyesno.return_value = False
            attempt_close(True)
            click('Remove')
            self.assertEqual(len(model.steps), 0)
            attempt_close(False)
