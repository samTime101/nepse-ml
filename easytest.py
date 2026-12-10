
import joblib
import pandas as pd
from sklearn.metrics import ndcg_score

from train import MODEL_PATH, add_targets, load_features

TOP_K = 5


def evaluate():
    print("Loading model...")
    saved = joblib.load(MODEL_PATH)
    ranker = saved["ranker"]
    test_start = pd.Timestamp(saved["test_start"])

    print("Loading test data...")
    df = add_targets(load_features())

    df = df.dropna(
        subset=[*saved["features"], "target_rank_pct"]
    ).copy()

    test = df[df["published_date"] > test_start].copy()

    if test.empty:
        print("No test data available.")
        return

    ndcg_total = 0.0
    ndcg_count = 0

    for date, group in test.groupby("published_date"):
        if len(group) < TOP_K:
            continue

        X = group[saved["features"]]
        y_true = group["target_rank_pct"].values
        y_pred = ranker.predict(X)

        score = ndcg_score(
            [y_true],
            [y_pred],
            k=TOP_K
        )

        ndcg_total += score
        ndcg_count += 1

    if ndcg_count == 0:
        print("Not enough stocks to calculate NDCG.")
        return

    final_ndcg = ndcg_total / ndcg_count

    print("\nEvaluation Results")
    print("------------------")
    print(f"Test rows: {len(test):,}")
    print(f"Trading dates: {ndcg_count:,}")
    print(f"NDCG@{TOP_K}: {final_ndcg:.4f}")


if __name__ == "__main__":
    evaluate()
