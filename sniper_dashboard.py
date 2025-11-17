"""
Streamlit Dashboard for Pump.fun Sniper Bot
"""
import streamlit as st
import pandas as pd
from datetime import datetime
import asyncio
import logging
from sniper_bot import SniperBot
from decimal import Decimal
import time
from concurrent.futures import ThreadPoolExecutor
import queue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Pump.fun Sniper Dashboard",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stMetric {
        background-color: #0e1117;
        padding: 10px;
        border-radius: 5px;
    }
    .status-connected {
        color: #00ff00;
        font-weight: bold;
    }
    .status-disconnected {
        color: #ff0000;
        font-weight: bold;
    }
    .profit {
        color: #00ff00;
    }
    .loss {
        color: #ff0000;
    }
    .big-font {
        font-size: 24px !important;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'bot' not in st.session_state:
    st.session_state.bot = None

if 'bot_running' not in st.session_state:
    st.session_state.bot_running = False

if 'connection_status' not in st.session_state:
    st.session_state.connection_status = "disconnected"

if 'active_positions' not in st.session_state:
    st.session_state.active_positions = {}

if 'trade_history' not in st.session_state:
    st.session_state.trade_history = []

if 'log_messages' not in st.session_state:
    st.session_state.log_messages = []

if 'update_queue' not in st.session_state:
    st.session_state.update_queue = queue.Queue()

if 'executor' not in st.session_state:
    st.session_state.executor = ThreadPoolExecutor(max_workers=1)

if 'pending_burns' not in st.session_state:
    st.session_state.pending_burns = 0

if 'total_trades' not in st.session_state:
    st.session_state.total_trades = 0

# Trading parameters with defaults
if 'buy_mcap_min' not in st.session_state:
    st.session_state.buy_mcap_min = 5000

if 'buy_mcap_max' not in st.session_state:
    st.session_state.buy_mcap_max = 15000

if 'sell_mcap_target' not in st.session_state:
    st.session_state.sell_mcap_target = 50000

if 'trade_amount' not in st.session_state:
    st.session_state.trade_amount = 0.01

if 'batch_size' not in st.session_state:
    st.session_state.batch_size = 15

if 'slippage' not in st.session_state:
    st.session_state.slippage = 5

if 'priority_fee' not in st.session_state:
    st.session_state.priority_fee = 0.001

# Callbacks
async def status_callback(status: str):
    """Update connection status"""
    st.session_state.connection_status = status
    msg = f"🔌 Connection: {status}"
    st.session_state.update_queue.put({'type': 'log', 'message': msg})

async def trade_callback(action: str, data: dict):
    """Handle trade updates"""
    try:
        if action == 'buy':
            st.session_state.active_positions[data['token_mint']] = data
            st.session_state.total_trades += 1
            msg = f"✅ BUY: {data['token_mint'][:8]}... at ${data['entry_mcap']:,.2f}"
            st.session_state.update_queue.put({'type': 'log', 'message': msg})

        elif action == 'sell':
            if data['token_mint'] in st.session_state.active_positions:
                trade = st.session_state.active_positions[data['token_mint']].copy()
                trade['exit_time'] = datetime.now()
                trade['pnl'] = data['pnl']
                st.session_state.trade_history.append(trade)
                del st.session_state.active_positions[data['token_mint']]
                st.session_state.total_trades += 1
                msg = f"💰 SELL: {data['token_mint'][:8]}... - PnL: {data['pnl']:.2f}%"
                st.session_state.update_queue.put({'type': 'log', 'message': msg})

        elif action == 'price_update':
            if data['token_mint'] in st.session_state.active_positions:
                st.session_state.active_positions[data['token_mint']].update(data)

    except Exception as e:
        logger.error(f"Error in trade callback: {e}")

async def batch_callback(data: dict):
    """Handle batch burn updates"""
    st.session_state.pending_burns = 0
    msg = f"🔥 Batch burn completed: {data['spots_burned']} spots"
    st.session_state.update_queue.put({'type': 'log', 'message': msg})

def process_updates():
    """Process queued updates"""
    updates = 0
    while not st.session_state.update_queue.empty() and updates < 50:
        update = st.session_state.update_queue.get_nowait()
        if update['type'] == 'log':
            timestamp = datetime.now().strftime('%H:%M:%S')
            st.session_state.log_messages.append(f"{timestamp} - {update['message']}")
            if len(st.session_state.log_messages) > 500:
                st.session_state.log_messages = st.session_state.log_messages[-400:]
        updates += 1

async def run_bot_async():
    """Run bot asynchronously"""
    try:
        bot = SniperBot()

        # Set parameters from session state
        bot.set_parameters(
            buy_mcap_min=st.session_state.buy_mcap_min,
            buy_mcap_max=st.session_state.buy_mcap_max,
            sell_mcap_target=st.session_state.sell_mcap_target,
            trade_amount=st.session_state.trade_amount,
            batch_size=st.session_state.batch_size,
            slippage=st.session_state.slippage,
            priority_fee=st.session_state.priority_fee
        )

        # Set callbacks
        bot.status_callback = status_callback
        bot.trade_callback = trade_callback
        bot.batch_callback = batch_callback

        st.session_state.bot = bot

        # Start bot
        await bot.start()

    except Exception as e:
        logger.error(f"Bot error: {e}")
        st.session_state.bot_running = False
        st.session_state.connection_status = "disconnected"

def start_bot():
    """Start bot in background thread"""
    if not st.session_state.bot_running:
        st.session_state.bot_running = True

        def run():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(run_bot_async())

        st.session_state.executor.submit(run)
        st.session_state.log_messages.append(f"{datetime.now().strftime('%H:%M:%S')} - 🚀 Bot starting...")

def stop_bot():
    """Stop bot"""
    if st.session_state.bot_running:
        st.session_state.bot_running = False
        if st.session_state.bot:
            asyncio.run(st.session_state.bot.stop())
        st.session_state.bot = None
        st.session_state.log_messages.append(f"{datetime.now().strftime('%H:%M:%S')} - 🛑 Bot stopped")

# Main UI
def main():
    st.title("🎯 Pump.fun Sniper Bot Dashboard")

    # Process any pending updates
    process_updates()

    # Sidebar - Trading Parameters
    with st.sidebar:
        st.header("⚙️ Trading Parameters")

        st.subheader("📊 MCAP Targets")

        buy_mcap_min = st.slider(
            "Buy MCAP Min ($)",
            min_value=1000,
            max_value=50000,
            value=st.session_state.buy_mcap_min,
            step=1000,
            help="Minimum market cap to trigger buy"
        )

        buy_mcap_max = st.slider(
            "Buy MCAP Max ($)",
            min_value=5000,
            max_value=100000,
            value=st.session_state.buy_mcap_max,
            step=5000,
            help="Maximum market cap to trigger buy"
        )

        sell_mcap_target = st.slider(
            "Sell MCAP Target ($)",
            min_value=10000,
            max_value=500000,
            value=st.session_state.sell_mcap_target,
            step=10000,
            help="Target market cap to trigger sell"
        )

        st.divider()

        st.subheader("💰 Trade Settings")

        trade_amount = st.number_input(
            "Trade Amount (SOL)",
            min_value=0.001,
            max_value=1.0,
            value=st.session_state.trade_amount,
            step=0.01,
            format="%.3f",
            help="Amount of SOL per trade"
        )

        batch_size = st.slider(
            "Batch Size (trades)",
            min_value=5,
            max_value=50,
            value=st.session_state.batch_size,
            step=5,
            help="Number of trades before batch rent collection"
        )

        slippage = st.slider(
            "Slippage (%)",
            min_value=1,
            max_value=20,
            value=st.session_state.slippage,
            step=1,
            help="Maximum slippage tolerance"
        )

        priority_fee = st.number_input(
            "Priority Fee (SOL)",
            min_value=0.0001,
            max_value=0.01,
            value=st.session_state.priority_fee,
            step=0.0001,
            format="%.4f",
            help="Priority fee for transactions"
        )

        # Update session state if changed
        params_changed = False
        if buy_mcap_min != st.session_state.buy_mcap_min:
            st.session_state.buy_mcap_min = buy_mcap_min
            params_changed = True
        if buy_mcap_max != st.session_state.buy_mcap_max:
            st.session_state.buy_mcap_max = buy_mcap_max
            params_changed = True
        if sell_mcap_target != st.session_state.sell_mcap_target:
            st.session_state.sell_mcap_target = sell_mcap_target
            params_changed = True
        if trade_amount != st.session_state.trade_amount:
            st.session_state.trade_amount = trade_amount
            params_changed = True
        if batch_size != st.session_state.batch_size:
            st.session_state.batch_size = batch_size
            params_changed = True
        if slippage != st.session_state.slippage:
            st.session_state.slippage = slippage
            params_changed = True
        if priority_fee != st.session_state.priority_fee:
            st.session_state.priority_fee = priority_fee
            params_changed = True

        # Update bot parameters if running
        if params_changed and st.session_state.bot:
            st.session_state.bot.set_parameters(
                buy_mcap_min=buy_mcap_min,
                buy_mcap_max=buy_mcap_max,
                sell_mcap_target=sell_mcap_target,
                trade_amount=trade_amount,
                batch_size=batch_size,
                slippage=slippage,
                priority_fee=priority_fee
            )

        st.divider()

        # Start/Stop buttons
        col1, col2 = st.columns(2)
        with col1:
            if not st.session_state.bot_running:
                if st.button("▶️ START", type="primary", use_container_width=True):
                    start_bot()
                    st.rerun()
        with col2:
            if st.session_state.bot_running:
                if st.button("⏹️ STOP", type="secondary", use_container_width=True):
                    stop_bot()
                    st.rerun()

    # Main content
    # Status bar
    status_emoji = "🟢" if st.session_state.connection_status == "connected" else "🔴"
    status_class = "status-connected" if st.session_state.connection_status == "connected" else "status-disconnected"

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        st.markdown(f"### {status_emoji} Status: <span class='{status_class}'>{st.session_state.connection_status.upper()}</span>", unsafe_allow_html=True)
    with col2:
        bot_status = "🟢 RUNNING" if st.session_state.bot_running else "🔴 STOPPED"
        st.markdown(f"### Bot: {bot_status}", unsafe_allow_html=True)
    with col3:
        if st.button("🔄 Refresh"):
            st.rerun()

    st.divider()

    # Stats
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Trades", st.session_state.total_trades)
    with col2:
        st.metric("Active Positions", len(st.session_state.active_positions))
    with col3:
        st.metric("Pending Burns", st.session_state.pending_burns)
    with col4:
        win_rate = 0
        if st.session_state.trade_history:
            wins = len([t for t in st.session_state.trade_history if t.get('pnl', 0) > 0])
            win_rate = (wins / len(st.session_state.trade_history)) * 100
        st.metric("Win Rate", f"{win_rate:.1f}%")

    st.divider()

    # Tabs
    tab1, tab2, tab3 = st.tabs(["🔄 Active Positions", "📜 Trade History", "📝 Activity Log"])

    with tab1:
        st.subheader("Active Positions")
        if not st.session_state.active_positions:
            st.info("No active positions")
        else:
            for token_mint, position in st.session_state.active_positions.items():
                with st.container():
                    col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 1])

                    with col1:
                        st.write(f"**Token:** `{token_mint[:12]}...`")
                    with col2:
                        st.write(f"Entry: ${position.get('entry_mcap', 0):,.0f}")
                    with col3:
                        st.write(f"Current: ${position.get('current_mcap', 0):,.0f}")
                    with col4:
                        pnl = position.get('pnl', 0)
                        pnl_class = "profit" if pnl >= 0 else "loss"
                        st.markdown(f"PnL: <span class='{pnl_class}'>{pnl:.2f}%</span>", unsafe_allow_html=True)
                    with col5:
                        entry_time = datetime.fromisoformat(position.get('entry_time', datetime.now().isoformat()))
                        duration = (datetime.now() - entry_time).seconds
                        st.write(f"{duration}s")

                    st.divider()

    with tab2:
        st.subheader("Trade History")
        if not st.session_state.trade_history:
            st.info("No completed trades yet")
        else:
            # Summary stats
            total_pnl = sum(t.get('pnl', 0) for t in st.session_state.trade_history)
            avg_pnl = total_pnl / len(st.session_state.trade_history) if st.session_state.trade_history else 0

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total P&L", f"{total_pnl:.2f}%")
            with col2:
                st.metric("Avg P&L", f"{avg_pnl:.2f}%")

            # Trade table
            df = pd.DataFrame(st.session_state.trade_history)
            if not df.empty:
                df = df[['token_mint', 'entry_mcap', 'current_mcap', 'pnl', 'entry_time']]
                df['token_mint'] = df['token_mint'].apply(lambda x: f"{x[:12]}...")
                st.dataframe(df, use_container_width=True)

    with tab3:
        st.subheader("Activity Log")
        if not st.session_state.log_messages:
            st.info("No activity logged yet")
        else:
            # Show last 100 messages in reverse order
            log_container = st.container()
            with log_container:
                for log in reversed(st.session_state.log_messages[-100:]):
                    st.text(log)

    # Auto-refresh when bot is running
    if st.session_state.bot_running:
        time.sleep(2)
        st.rerun()

if __name__ == "__main__":
    main()
