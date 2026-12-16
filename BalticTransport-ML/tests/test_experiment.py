import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from experiment import seconds, haversine, FEATURES, TARGET, read_feed

class TestExperiment(unittest.TestCase):
    def test_service_day(self):
        self.assertEqual(seconds("25:10:00"),90600)
        self.assertEqual((seconds("25:10:00")-seconds("23:55:00"))/60,75)
        self.assertTrue(np.isnan(seconds("12:60:00")))
        self.assertTrue(np.isnan(seconds(None)))
    def test_distance(self):
        self.assertAlmostEqual(float(haversine(0,0,0,1)),111.195,places=2)
        self.assertAlmostEqual(float(haversine(56.9,24.1,56.9,24.1)),0)
    def test_feature_allowlist(self):
        self.assertEqual(set(FEATURES),{"path_km","direct_km","stop_count","departure_sin","departure_cos","route_type"})
        self.assertNotIn(TARGET,FEATURES)
    def test_saved_split(self):
        f=Path(__file__).resolve().parents[1]/"results/split.csv"
        if not f.exists():
            self.skipTest("Run experiment first")
        df=pd.read_csv(f,dtype=str)
        self.assertTrue(set(df[df.split=="train"].route_id).isdisjoint(df[df.split=="test"].route_id))
        self.assertTrue(set(df[df.split=="train"].stop_pattern).isdisjoint(df[df.split=="test"].stop_pattern))
        self.assertTrue(set(df[df.split=="train"].route_group).isdisjoint(df[df.split=="test"].route_group))
        self.assertFalse(df.trip_id.duplicated().any())

if __name__=="__main__":
    unittest.main()
