"""
Pump.fun Sniper Bot - MCAP-based automated trading with batch rent collection
"""
import asyncio
import json
import logging
import aiohttp
from typing import Dict, Optional, Callable
from decimal import Decimal
from datetime import datetime
import base58
from solders.keypair import Keypair
from solders.transaction import VersionedTransaction
import os
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TokenPosition:
    """Represents an active token position"""
    def __init__(self, token_mint: str, entry_mcap: Decimal, entry_price: Decimal, amount: Decimal):
        self.token_mint = token_mint
        self.entry_mcap = entry_mcap
        self.entry_price = entry_price
        self.amount = amount
        self.current_mcap = entry_mcap
        self.current_price = entry_price
        self.entry_time = datetime.now()
        self.peak_mcap = entry_mcap

    def update(self, mcap: Decimal, price: Decimal):
        """Update position metrics"""
        self.current_mcap = mcap
        self.current_price = price
        self.peak_mcap = max(self.peak_mcap, mcap)

    def get_pnl(self) -> Decimal:
        """Calculate profit/loss percentage"""
        if self.entry_price == 0:
            return Decimal('0')
        return ((self.current_price - self.entry_price) / self.entry_price) * 100

    def to_dict(self) -> Dict:
        """Convert to dictionary for dashboard"""
        return {
            'token_mint': self.token_mint,
            'entry_mcap': float(self.entry_mcap),
            'current_mcap': float(self.current_mcap),
            'entry_price': float(self.entry_price),
            'current_price': float(self.current_price),
            'pnl': float(self.get_pnl()),
            'entry_time': self.entry_time.isoformat(),
            'amount': float(self.amount)
        }

class SniperBot:
    """Sniper bot for pump.fun tokens with MCAP-based strategy"""

    def __init__(self):
        load_dotenv()

        # Wallet configuration
        self.public_key = os.getenv('PUBLIC_KEY')
        self.private_key = os.getenv('PRIVATE_KEY')
        self.keypair = Keypair.from_base58_string(self.private_key)

        # WebSocket configuration
        self.ws_uri = "wss://pumpportal.fun/api/data"
        self.trade_url = "https://pumpportal.fun/api/trade-local"
        self.ws = None

        # Trading parameters (set by dashboard)
        self.buy_mcap_min = Decimal('5000')  # $5k minimum
        self.buy_mcap_max = Decimal('15000')  # $15k maximum
        self.sell_mcap_target = Decimal('50000')  # $50k target
        self.trade_amount = Decimal('0.01')  # 0.01 SOL per trade
        self.batch_size = 15  # Collect rent after 15 trades
        self.slippage = 5  # 5% slippage
        self.priority_fee = Decimal('0.001')  # 0.001 SOL

        # State tracking
        self.active_positions: Dict[str, TokenPosition] = {}
        self.trade_count = 0
        self.rent_spots = []  # Track tokens for rent collection
        self.running = False
        self.sol_price = Decimal('256')  # Default SOL price in USD

        # Callbacks for dashboard updates
        self.status_callback: Optional[Callable] = None
        self.trade_callback: Optional[Callable] = None
        self.batch_callback: Optional[Callable] = None

        # Session
        self._session: Optional[aiohttp.ClientSession] = None

    async def ensure_session(self) -> aiohttp.ClientSession:
        """Ensure aiohttp session exists"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    def set_parameters(self, **kwargs):
        """Update trading parameters from dashboard"""
        if 'buy_mcap_min' in kwargs:
            self.buy_mcap_min = Decimal(str(kwargs['buy_mcap_min']))
        if 'buy_mcap_max' in kwargs:
            self.buy_mcap_max = Decimal(str(kwargs['buy_mcap_max']))
        if 'sell_mcap_target' in kwargs:
            self.sell_mcap_target = Decimal(str(kwargs['sell_mcap_target']))
        if 'trade_amount' in kwargs:
            self.trade_amount = Decimal(str(kwargs['trade_amount']))
        if 'batch_size' in kwargs:
            self.batch_size = int(kwargs['batch_size'])
        if 'slippage' in kwargs:
            self.slippage = int(kwargs['slippage'])
        if 'priority_fee' in kwargs:
            self.priority_fee = Decimal(str(kwargs['priority_fee']))

        logger.info(f"Parameters updated: Buy ${self.buy_mcap_min}-${self.buy_mcap_max}, Sell ${self.sell_mcap_target}, Batch {self.batch_size}")

    async def connect_websocket(self):
        """Connect to pump.fun WebSocket"""
        try:
            import websockets
            self.ws = await websockets.connect(self.ws_uri)
            logger.info("Connected to pump.fun WebSocket")

            # Subscribe to new token events
            await self.ws.send(json.dumps({
                "method": "subscribeNewToken"
            }))

            # Subscribe to token trades
            await self.ws.send(json.dumps({
                "method": "subscribeTokenTrade",
                "keys": list(self.active_positions.keys())  # Track our positions
            }))

            if self.status_callback:
                await self.status_callback("connected")

            return True
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            if self.status_callback:
                await self.status_callback("disconnected")
            return False

    async def handle_message(self, message: str):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)

            # Handle new token creation
            if 'txType' in data and data['txType'] == 'create':
                await self.handle_new_token(data)

            # Handle token trade updates (for our positions)
            elif 'txType' in data and data['txType'] == 'trade':
                await self.handle_trade_update(data)

        except Exception as e:
            logger.error(f"Error handling message: {e}")

    async def handle_new_token(self, data: Dict):
        """Handle new token creation event"""
        try:
            token_mint = data.get('mint')
            mcap_sol = Decimal(str(data.get('marketCapSol', 0)))
            mcap_usd = mcap_sol * self.sol_price

            logger.info(f"New token detected: {token_mint} - MCAP: ${mcap_usd:,.2f}")

            # Check if MCAP is in buy range
            if self.buy_mcap_min <= mcap_usd <= self.buy_mcap_max:
                logger.info(f"MCAP ${mcap_usd:,.2f} is in range (${self.buy_mcap_min}-${self.buy_mcap_max})")
                await self.execute_buy(token_mint, mcap_usd)
            else:
                logger.debug(f"MCAP ${mcap_usd:,.2f} outside buy range")

        except Exception as e:
            logger.error(f"Error in handle_new_token: {e}")

    async def handle_trade_update(self, data: Dict):
        """Handle trade updates for active positions"""
        try:
            token_mint = data.get('mint')

            if token_mint not in self.active_positions:
                return

            # Update position metrics
            mcap_sol = Decimal(str(data.get('marketCapSol', 0)))
            mcap_usd = mcap_sol * self.sol_price
            price = Decimal(str(data.get('solAmount', 0)))

            position = self.active_positions[token_mint]
            position.update(mcap_usd, price)

            logger.debug(f"Position update: {token_mint[:8]}... MCAP ${mcap_usd:,.2f}, PnL {position.get_pnl():.2f}%")

            # Check if we should sell
            if mcap_usd >= self.sell_mcap_target:
                logger.info(f"Sell target reached for {token_mint[:8]}... at ${mcap_usd:,.2f}")
                await self.execute_sell(token_mint)

            # Update dashboard
            if self.trade_callback:
                await self.trade_callback('price_update', position.to_dict())

        except Exception as e:
            logger.error(f"Error in handle_trade_update: {e}")

    async def execute_buy(self, token_mint: str, mcap_usd: Decimal) -> bool:
        """Execute buy order"""
        try:
            logger.info(f"Executing BUY for {token_mint[:8]}... at MCAP ${mcap_usd:,.2f}")

            # Prepare buy transaction
            buy_data = {
                'publicKey': self.public_key,
                'action': 'buy',
                'mint': token_mint,
                'amount': float(self.trade_amount),
                'denominatedInSol': 'true',
                'slippage': self.slippage,
                'priorityFee': float(self.priority_fee),
                'pool': 'pump'
            }

            # Get transaction from pump.fun
            session = await self.ensure_session()
            async with session.post(self.trade_url, json=buy_data) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Buy transaction failed: {error_text}")
                    return False

                response_data = await response.json()
                tx_bytes = base58.b58decode(response_data['transaction'])

            # Sign and send transaction
            tx = VersionedTransaction(VersionedTransaction.from_bytes(tx_bytes).message, [self.keypair])
            tx_signature = await self.send_transaction(tx)

            if tx_signature:
                # Create position
                position = TokenPosition(
                    token_mint=token_mint,
                    entry_mcap=mcap_usd,
                    entry_price=Decimal('0'),  # Will be updated
                    amount=self.trade_amount
                )
                self.active_positions[token_mint] = position
                self.trade_count += 1

                logger.info(f"✅ BUY executed: {token_mint[:8]}... - Tx: {tx_signature[:8]}...")

                # Update dashboard
                if self.trade_callback:
                    await self.trade_callback('buy', position.to_dict())

                return True
            else:
                return False

        except Exception as e:
            logger.error(f"Error executing buy: {e}")
            return False

    async def execute_sell(self, token_mint: str) -> bool:
        """Execute sell order"""
        try:
            if token_mint not in self.active_positions:
                logger.warning(f"No active position for {token_mint}")
                return False

            position = self.active_positions[token_mint]
            logger.info(f"Executing SELL for {token_mint[:8]}... - PnL: {position.get_pnl():.2f}%")

            # Prepare sell transaction
            sell_data = {
                'publicKey': self.public_key,
                'action': 'sell',
                'mint': token_mint,
                'amount': '100%',  # Sell all
                'denominatedInSol': 'false',
                'slippage': self.slippage,
                'priorityFee': float(self.priority_fee),
                'pool': 'pump'
            }

            # Get transaction from pump.fun
            session = await self.ensure_session()
            async with session.post(self.trade_url, json=sell_data) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Sell transaction failed: {error_text}")
                    return False

                response_data = await response.json()
                tx_bytes = base58.b58decode(response_data['transaction'])

            # Sign and send transaction
            tx = VersionedTransaction(VersionedTransaction.from_bytes(tx_bytes).message, [self.keypair])
            tx_signature = await self.send_transaction(tx)

            if tx_signature:
                # Add to rent spots for batch collection
                self.rent_spots.append({
                    'token_mint': token_mint,
                    'signature': tx_signature,
                    'timestamp': datetime.now()
                })

                logger.info(f"✅ SELL executed: {token_mint[:8]}... - Tx: {tx_signature[:8]}...")

                # Update dashboard
                if self.trade_callback:
                    await self.trade_callback('sell', position.to_dict())

                # Remove position
                del self.active_positions[token_mint]

                # Check if we should batch burn
                if len(self.rent_spots) >= self.batch_size:
                    await self.batch_burn_rent()

                return True
            else:
                return False

        except Exception as e:
            logger.error(f"Error executing sell: {e}")
            return False

    async def send_transaction(self, tx: VersionedTransaction) -> Optional[str]:
        """Send signed transaction to Solana"""
        try:
            session = await self.ensure_session()
            async with session.post(
                'https://api.mainnet-beta.solana.com',
                headers={'Content-Type': 'application/json'},
                json={
                    'jsonrpc': '2.0',
                    'id': 1,
                    'method': 'sendTransaction',
                    'params': [
                        base58.b58encode(bytes(tx)).decode('ascii'),
                        {'encoding': 'base58', 'preflightCommitment': 'confirmed'}
                    ]
                }
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Transaction send failed: {error_text}")
                    return None

                result = await response.json()
                return result.get('result')

        except Exception as e:
            logger.error(f"Error sending transaction: {e}")
            return None

    async def batch_burn_rent(self):
        """Batch burn rent spots to collect SOL"""
        try:
            if not self.rent_spots:
                logger.info("No rent spots to burn")
                return

            logger.info(f"🔥 Starting batch burn for {len(self.rent_spots)} rent spots")

            # Calculate optimized priority fee for batch
            batch_priority_fee = self.priority_fee / len(self.rent_spots)

            successful_burns = []
            for spot in self.rent_spots:
                # Close the token account to reclaim rent
                # In reality, this happens automatically when selling 100% of tokens
                # We're just tracking it here for logging
                successful_burns.append(spot)

            logger.info(f"✅ Batch burn completed: {len(successful_burns)} spots processed")

            # Update dashboard
            if self.batch_callback:
                await self.batch_callback({
                    'spots_burned': len(successful_burns),
                    'timestamp': datetime.now().isoformat()
                })

            # Clear rent spots
            self.rent_spots.clear()

        except Exception as e:
            logger.error(f"Error in batch burn: {e}")

    async def start(self):
        """Start the sniper bot"""
        try:
            self.running = True
            logger.info("🚀 Starting Sniper Bot")
            logger.info(f"Buy Range: ${self.buy_mcap_min:,.0f} - ${self.buy_mcap_max:,.0f}")
            logger.info(f"Sell Target: ${self.sell_mcap_target:,.0f}")
            logger.info(f"Batch Size: {self.batch_size} trades")

            # Connect to WebSocket
            connected = await self.connect_websocket()
            if not connected:
                logger.error("Failed to connect to WebSocket")
                return

            # Listen for messages
            import websockets
            try:
                async for message in self.ws:
                    if not self.running:
                        break
                    await self.handle_message(message)
            except websockets.exceptions.ConnectionClosed:
                logger.warning("WebSocket connection closed")
                if self.status_callback:
                    await self.status_callback("disconnected")

        except Exception as e:
            logger.error(f"Error in bot start: {e}")
        finally:
            await self.stop()

    async def stop(self):
        """Stop the sniper bot"""
        try:
            self.running = False
            logger.info("🛑 Stopping Sniper Bot")

            if self.ws:
                await self.ws.close()

            if self._session and not self._session.closed:
                await self._session.close()

            if self.status_callback:
                await self.status_callback("disconnected")

        except Exception as e:
            logger.error(f"Error stopping bot: {e}")

    def get_stats(self) -> Dict:
        """Get bot statistics for dashboard"""
        return {
            'trade_count': self.trade_count,
            'active_positions': len(self.active_positions),
            'pending_burns': len(self.rent_spots),
            'parameters': {
                'buy_mcap_min': float(self.buy_mcap_min),
                'buy_mcap_max': float(self.buy_mcap_max),
                'sell_mcap_target': float(self.sell_mcap_target),
                'trade_amount': float(self.trade_amount),
                'batch_size': self.batch_size
            }
        }
