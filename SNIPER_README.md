# 🎯 Pump.fun Sniper Bot

Automated trading bot for pump.fun tokens with MCAP-based entry/exit and batch rent collection.

## ✨ Features

- **🎚️ GUI Dashboard** - Streamlit interface with live sliders for all parameters
- **📊 MCAP-Based Trading** - Buy when MCAP is between min/max, sell at target
- **🔥 Batch Rent Collection** - Automatically collect rent after N trades
- **📈 Live Tracking** - Real-time position monitoring and P&L tracking
- **⚡ Fast Execution** - WebSocket-based monitoring for instant detection

## 🎮 Dashboard Controls

### Sliders
- **Buy MCAP Min/Max** - Set the range for entry ($1k - $100k)
- **Sell MCAP Target** - Set profit-taking target ($10k - $500k)
- **Trade Amount** - SOL amount per trade (0.001 - 1.0)
- **Batch Size** - Number of trades before rent collection (5-50)
- **Slippage** - Max slippage tolerance (1-20%)
- **Priority Fee** - Transaction priority fee

### Buttons
- **▶️ START** - Start the bot with current parameters
- **⏹️ STOP** - Stop the bot and close positions
- **🔄 Refresh** - Manual refresh of dashboard

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file:

```env
# Your Solana wallet credentials
PUBLIC_KEY=your_wallet_public_key_here
PRIVATE_KEY=your_base58_private_key_here
```

**⚠️ SECURITY WARNING:**
- Never commit your `.env` file
- Keep your private key secure
- Test with small amounts first

### 3. Run the Dashboard

```bash
streamlit run sniper_dashboard.py
```

The dashboard will open at `http://localhost:8501`

## 📊 How It Works

### Trading Flow

1. **Monitor** - Bot listens to pump.fun WebSocket for new tokens
2. **Buy** - When MCAP is between min/max, execute buy with set SOL amount
3. **Track** - Monitor position and update current MCAP in real-time
4. **Sell** - When MCAP reaches target, execute sell for 100% of position
5. **Batch Burn** - After N trades, batch collect rent from closed accounts

### Example Strategy

```
Buy MCAP Min:  $5,000
Buy MCAP Max:  $15,000
Sell Target:   $50,000
Trade Amount:  0.01 SOL
Batch Size:    15 trades
```

**This means:**
- Buy tokens when they hit $5k-$15k market cap
- Sell when they reach $50k market cap (3.3x - 10x)
- Use 0.01 SOL per trade (~$2.56 at current prices)
- Collect rent every 15 completed trades

## 💰 Fee Optimization

The bot optimizes fees by:

1. **Batch rent collection** - Reduces transaction overhead
2. **Dynamic priority fees** - Adjusts based on batch size
3. **Single WebSocket connection** - Minimizes API costs
4. **Smart slippage** - Configurable to balance speed vs cost

## 📈 Dashboard Tabs

### 🔄 Active Positions
- Live view of all open positions
- Entry MCAP, current MCAP, and P&L%
- Duration tracker for each position

### 📜 Trade History
- Completed trades with profit/loss
- Win rate statistics
- Total P&L tracking

### 📝 Activity Log
- Real-time event logging
- Buy/sell confirmations
- Batch burn notifications
- Connection status updates

## ⚙️ Configuration Tips

### Conservative Strategy
```
Buy MCAP Min:  $10,000
Buy MCAP Max:  $20,000
Sell Target:   $50,000
Trade Amount:  0.005 SOL
Slippage:      3%
```

### Aggressive Strategy
```
Buy MCAP Min:  $2,000
Buy MCAP Max:  $10,000
Sell Target:   $100,000
Trade Amount:  0.02 SOL
Slippage:      10%
```

### Scalping Strategy
```
Buy MCAP Min:  $5,000
Buy MCAP Max:  $15,000
Sell Target:   $25,000
Trade Amount:  0.01 SOL
Batch Size:    30
```

## 🛡️ Risk Management

### Built-in Protections
- **MCAP filters** - Only buy in specified range
- **Slippage limits** - Prevent excessive slippage
- **Position tracking** - Never lose track of open trades
- **Batch optimization** - Reduce transaction costs

### Best Practices
1. **Start small** - Test with 0.001-0.01 SOL per trade
2. **Monitor closely** - Watch the dashboard during operation
3. **Set realistic targets** - 3-5x is more achievable than 50x
4. **Use stop loss** - Be prepared to manually exit bad trades
5. **Track performance** - Review trade history regularly

## 📊 Performance Metrics

The dashboard displays:
- **Total Trades** - Number of completed buy/sell cycles
- **Active Positions** - Current open positions
- **Pending Burns** - Trades waiting for rent collection
- **Win Rate** - Percentage of profitable trades
- **Total P&L** - Cumulative profit/loss percentage
- **Avg P&L** - Average profit per trade

## 🔧 Troubleshooting

### Bot won't start
- Check `.env` file has valid wallet keys
- Verify internet connection
- Check Solana RPC endpoint is accessible

### No trades executing
- Verify MCAP range is realistic for current market
- Check WebSocket connection status (should be 🟢)
- Review activity log for errors

### High slippage
- Increase slippage tolerance slider
- Reduce trade amount
- Avoid low-liquidity tokens

### Transactions failing
- Increase priority fee
- Check wallet has sufficient SOL for fees
- Verify RPC endpoint is responsive

## 🎯 Example Session

```
1. Set parameters:
   - Buy MCAP: $5k - $15k
   - Sell MCAP: $50k
   - Trade: 0.01 SOL
   - Batch: 15 trades

2. Click START ▶️

3. Bot monitors pump.fun:
   ✅ New token at $8k MCAP → BUY 0.01 SOL
   📊 Tracking position...
   💰 MCAP reached $52k → SELL 100%
   📈 PnL: +550%

4. After 15 trades:
   🔥 Batch burn: Collected rent from 15 closed accounts

5. Review stats:
   Total Trades: 15
   Win Rate: 73%
   Total P&L: +2,450%
   Avg P&L: +163%
```

## ⚠️ Disclaimers

- **High Risk** - Cryptocurrency trading is extremely risky
- **No Guarantees** - Past performance doesn't predict future results
- **Test First** - Always test with small amounts
- **Your Responsibility** - You are responsible for your trades
- **Educational** - This is for educational purposes

## 🔐 Security Checklist

- [ ] Never share your private key
- [ ] Keep `.env` file local only
- [ ] Test on devnet/testnet first
- [ ] Start with minimal SOL
- [ ] Monitor bot actively
- [ ] Use hardware wallet for large funds
- [ ] Regular backup of wallet seeds

## 📞 Support

For issues or questions:
1. Check the activity log in dashboard
2. Review this README
3. Check your `.env` configuration
4. Verify RPC endpoint connectivity

---

**Remember:** Only invest what you can afford to lose. Pump.fun tokens are highly speculative and volatile.
