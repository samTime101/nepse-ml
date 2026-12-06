
import pandas as pd
import numpy as np
from lightgbm import LGBMRanker
df = pd.read_csv("./cleaned/data.csv")
# convert published_date to datetime
df["published_date"] = pd.to_datetime(df["published_date"])
FEATURES = ["open","high","low","close","per_change","traded_quantity","traded_amount","status",]


def train_model(df, horizon):
    target = f"future_return_{horizon}d"
    df = df.copy()

    # this formula calculates the close price return for the given horizon and assigns it to a new column in the DataFrame.
    # The formula takes the close price of the next day (shifted by -horizon) and divides it by the current close price, subtracting 1 to get the percentage change.
    # This is done for each group of symbols in the DataFrame.

    # example: if horizon=1, then for each row, it calculates the return of the close price for the next day compared to the current day.
    # so for example if GOGLE's close price today is $100 and tomorrow it is $105, then the future_return_1d for today will be (105/100 - 1) = 0.05 or 5%.
    df[target] = (df.groupby("symbol")["close"].shift(-horizon) / df["close"] - 1)

    # Drop rows with NaN values in the target column (future returns) to ensure that we only train on complete data.
    df = df.dropna(subset=[target]).copy()

    # Convert future returns into relevance labels (0-4).
    # .rank(pct=True) ranks the future returns within each published_date group, giving a percentile rank between 0 and 1.
    # .mul(5) scales this percentile rank to a range of 0 to 5.
    # .apply(np.floor) rounds down to the nearest integer, resulting in values from 0 to 4.
    # .clip(upper=4) ensures that any values above 4 are capped at 4, so the final relevance labels are in the range of 0 to 4.
    # .astype(int) converts the final relevance labels to integers.
    df["relevance"] = (df.groupby("published_date")[target].rank(pct=True).mul(5).apply(np.floor).clip(upper=4).astype(int))

    # Sort by date: each date is one ranking group.
    df = df.sort_values("published_date").reset_index(drop=True)

    # Chronological 80/20 split.
    dates = sorted(df["published_date"].unique())
    split = int(len(dates) * 0.8)

    train_dates = dates[:split]

    train = df[df["published_date"].isin(train_dates)]

    train_groups = train.groupby("published_date", sort=True).size().tolist()

    # objective="lambdarank" is used for ranking tasks, and metric="ndcg" specifies that the model sh   ould optimize for Normalized Discounted Cumulative Gain, which is a common evaluation metric for ranking problems.
    # n_estimators=100 sets the number of boosting rounds (trees) to 100 which means the model will build 100 trees during training.
    # learning_rate=0.05 controls how much the model adjusts its predictions with each tree, with a lower value leading to slower but potentially more accurate learning.
    # num_leaves=15 specifies the maximum number of leaves in each tree, which controls the complexity of the model.
    # random_state=42 ensures reproducibility of results by setting a seed for the random number generator used in the model training process.
    model = LGBMRanker(objective="lambdarank",metric="ndcg",n_estimators=100,learning_rate=0.05,num_leaves=15,random_state=42,)

    # Training the model
    # it will use the training features (train[FEATURES]) and the corresponding relevance labels (train["relevance"]) to learn how to rank the items.
    # its output will be a trained model that can predict the relevance of items based on their features.
    model.fit(train[FEATURES],train["relevance"],group=train_groups,)
    print(f"Training completed for {horizon}-day horizon")
    print(f"Training samples: {len(train)}")
    print(f"Training dates: {len(train_dates)}")


    return model




def test_model(model, df, horizon):
    target = f"future_return_{horizon}d"
    df = df.copy()
    df = df.sort_values(["symbol", "published_date"]).reset_index(drop=True)
    df[target] = (df.groupby("symbol")["close"].shift(-horizon)/ df["close"] - 1)
    df = df.dropna(subset=[target]).copy()
    df["relevance"] = (df.groupby("published_date")[target].rank(pct=True).mul(5).apply(np.floor).clip(upper=4).astype(int))
    df = df.sort_values("published_date").reset_index(drop=True)
    dates = sorted(df["published_date"].unique())
    split = int(len(dates) * 0.8)
    test_dates = dates[split:]
    test = df[df["published_date"].isin(test_dates)].copy()
    test["predicted_score"] = model.predict(test[FEATURES])
    latest_date = test["published_date"].max()
    result = (test[test["published_date"] == latest_date].sort_values("predicted_score", ascending=False))
    print(f"\n{'=' * 55}")
    print(f"LambdaRank Testing: {horizon}-day horizon")
    print(f"{'=' * 55}")
    print(f"Testing samples: {len(test)}")
    print(f"Testing dates: {len(test_dates)}")
    print(f"\nTop 10 stocks for {latest_date.date()}:\n")
    print(result[["symbol", "predicted_score", target, "relevance"]].head(10).to_string(index=False))
    return test


model_1d = train_model(df, horizon=1)
test_1d = test_model(model_1d, df, horizon=1)