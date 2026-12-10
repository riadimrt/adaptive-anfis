import unittest
import numpy as np
from src.data import generate_synthetic
from src.metrics import metric_dict
from src.models import SAWModel, WPModel, StandardANFIS, GAANFIS

class CoreTests(unittest.TestCase):
    def test_synthetic_shape_and_scenarios(self):
        df = generate_synthetic(20, 6, scenario='sudden_shift', seed=1)
        self.assertEqual(len(df), 120)
        self.assertTrue(set(['c1','c2','c3','c4','c5','target_score']).issubset(df.columns))
        self.assertTrue(df.target_score.between(0,1).all())
    def test_models_predict_finite(self):
        df = generate_synthetic(40, 6, scenario='nonlinear_noise', seed=2)
        X = df[['c1','c2','c3','c4','c5']].to_numpy(); y=df.target_score.to_numpy()
        models=[SAWModel(), WPModel(), StandardANFIS(), GAANFIS(population_size=6,generations=3,seed=2)]
        for model in models:
            model.fit(X,y)
            pred=model.predict(X[:20])
            self.assertEqual(pred.shape,(20,))
            self.assertTrue(np.isfinite(pred).all())
            self.assertTrue({'rmse','ndcg_at_k'}.issubset(metric_dict(y[:20],pred)))

if __name__ == '__main__': unittest.main(verbosity=2)
