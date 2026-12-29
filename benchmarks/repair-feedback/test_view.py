import unittest

import view


class ViewTests(unittest.TestCase):
    def test_embed_just_results_and_escape_script_end(self):
        row = {
            "task": "x</script>",
            "commands": 2,
            "arm": "trace",
            "usage": None,
            "drafts": [],
            "activities": ["keep private"],
        }
        page = view.render({"assignments": [row]})
        self.assertNotIn("keep private", page)
        self.assertNotIn("x</script>", page)
        self.assertIn("application/json", page)
        self.assertNotIn("https://", page)
