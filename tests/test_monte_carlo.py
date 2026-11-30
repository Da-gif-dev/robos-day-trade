import unittest

from daytrade_bot.monte_carlo import CandidatePath, MonteCarloAgent, MonteCarloConfig


class MonteCarloTest(unittest.TestCase):
    def test_parallel_and_serial_choose_same_robust_candidate(self):
        robust = CandidatePath("robust", (1, 0, 1, -0.2, 1, 1), (0.7, 0.1, 0.7, -0.1, 0.7, 0.4))
        fragile = CandidatePath("fragile", (8,) * 6, (-1,) * 6)
        serial = MonteCarloAgent(MonteCarloConfig(512, 1)).rank([fragile, robust], (3, 3))
        parallel = MonteCarloAgent(MonteCarloConfig(512, 2)).rank([fragile, robust], (3, 3))
        self.assertEqual(serial, parallel)
        self.assertEqual(parallel[0].key, "robust")
        self.assertGreater(parallel[0].score_p05, 0)
        self.assertLess(parallel[1].score_p05, 0)

    def test_rejects_invalid_paths_and_process_budget(self):
        with self.assertRaisesRegex(ValueError, "processos"):
            MonteCarloConfig(4096, 999)
        agent = MonteCarloAgent(MonteCarloConfig(256, 1))
        with self.assertRaisesRegex(ValueError, "inválida"):
            agent.rank([CandidatePath("bad", (1,), (float("nan"),))], (1,))
