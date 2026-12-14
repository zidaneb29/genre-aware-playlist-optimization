"""All identifiers and page wrappers below are synthetic."""
import unittest

from phase0_probe import inspect_pages, read_delay, simulate, valid_config


class ProbeTests(unittest.TestCase):
    def test_config(self) -> None:
        sample = "SPOTIFY_CLIENT_ID='fake'\nSPOTIFY_REDIRECT_URI=http://127.0.0.1:8000/callback"
        self.assertTrue(valid_config(sample))
        for bad in ("", sample.replace("fake", ""), sample.replace("8000", "80"),
                    sample + "\n" + sample, sample.replace("fake", "$REF")):
            self.assertFalse(valid_config(bad))

    def test_slots(self) -> None:
        track = {"type": "track", "id": "x"}
        row = {"item": track, "is_local": False}
        pages = [
            {"offset": 0, "total": 7, "next": "page2", "items": [row, row]},
            {"offset": 2, "total": 7, "next": None, "items": [
                {"is_local": True, "item": {"type": "track", "id": None}},
                {"item": None}, {"item": {"type": "episode"}},
                {"item": {**track, "is_playable": False}}, {"item": {}}]},
        ]
        self.assertEqual(inspect_pages(pages, "v", "v"), list(enumerate([
            "catalog", "catalog", "local", "unavailable", "episode",
            "unavailable", "unknown"])))

    def test_stop(self) -> None:
        page = dict(offset=0, total=1, next=None, items=[{"item": None}])
        for change in (dict(offset=1), dict(total=2), dict(next="more"),
                       dict(items=[{"track": None}]), dict(items=[])):
            with self.assertRaises(ValueError):
                inspect_pages([{**page, **change}], "v", "v")
        with self.assertRaises(ValueError):
            inspect_pages([page], "v", "w")
        with self.assertRaises(ValueError):
            inspect_pages([{**page, "next": "x", "total": 3, "offset": i}
                           for i in range(3)], "v", "v")

    def test_moves(self) -> None:
        order = [0, 1, 2, 3, 4]
        moved = simulate(order, 1, 2, 5)
        self.assertEqual(moved, [0, 3, 4, 1, 2])
        self.assertEqual(simulate(moved, 3, 2, 1), order)
        for args in [(0, 0, 1), (1, 2, 2), (0, 6, 1), (1, 2, -1)]:
            with self.assertRaises(ValueError):
                simulate(order, *args)
        with self.assertRaises(ValueError):
            simulate([1, 1], 0, 1, 2)

    def test_permutations(self) -> None:
        for n in range(1, 10):
            for start in range(n):
                for end in range(start + 1, n + 1):
                    for gap in range(n + 1):
                        if start < gap < end:
                            continue
                        original = list(range(n))
                        moved = simulate(original, start, end - start, gap)
                        self.assertEqual(sorted(moved), original)
                        self.assertEqual(original, list(range(n)))

    def test_read_retry(self) -> None:
        self.assertEqual(read_delay(429, None, "12", 2), 12)
        for args in [(429, "QUOTA_EXCEEDED", "12", 0), (429, None, "", 0),
                     (429, None, "1", 3), (403, None, "1", 0)]:
            self.assertIsNone(read_delay(*args))
