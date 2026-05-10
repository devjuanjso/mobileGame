from django.test import SimpleTestCase

from .scoring import score_map, score_music, score_photo, score_quiz


class ScoringTests(SimpleTestCase):
    def test_photo_phases(self):
        self.assertEqual(score_photo(True, 1), 1000)
        self.assertEqual(score_photo(True, 4), 400)
        self.assertEqual(score_photo(False, 1), 0)
        self.assertEqual(score_photo(True, None), 0)

    def test_quiz_formula_matches_design_doc_example(self):
        # Doc: responder em 4s de 20s = 900 pts
        self.assertEqual(score_quiz(True, 4, 20), 900)
        self.assertEqual(score_quiz(True, 0, 20), 1000)
        self.assertEqual(score_quiz(True, 20, 20), 500)
        self.assertEqual(score_quiz(False, 4, 20), 0)

    def test_music_phases(self):
        self.assertEqual(score_music(True, 1), 1000)
        self.assertEqual(score_music(True, 4), 250)
        self.assertEqual(score_music(False, 2), 0)

    def test_map_zero_distance_is_max(self):
        self.assertEqual(score_map(0.0, 0.0, 0.0, 0.0), 1000)

    def test_map_far_distance_is_zero(self):
        # ~20.000 km
        self.assertEqual(score_map(0.0, 0.0, 0.0, 180.0), 0)

    def test_map_partial_distance(self):
        # Doc: 800 km = 840 pts (1000 * (1 - 800/5000))
        # Construir um par cuja distância seja exatamente 800 km no equador.
        # 1 grau de longitude no equador ≈ 111.195 km, então 800/111.195 ≈ 7.1944 graus.
        score = score_map(0.0, 0.0, 0.0, 800 / 111.195)
        self.assertAlmostEqual(score, 840, delta=1)
