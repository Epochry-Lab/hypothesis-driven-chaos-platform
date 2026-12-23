import unittest
from unittest.mock import Mock, patch

from chaos_platform.worker_endpoints import cleanup_fault


class WorkerEndpointTests(unittest.TestCase):
    @patch("chaos_platform.worker_endpoints.worker_urls")
    @patch("chaos_platform.worker_endpoints.requests.delete")
    def test_cleanup_contacts_every_worker(self, delete: Mock, urls: Mock):
        urls.return_value = ["http://10.0.0.1:8081", "http://10.0.0.2:8081"]
        delete.return_value.raise_for_status.return_value = None

        failures = cleanup_fault("http://fallback:8081", "fault-1")

        self.assertEqual(failures, [])
        self.assertEqual(delete.call_count, 2)
        delete.assert_any_call("http://10.0.0.1:8081/faults/fault-1", timeout=2)
        delete.assert_any_call("http://10.0.0.2:8081/faults/fault-1", timeout=2)


if __name__ == "__main__":
    unittest.main()
