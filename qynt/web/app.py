"""Qynt Web — lightweight Streamlit dashboard for A-share data."""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go
import psycopg
from psycopg.rows import dict_row

from qynt.data.config import DB_URL


@st.cache_resource
def get_conn() -> psycopg.Connection:
    """Single shared DB connection."""
    return psycopg.connect(DB_URL, row_factory=dict_row)


def load_symbols(conn: psycopg.Connection) -> list[dict]:
    """Load symbols that have daily bar data."""
    rows = conn.execute(
        """
        SELECT s.symbol, s.name, s.exchange, s.board
        FROM stock_info s
        WHERE EXISTS (SELECT 1 FROM daily_bars d WHERE d.symbol = s.symbol)
        ORDER BY s.symbol
        """
    ).fetchall()
    return rows


def load_bars(conn: psycopg.Connection, symbol: str) -> list[dict]:
    """Load daily bars for a symbol, ordered by date."""
    return conn.execute(
        """
        SELECT trade_date, open, high, low, close, volume, amount, turnover
        FROM daily_bars
        WHERE symbol = %s
        ORDER BY trade_date
        """,
        (symbol,),
    ).fetchall()


def load_money_flow(conn: psycopg.Connection, symbol: str) -> list[dict]:
    """Load money flow for a symbol."""
    return conn.execute(
        """
        SELECT trade_date, main_net_inflow, sm_net_inflow, md_net_inflow,
               lg_net_inflow, xl_net_inflow
        FROM money_flow
        WHERE symbol = %s
        ORDER BY trade_date
        """,
        (symbol,),
    ).fetchall()


def load_db_stats(conn: psycopg.Connection) -> dict:
    """Load summary stats."""
    stocks = conn.execute("SELECT count(*) as n FROM stock_info").fetchone()["n"]
    bars = conn.execute("SELECT count(*) as n FROM daily_bars").fetchone()["n"]
    latest = conn.execute("SELECT max(trade_date) as d FROM daily_bars").fetchone()["d"]
    symbols_with_data = conn.execute(
        "SELECT count(DISTINCT symbol) as n FROM daily_bars"
    ).fetchone()["n"]
    return {
        "stocks": stocks,
        "bars": bars,
        "latest_date": latest,
        "symbols_with_data": symbols_with_data,
    }


def render_candlestick(bars: list[dict], symbol: str, name: str) -> None:
    """Render a candlestick chart with volume subplot."""
    dates = [b["trade_date"] for b in bars]
    fig = go.Figure()

    fig.add_trace(go.Candlestick(
        x=dates,
        open=[b["open"] for b in bars],
        high=[b["high"] for b in bars],
        low=[b["low"] for b in bars],
        close=[b["close"] for b in bars],
        name="OHLC",
    ))

    fig.update_layout(
        title=f"{symbol} {name}",
        yaxis_title="Price",
        xaxis_rangeslider_visible=False,
        height=500,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Volume bar chart
    colors = [
        "#ef5350" if b["close"] < b["open"] else "#26a69a" for b in bars
    ]
    vol_fig = go.Figure(go.Bar(
        x=dates,
        y=[b["volume"] for b in bars],
        marker_color=colors,
        name="Volume",
    ))
    vol_fig.update_layout(height=200, yaxis_title="Volume", margin=dict(t=10))
    st.plotly_chart(vol_fig, use_container_width=True)


def main() -> None:
    st.set_page_config(page_title="Qynt", page_icon=":chart_with_upwards_trend:", layout="wide")
    st.title("Qynt Dashboard")

    conn = get_conn()

    # Sidebar — DB stats and symbol picker
    with st.sidebar:
        st.header("Database")
        stats = load_db_stats(conn)
        st.metric("Stocks", stats["stocks"])
        st.metric("Daily Bars", stats["bars"])
        st.metric("Symbols w/ Data", stats["symbols_with_data"])
        st.metric("Latest Date", str(stats["latest_date"] or "N/A"))

        st.divider()
        st.header("Symbol")
        symbols = load_symbols(conn)
        if not symbols:
            st.warning("No bar data in database yet. Run: make ingest")
            return

        options = {f"{s['symbol']} — {s['name']}": s for s in symbols}
        choice = st.selectbox("Pick a stock", list(options.keys()))
        selected = options[choice]

    # Main area
    bars = load_bars(conn, selected["symbol"])
    if not bars:
        st.info("No bars for this symbol.")
        return

    # Info row
    cols = st.columns(4)
    latest = bars[-1]
    cols[0].metric("Close", f"{latest['close']:.2f}")
    cols[1].metric("Volume", f"{latest['volume']:,}")
    cols[2].metric("Turnover %", f"{latest['turnover']:.2f}")
    cols[3].metric("Amount", f"{latest['amount']:,.0f}")

    # Chart
    render_candlestick(bars, selected["symbol"], selected["name"])

    # Raw data table
    with st.expander("Raw Data"):
        st.dataframe(bars, use_container_width=True)

    # Money flow (if available)
    flows = load_money_flow(conn, selected["symbol"])
    if flows:
        st.subheader("Money Flow")
        flow_dates = [f["trade_date"] for f in flows]
        flow_fig = go.Figure()
        for col, label in [
            ("main_net_inflow", "Main"),
            ("lg_net_inflow", "Large"),
            ("xl_net_inflow", "XL"),
        ]:
            flow_fig.add_trace(go.Bar(
                x=flow_dates,
                y=[f[col] for f in flows],
                name=label,
            ))
        flow_fig.update_layout(barmode="group", height=300)
        st.plotly_chart(flow_fig, use_container_width=True)


if __name__ == "__main__":
    main()
