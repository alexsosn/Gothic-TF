import unittest
from align_greek import candidates, normalize
from align_sblgnt import reference

class GreekAlignmentTests(unittest.TestCase):
    def test_accents(self):
        self.assertEqual(normalize("Ἰησοῦ"), normalize("ΙΗΣΟΥ"))

    def test_repeated_form(self):
        self.assertEqual(candidates(["καί","καί"],["καί"]),
                         {(0,0):"ambiguous_lcs",(1,0):"ambiguous_lcs"})

    def test_variant(self):
        self.assertEqual(candidates(["ὁ","κύριος","ἐστιν"],["ὁ","θεός","ἐστιν"]),
                         {(0,0):"mandatory_lcs",(2,2):"mandatory_lcs"})

    def test_empty(self):
        self.assertEqual(candidates(["."],["."]), {})
        self.assertEqual(candidates(["λόγος"],[]), {})

    def test_reference(self):
        self.assertEqual(reference("1COR 1.2"),("1_Corinthians",1,2))
        self.assertIsNone(reference("MARK Incipit.0"))

if __name__ == "__main__":
    unittest.main()
