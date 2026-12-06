# eeuta template matra ho, for pipeline
import numpy as np

from cleaning.export import export_cleaned_data, export_feature_data
from cleaning.pipeline import duplicates, invalid, missing, ohlcviolation, sort, standarize
from features.cross_sectional import add_cross_sectional_features
from features.definitions import FEATURES
from features.market import add_market_features
from features.sector import add_sector_features
from features.stock import add_stock_features
from features.structure import add_structure_features
from info.dataframe import dataframe
from info.pipeline import info

DATA_DIR = "data"
CLEANED_DIR = "cleaned"


class NEPSEAI:
    def __init__(self, dataset: str, cleaned_dir: str = CLEANED_DIR):
        self.dataset = dataset
        self.cleaned_dir = cleaned_dir
        self.df = None
        self.clean_df = None
        self.feature_df = None

    def load(self):
        self.df = dataframe(self.dataset)
        return self.df

    def cleaning(self):
        clean_df = standarize(self.df)
        clean_df = missing(clean_df)
        clean_df = duplicates(clean_df)
        clean_df = invalid(clean_df)
        clean_df = ohlcviolation(clean_df)
        self.clean_df = sort(clean_df)
        return self.clean_df

    def features(self):
        df = self.clean_df
        df = add_stock_features(df)
        df = add_market_features(df)
        df = add_structure_features(df)
        df = add_sector_features(df)
        df = add_cross_sectional_features(df)
        df = df.replace([np.inf, -np.inf], np.nan)
        missing_features = [feature for feature in FEATURES if feature not in df.columns]
        if missing_features:
            raise ValueError(f"Missing features after build: {missing_features}")
        self.feature_df = df
        return self.feature_df

    def save(self):
        return export_cleaned_data(self.clean_df, self.cleaned_dir)

    def save_features(self):
        return export_feature_data(self.feature_df, self.cleaned_dir)

    def run(self):
        self.load()
        info(self.df)
        self.cleaning()
        info(self.clean_df)
        self.features()
        self.save()
        self.save_features()


pipeline = NEPSEAI(DATA_DIR)

if __name__ == "__main__":
    pipeline.run()
