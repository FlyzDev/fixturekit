import unittest
from run_report import observe


class ReportTests(unittest.TestCase):
    def test_result_precedence_and_no_exception_text(self):
        class Fake(unittest.TestCase):
            def test_latency_and_recovery(self):
                pass

            def test_read_timeout_and_recovery(self):
                self.fail("private diagnostic")

            def test_disconnect_and_recovery(self):
                raise RuntimeError("private diagnostic")

        report = observe(Fake)
        self.assertEqual(report["status"], "error")
        self.assertEqual([c["status"] for c in report["cases"]], ["pass", "fail", "error"])
        self.assertNotIn("private", str(report))

    def test_all_pass_and_skip(self):
        class Fake(unittest.TestCase):
            def test_latency_and_recovery(self):
                pass

            test_read_timeout_and_recovery = test_latency_and_recovery
            test_disconnect_and_recovery = test_latency_and_recovery

        self.assertEqual(observe(Fake)["status"], "pass")
        Fake.test_disconnect_and_recovery = unittest.skip("private reason")(lambda self: None)
        self.assertEqual(observe(Fake)["status"], "error")
