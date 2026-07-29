def markdown_report(result: dict) -> str:
    perf = result.get("performance", {})
    return "\n".join(
        [
            "# Backtest Report",
            f"- total_return: {perf.get('total_return', 0):.2%}",
            f"- max_drawdown: {perf.get('max_drawdown', 0):.2%}",
            f"- win_rate: {perf.get('win_rate', 0):.2%}",
            f"- profit_loss_ratio: {perf.get('profit_loss_ratio', 0):.2f}",
        ]
    )
