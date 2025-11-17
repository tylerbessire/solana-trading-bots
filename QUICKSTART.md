# 🚀 Quick Start Guide - Sniper Bot

Get up and running in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install websockets solders streamlit python-dotenv aiohttp base58
```

Or use requirements.txt:

```bash
pip install -r requirements.txt
```

## Step 2: Set Up Wallet

Create a `.env` file in the project root:

```bash
cp .env.sniper.example .env
```

Edit `.env` and add your wallet:

```env
PUBLIC_KEY=YourSolanaPublicKeyHere
PRIVATE_KEY=YourBase58PrivateKeyHere
```

### 🔐 How to Get Your Keys

**Using Phantom Wallet:**
1. Open Phantom
2. Settings → Export Private Key
3. Copy the base58 private key
4. Your public key is your wallet address

**Using Solana CLI:**
```bash
solana-keygen pubkey ~/.config/solana/id.json  # Public key
cat ~/.config/solana/id.json  # Private key (array format - convert to base58)
```

**⚠️ SECURITY:**
- Never share your private key
- Never commit `.env` to git
- Test with small amounts first (~0.01 SOL)

## Step 3: Launch the Bot

### Option A: Using the launch script (Recommended)

```bash
./run_sniper.sh
```

### Option B: Manual launch

```bash
streamlit run sniper_dashboard.py
```

The dashboard opens at: **http://localhost:8501**

## Step 4: Configure Strategy

In the dashboard sidebar, set:

### For Testing (Safe)
```
Buy MCAP Min:    $10,000
Buy MCAP Max:    $20,000
Sell MCAP Target: $50,000
Trade Amount:     0.005 SOL (~$1.28)
Batch Size:       15
Slippage:         5%
Priority Fee:     0.001 SOL
```

### For Production (Moderate)
```
Buy MCAP Min:    $5,000
Buy MCAP Max:    $15,000
Sell MCAP Target: $50,000
Trade Amount:     0.01 SOL (~$2.56)
Batch Size:       15
Slippage:         5%
Priority Fee:     0.001 SOL
```

## Step 5: Start Trading

1. Click **▶️ START** button in sidebar
2. Watch for status: 🟢 RUNNING, Connection: 🟢 connected
3. Monitor the "Active Positions" tab
4. Watch the "Activity Log" for buy/sell events

## 📊 What to Expect

### Normal Operation
```
[12:34:56] - 🔌 Connection: connected
[12:35:02] - ✅ BUY: 7xK8mN9q... at $12,450
[12:36:15] - 💰 SELL: 7xK8mN9q... - PnL: +342.5%
[12:37:30] - ✅ BUY: 9pL2kM3r... at $8,200
...
[12:45:00] - 🔥 Batch burn completed: 15 spots
```

### When No Trades Happen
- Market may not have tokens in your MCAP range
- Adjust Buy MCAP Min/Max to capture more opportunities
- Check Activity Log for connection status

## 🎯 Quick Strategy Tips

**Scalping (Quick profits)**
- Buy: $3k-$8k
- Sell: $15k-$25k
- Target: 2-3x gains

**Conservative (Higher success rate)**
- Buy: $10k-$25k
- Sell: $50k-$100k
- Target: 3-5x gains

**Aggressive (Higher risk/reward)**
- Buy: $2k-$10k
- Sell: $100k-$250k
- Target: 10-25x gains

## 🛑 How to Stop

1. Click **⏹️ STOP** button
2. Wait for current transactions to complete
3. Review Trade History tab for results

## 📈 Reading the Dashboard

### Status Indicators
- 🟢 Connected = Bot is monitoring tokens
- 🔴 Disconnected = Check internet/WebSocket
- 🟢 Running = Bot is active
- 🔴 Stopped = Bot is inactive

### Metrics
- **Total Trades** = Buy + Sell count
- **Active Positions** = Currently held tokens
- **Pending Burns** = Trades waiting for rent collection
- **Win Rate** = % of profitable trades

### Tabs
- **Active Positions** = Live view of open trades
- **Trade History** = Completed trades with P&L
- **Activity Log** = Real-time event stream

## ⚠️ Common Issues

### "Connection: disconnected"
- Check internet connection
- Verify pump.fun WebSocket is up
- Try stopping and starting again

### "No trades executing"
- Tokens may not be hitting your MCAP range
- Lower Buy MCAP Min or raise Buy MCAP Max
- Check Activity Log for errors

### "Transaction failed"
- Increase Priority Fee
- Check wallet has SOL for fees
- Reduce Trade Amount

### "High slippage"
- Increase Slippage tolerance
- Reduce Trade Amount
- Avoid very low liquidity tokens

## 💡 Pro Tips

1. **Start conservatively** - Use 0.001-0.01 SOL per trade
2. **Monitor actively** - Keep dashboard open during operation
3. **Realistic targets** - 3-5x is more common than 50x
4. **Track performance** - Review win rate after 20+ trades
5. **Adjust parameters** - Tune based on market conditions

## 🔥 Batch Rent Collection

Every time you complete `Batch Size` trades:
- Bot automatically collects rent from closed token accounts
- Reclaims ~0.002 SOL per closed account
- Watch for "🔥 Batch burn completed" in Activity Log

**Example:**
- 15 trades × 0.002 SOL = ~0.03 SOL reclaimed
- This offsets transaction fees!

## 📊 Expected Performance

**Realistic expectations** (based on market conditions):
- Win Rate: 40-60% (depends on market)
- Avg Profit (winners): +200-500%
- Avg Loss (losers): -50-90%
- Net Daily P&L: Varies widely

**Remember:** Pump.fun tokens are **extremely volatile**!

## ✅ Pre-Flight Checklist

Before clicking START:

- [ ] `.env` file created with valid keys
- [ ] Wallet has ≥0.1 SOL for trading + fees
- [ ] Dashboard parameters configured
- [ ] Internet connection stable
- [ ] Ready to monitor actively

## 🎓 Learning Resources

- **Solana Docs**: https://docs.solana.com
- **Pump.fun**: https://pump.fun
- **Solana Explorer**: https://solscan.io (track transactions)

## 🆘 Emergency Stop

If something goes wrong:
1. Click **⏹️ STOP** immediately
2. Check wallet on https://solscan.io
3. Review Activity Log for errors
4. Manually close positions if needed (via Pump.fun UI)

---

**You're ready to go! Click START and watch the magic happen. 🚀**

*Remember: Only risk what you can afford to lose. This is experimental software.*
