import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from normalize_display_names import clean_display_name
class TestDisplayNames(unittest.TestCase):
    def test_observed_examples(self):
        for old,new in [
            ("& Denim Boyfriend LW denim","Denim Boyfriend LW denim"),
            ("&DENIM Skinny shaping RW","Denim Skinny shaping RW"),
            ("&Denim+ Lou shirtdress.","Denim+ Lou shirtdress."),
            ("&DENIMSkinny ancle RW brooklyn","Denim Skinny ancle RW brooklyn"),
            ("&Den vintage strt ankle trash","Denim vintage strt ankle trash"),
        ]:self.assertEqual(clean_display_name(old),new)
    def test_nonleading_ampersands_and_unknown_prefixes(self):
        for old in ["Salt & Pepper tee","Puff & pleat top","C&S 2-pack","H&M baby cap","&Other brand","&Den other item","&DENIMfoo"]:
            self.assertEqual(clean_display_name(old),old)
    def test_idempotence(self):
        for value in ["&Denim+ Lou shirtdress.","&DENIMSkinny ancle RW brooklyn","C&S 2-pack"]:self.assertEqual(clean_display_name(clean_display_name(value)),clean_display_name(value))
        self.assertEqual(clean_display_name("","Trousers"),"Trousers")
        self.assertEqual(clean_display_name("   "),"Product")
if __name__=="__main__":unittest.main()
