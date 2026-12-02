"""Regression coverage for the fixed direct tool pin gate."""
import unittest

from check_tool_lock_inputs import check, check_file, NAMES


class ToolLockTests(unittest.TestCase):
    def test_current_inputs(self):
        for name in NAMES:
            check_file(name)

    def test_drift_and_conditional_pin_rejected(self):
        for lock in ("uv==0.1 \\\n", "uv==0.2 ; sys_platform == 'linux' \\\n", ""):
            with self.assertRaises(ValueError):
                check("uv==0.2\n", lock)

    def test_duplicate_and_unpinned_input_rejected(self):
        for source in ("uv==0.2\nuv==0.2\n", "uv>=0.2\n"):
            with self.assertRaises(ValueError):
                check(source, "uv==0.2 \\\n")


if __name__ == "__main__":
    unittest.main()
