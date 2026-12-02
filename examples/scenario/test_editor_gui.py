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
