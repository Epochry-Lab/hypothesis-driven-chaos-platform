import unittest

from scripts.run_live_campaign import NODE_WIDE_FAULTS, TERMINAL_STATES, build_spec


class CampaignScriptTests(unittest.TestCase):
    def test_builds_admissible_pod_kill_spec(self):
        spec = build_spec("pod_kill", "inventory-abc", 10, 1)
        self.assertEqual(spec["fault"]["parameters"]["namespace"], "online-boutique")
        self.assertEqual(spec["blast_radius"]["maximum_user_percentage"], 5)
        self.assertEqual(spec["blast_radius"]["measured_user_percentage"], 5)
        self.assertEqual(
            spec["blast_radius"]["selector"]["chaos.epochry.io/eligible"], "true"
        )

    def test_node_wide_faults_require_opt_in(self):
        self.assertEqual(
            NODE_WIDE_FAULTS,
            {"latency", "packet_loss", "dns_failure", "gray_node"},
        )

    def test_terminal_states_are_explicit(self):
        self.assertEqual(TERMINAL_STATES, {"completed", "failed_safe", "rejected"})


if __name__ == "__main__":
    unittest.main()
