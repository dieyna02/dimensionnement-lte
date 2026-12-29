import unittest
from moteur_lte import dimensionner, exemple


class TestMoteur(unittest.TestCase):
    def test_coherence(self):
        r = dimensionner(exemple())
        self.assertEqual(r["sites"], max(r["sites_couverture"], r["sites_capacite"]))
        self.assertGreater(r["rayon_km"], 0)

    def test_plus_d_abonnes_plus_de_capacite(self):
        p = exemple()
        avant = dimensionner(p)["sites_capacite"]
        p.abonnes *= 4
        self.assertGreater(dimensionner(p)["sites_capacite"], avant)

    def test_penetration_reduit_le_rayon(self):
        p = exemple()
        avant = dimensionner(p)["rayon_km"]
        p.penetration_db += 10
        self.assertLess(dimensionner(p)["rayon_km"], avant)

    def test_bande_invalide(self):
        p = exemple()
        p.bande_mhz = 7
        with self.assertRaises(ValueError):
            dimensionner(p)


if __name__ == "__main__":
    unittest.main()
