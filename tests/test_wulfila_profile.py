import unittest
from wulfila_profile import decode, consensus

class WulfilaProfileTests(unittest.TestCase):
    def test_finite_verb(self):
        self.assertEqual(decode("ACT-IND-PRET-SING-3"),
            {"voice":"active","mood":"indicative","vt":"past","nu":"sg","ps":"p3"})
    def test_dual(self):
        self.assertEqual(decode("NOM-DUAL"),{"case":"nom","nu":"du"})
    def test_ambiguity(self):
        self.assertEqual(consensus([decode("MASC-NOM-SING"),decode("NEUT-ACC-SING")]),{"nu":"sg"})
    def test_missing_is_not_agreement(self):
        self.assertEqual(consensus([decode("NOM-SING"),{}]),{})
    def test_no_invented_tense(self):
        self.assertEqual(decode("PART-PERF"),{"mood":"participle"})
    def test_conflicting_components(self):
        self.assertNotIn("gn",decode("MASC-FEM"))
