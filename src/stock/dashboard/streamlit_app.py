import streamlit as st

from stock.database.parquet_store import ParquetStore
from stock.universe.selected_pool_service import (
    add_stock_to_selected_pool,
    available_selected_pool_dates,
    load_selected_pool,
    remove_stocks_from_selected_pool,
    save_selected_pool,
)

st.set_page_config(page_title="A股信号看板", layout="wide")
st.title("A股选股 + 买卖信号提醒")

store = ParquetStore()
page = st.sidebar.radio("页面", ["今日信号", "关注池", "个股分析", "策略结果", "任务日志", "QMT bridge 状态"])


def pick_trade_date(df):
    if df.empty or "trade_date" not in df.columns:
        return None, df
    dates = sorted(df["trade_date"].astype(str).dropna().unique(), reverse=True)
    selected = st.sidebar.selectbox("交易日", dates)
    return selected, df[df["trade_date"].astype(str) == selected]

if page == "今日信号":
    df = store.read_many("signals")
    if df.empty:
        st.info("暂无信号")
    else:
        trade_date, df = pick_trade_date(df)
        st.subheader(f"今日信号 {trade_date}")
        c1, c2, c3 = st.columns(3)
        c1.metric("信号数", len(df))
        c2.metric("股票数", df["ts_code"].nunique() if "ts_code" in df else 0)
        c3.metric("S/A 级", int(df["signal_level"].isin(["S", "A"]).sum()) if "signal_level" in df else 0)
        level = st.sidebar.multiselect("信号等级", sorted(df["signal_level"].dropna().unique()))
        if level:
            df = df[df["signal_level"].isin(level)]
        signal_type = st.sidebar.multiselect("信号类型", sorted(df["signal_type"].dropna().unique()))
        if signal_type:
            df = df[df["signal_type"].isin(signal_type)]
        st.dataframe(df.sort_values("signal_time", ascending=False).tail(300), use_container_width=True)
elif page == "关注池":
    dates = available_selected_pool_dates()
    if not dates:
        st.info("暂无关注池")
    else:
        trade_date = st.sidebar.selectbox("交易日", dates)
        df = load_selected_pool(trade_date)
        st.subheader(f"关注池 {trade_date}")
        c1, c2, c3 = st.columns(3)
        c1.metric("股票数", len(df))
        c2.metric("最高分", f"{df['total_score'].max():.2f}" if "total_score" in df else "-")
        c3.metric("最低分", f"{df['total_score'].min():.2f}" if "total_score" in df else "-")
        strategy = st.sidebar.multiselect(
            "策略",
            sorted({tag for tags in df.get("strategy_tags", []) for tag in (tags if isinstance(tags, list) else [])}),
        )
        if strategy and "strategy_tags" in df:
            df = df[df["strategy_tags"].apply(lambda tags: bool(set(tags or []) & set(strategy)))]

        st.markdown("#### 编辑")
        edit_df = df.sort_values("rank_no").copy()
        edit_df["删除"] = False
        tag_text = edit_df["strategy_tags"].apply(lambda tags: ",".join(tags) if isinstance(tags, list) else str(tags or ""))
        edit_df["strategy_tags"] = tag_text
        edited = st.data_editor(
            edit_df[
                [
                    "删除",
                    "rank_no",
                    "ts_code",
                    "name",
                    "total_score",
                    "strategy_tags",
                    "reason",
                    "watch_price",
                    "stop_loss_price",
                    "invalid_price",
                ]
            ],
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            column_config={
                "删除": st.column_config.CheckboxColumn("删除"),
                "rank_no": st.column_config.NumberColumn("排序", min_value=1, step=1),
                "ts_code": st.column_config.TextColumn("代码", disabled=True),
                "name": st.column_config.TextColumn("名称"),
                "total_score": st.column_config.NumberColumn("评分", step=0.1),
                "strategy_tags": st.column_config.TextColumn("标签"),
                "reason": st.column_config.TextColumn("原因"),
                "watch_price": st.column_config.NumberColumn("关注价", step=0.01),
                "stop_loss_price": st.column_config.NumberColumn("止损价", step=0.01),
                "invalid_price": st.column_config.NumberColumn("失效价", step=0.01),
            },
        )
        left, right = st.columns([1, 3])
        if left.button("保存修改", type="primary"):
            rows_to_save = edited[~edited["删除"]].drop(columns=["删除"]).copy()
            save_selected_pool(rows_to_save, trade_date)
            st.success("关注池已保存")
            st.rerun()
        if right.button("删除勾选"):
            remove_codes = edited.loc[edited["删除"], "ts_code"].tolist()
            if remove_codes:
                remove_stocks_from_selected_pool(trade_date, remove_codes)
                st.success(f"已删除 {len(remove_codes)} 只股票")
                st.rerun()
            else:
                st.info("请先勾选要删除的股票")

        st.markdown("#### 手动加入")
        with st.form("add_selected_pool_stock", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns(4)
            add_code = c1.text_input("股票代码", placeholder="600519.SH").strip().upper()
            add_watch = c2.number_input("关注价", min_value=0.0, value=0.0, step=0.01)
            add_stop = c3.number_input("止损价", min_value=0.0, value=0.0, step=0.01)
            add_invalid = c4.number_input("失效价", min_value=0.0, value=0.0, step=0.01)
            add_reason = st.text_input("加入原因", value="手动加入关注池")
            submitted = st.form_submit_button("加入关注池")
            if submitted:
                if not add_code or add_watch <= 0:
                    st.error("请填写股票代码和关注价")
                else:
                    add_stock_to_selected_pool(
                        trade_date=trade_date,
                        ts_code=add_code,
                        watch_price=add_watch,
                        stop_loss_price=add_stop or None,
                        invalid_price=add_invalid or None,
                        reason=add_reason,
                    )
                    st.success(f"{add_code} 已加入关注池")
                    st.rerun()
elif page == "个股分析":
    code = st.text_input("股票代码", "000001.SZ")
    kline = store.read_many("kline_1d")
    if kline.empty:
        st.info("暂无K线数据")
    else:
        st.line_chart(kline[kline["ts_code"] == code].tail(120), x="trade_date", y="close")
elif page == "策略结果":
    df = store.read_many("factors")
    if df.empty:
        st.info("暂无因子数据")
    else:
        trade_date, df = pick_trade_date(df)
        st.subheader(f"因子结果 {trade_date}")
        st.dataframe(df.sort_values("total_score", ascending=False).head(300), use_container_width=True)
elif page == "任务日志":
    st.info("任务日志已移除；数据同步状态请查看应用日志。")
else:
    st.json({"status": "offline", "message": "QMT 心跳缓存已移除"})
