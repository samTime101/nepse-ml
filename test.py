import argparse
import joblib
import pandas as pd
from sklearn.metrics import ndcg_score

from train import MODEL_PATH, add_targets, load_features

TOP_K = 5


def evaluate(test, features, ranker):
    test = test.dropna(subset=["target_return", "target_rank_pct"]).copy()
    test["score"] = ranker.predict(test[features])

    daily = []
    for _, day in test.groupby("published_date"):
        daily.append(
            {
                "ic": day["score"].corr(day["target_return"], method="spearman"),
                f"ndcg@{TOP_K}": ndcg_score([day["target_rank_pct"]], [day["score"]], k=TOP_K),
                "top": day.nlargest(TOP_K, "score")["target_return"].mean(),
                "market": day["target_return"].mean(),
            }
        )
    daily = pd.DataFrame(daily)

    ic = daily["ic"].mean()
    # IC (Information Coefficient) is a measure of the correlation between predicted and actual returns; higher is better
    # When the model ranks stock A above stock B, is A's actual next-day return above B's return more often than not?
    verdict = "good" if ic >= 0.05 else "weak" if ic >= 0.02 else "bad"
    beat = (daily["top"] > daily["market"]).mean()

    print(
        f"Test: {test['published_date'].min().date()} to {test['published_date'].max().date()} "
        f"({len(daily)} days, {len(test):,} rows)"
    )
    print(f"Mean IC (Spearman):   {ic:+.4f}  ({verdict})")
    print(f"Mean NDCG@{TOP_K}:          {daily[f'ndcg@{TOP_K}'].mean():.4f}")
    print(
        f"Top-{TOP_K} daily return:   {daily['top'].mean():+.2%} vs market {daily['market'].mean():+.2%} "
        f"(beat market {beat:.0%} of days)"
    )
    print()


def check(test, features, ranker, date):
    day = test[test["published_date"] == pd.Timestamp(date)].dropna(subset=["target_return"]).copy()
    if day.empty:
        raise SystemExit(f"No next-day outcome for {date}; try an earlier date or update the data.")

    day["score"] = ranker.predict(day[features])
    day["actual_rank"] = day["target_return"].rank(ascending=False, method="min").astype(int)
    top = day.nlargest(TOP_K, "score").copy()
    top["model_rank"] = range(1, len(top) + 1)

    print(f"Model top {TOP_K} vs actual rank for {date} ({len(day)} stocks):")
    print(top[["model_rank", "symbol", "score", "actual_rank", "target_return"]].to_string(index=False,formatters={"score": "{:.4f}".format, "target_return": "{:+.2%}".format},))
    print()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="show model vs actual ranking for a past date")
    args = parser.parse_args()

    if not MODEL_PATH.exists():
        raise SystemExit("No saved model found; run `python train.py` first.")

    artifact = joblib.load(MODEL_PATH)
    ranker = artifact["ranker"]
    features = artifact["features"]

    df = add_targets(load_features())
    test = df[df["published_date"] > pd.Timestamp(artifact["test_start"])].copy()

    evaluate(test, features, ranker)

    if args.date:
        check(test, features, ranker, args.date)

    latest_date = test["published_date"].max()
    latest = test[test["published_date"] == latest_date].copy()
    latest["score"] = ranker.predict(latest[features])

    print(f"Top {TOP_K} stocks for {latest_date.date()}:")
    top = latest.nlargest(TOP_K, "score")
    print(top[["symbol", "score"]].to_string(index=False, formatters={"score": "{:.4f}".format}))


if __name__ == "__main__":
    main()
