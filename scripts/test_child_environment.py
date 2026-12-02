import os
import unittest
from unittest.mock import patch

from child_environment import child_environment


class ChildEnvironmentTests(unittest.TestCase):
    def test_case_insensitive_filter_preserves_host_settings(self):
        source = {"PATH": "trusted-path", "HTTPS_PROXY": "trusted-proxy",
                  "CC": "trusted-compiler", "UV_OFFLINE": "1",
                  "uv_config_file": "unwanted", "PIP_TARGET": "unwanted",
                  "PYTHONHOME": "unwanted", "PythonPath": "unwanted",
                  "VIRTUAL_ENV": "unwanted", "__PYVENV_LAUNCHER__": "unwanted",
                  "PYTHONNOUSERSITE": "0", "UV_NO_CONFIG": "0"}
        before = source.copy()
        result = child_environment(source)
        self.assertEqual(source, before)
        self.assertEqual(result, {"PATH": "trusted-path", "HTTPS_PROXY": "trusted-proxy",
                                 "CC": "trusted-compiler", "PYTHONNOUSERSITE": "1",
                                 "UV_NO_CONFIG": "1"})

    def test_fresh_copy_and_idempotence(self):
        with patch.dict(os.environ, {"UV_NO_INDEX": "1", "PYTHONPATH": "unwanted"}):
            before = dict(os.environ)
            result = child_environment()
            self.assertEqual(result, child_environment(result))
            result["PATH"] = "changed"
            self.assertEqual(dict(os.environ), before)


if __name__ == "__main__":
    unittest.main()
