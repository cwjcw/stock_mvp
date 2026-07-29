import pandas as pd


def calc_performance(equity: pd.Series) -> dict:
    ret = equity.pct_change().fillna(0)
    drawdown = equity / equity.cummax() - 1
    wins = ret[ret > 0]
    losses = ret[ret < 0]
    return {
        "total_return": float(equity.iloc[-1] / equity.iloc[0] - 1) if len(equity) > 1 else 0.0,
        "max_drawdown": float(drawdown.min()) if len(drawdown) else 0.0,
        "win_rate": float((ret > 0).mean()) if len(ret) else 0.0,
        "profit_loss_ratio": float(wins.mean() / abs(losses.mean())) if len(wins) and len(losses) else 0.0,
    }
