# Studio Desktop P2 — interactive accessibility review

Published P2 remains unchanged. This is an open review procedure, not
a completed acceptance report. Use a disposable local folder and the
bundled synthetic demo only. No real device diagnostics are needed.

## Preconditions

- Verify the published P2 archive digest using its checksum.
- Launch with a working Tk interpreter and an interactive desktop.
- Confirm the window is visible and receives keyboard focus. A Tk
  object or automated callback alone does not establish accessibility.
- Record OS, Python/Tk version, keyboard navigation settings and any
  assistive technology in use. Do not send personal file paths.

## Keyboard-only task

1. Tab and Shift+Tab through both collection fields, Browse controls,
   action buttons and preview. Record skipped or indistinguishable
   controls and whether focus is visible.
2. Activate Create demo workspace with the keyboard. Use the native
   folder dialog to choose a fresh parent folder. Verify that the
   preview explains the intentionally authored failure.
3. Inspect both collections, compare them and read/scroll the preview
   without a pointer. Save a summary to a new filename.
4. Open Snapshot history. Navigate the rows with arrow keys, select a
   verified snapshot and assign each role. Check whether focus returns
   to a useful location and whether the selection is announced.
5. Attempt an operation with a missing selection or existing output.
   Confirm the error is understandable, dismissible and does not
   overwrite any existing data.
6. With an actual screen reader, repeat the task and note control names,
   roles, values, status announcements and any inaccessible preview or
   history contents. Do not infer screen-reader behavior from Tk's
   focus traversal or a browser accessibility tree.

Record pass/fail/not tested for each step and the first reproducible
barrier. Include keyboard sequence and expected/observed behavior.
Report non-sensitive findings on FixtureKit issue #2.

## Checkpoint 310 observation

Remote Windows Python 3.12.10 / Tk 8.6.15 constructed widgets, but
the test window reported winfo_viewable=0 and winfo_ismapped=0.
Traversal returned only the root/toplevel, so no valid keyboard
acceptance can be inferred. The macOS system Tk 8.5 probe did not
return and was stopped. Actual interactive desktop and screen-reader
review remain open. Do not modify or republish P2 on this evidence.
