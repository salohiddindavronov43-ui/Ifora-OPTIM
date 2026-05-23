"""
Database module for IFORA MARKET bot
Uses aiosqlite for async SQLite operations
"""

import aiosqlite
import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)

DB_PATH = "ifora_market.db"


class Database:
    def __init__(self):
        self.db_path = DB_PATH
    
    async def init(self):
        """Initialize database tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Users table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    full_name TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Admins table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    added_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Products table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    photo TEXT,
                    video TEXT,
                    sizes TEXT,
                    colors TEXT,
                    price INTEGER DEFAULT 0,
                    discount INTEGER DEFAULT 0,
                    stock INTEGER DEFAULT 0,
                    category TEXT DEFAULT 'general',
                    rating REAL DEFAULT 5.0,
                    is_trend INTEGER DEFAULT 0,
                    is_new INTEGER DEFAULT 1,
                    is_promo INTEGER DEFAULT 0,
                    channel_message_id INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Orders table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    product_id TEXT NOT NULL,
                    product_name TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Favorites table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS favorites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    product_id TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, product_id)
                )
            """)
            
            # View history table (for AI recommendations)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS view_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    product_id TEXT NOT NULL,
                    viewed_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await db.commit()
            logger.info("✅ Database initialized successfully")
    
    # ─────────────── USERS ───────────────
    async def add_user(self, telegram_id: int, username: str = None, full_name: str = None):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR IGNORE INTO users (telegram_id, username, full_name)
                VALUES (?, ?, ?)
            """, (telegram_id, username, full_name))
            await db.commit()
    
    async def get_all_users(self) -> List[int]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT telegram_id FROM users")
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
    
    # ─────────────── ADMINS ───────────────
    async def add_admin(self, telegram_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR IGNORE INTO admins (telegram_id) VALUES (?)
            """, (telegram_id,))
            await db.commit()
    
    async def is_admin(self, telegram_id: int) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT id FROM admins WHERE telegram_id = ?", (telegram_id,)
            )
            row = await cursor.fetchone()
            return row is not None
    
    async def get_all_admins(self) -> List[int]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT telegram_id FROM admins")
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
    
    # ─────────────── PRODUCTS ───────────────
    async def add_product(self, product: dict):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO products 
                (id, name, photo, video, sizes, colors, price, discount, stock, 
                 category, rating, is_trend, is_new, is_promo, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                product['id'], product['name'], product.get('photo'),
                product.get('video'), product.get('sizes', ''),
                product.get('colors', ''), product.get('price', 0),
                product.get('discount', 0), product.get('stock', 0),
                product.get('category', 'general'), product.get('rating', 5.0),
                1 if product.get('is_trend') else 0,
                1 if product.get('is_new', True) else 0,
                1 if product.get('is_promo') else 0,
                product.get('created_at', datetime.now().isoformat())
            ))
            await db.commit()
    
    async def get_product(self, product_id: str) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM products WHERE id = ?", (product_id,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    async def get_products(self, filter_type: str = None, category: str = None, limit: int = 10) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            query = "SELECT * FROM products WHERE stock > 0"
            params = []
            
            if filter_type == "trend":
                query += " AND is_trend = 1"
            elif filter_type == "promo":
                query += " AND is_promo = 1 AND discount > 0"
            elif filter_type == "new":
                query += " AND is_new = 1"
            
            if category:
                query += " AND category = ?"
                params.append(category)
            
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)
            
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_next_product(self, current_id: str) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM products 
                WHERE id > ? AND stock > 0
                ORDER BY id ASC LIMIT 1
            """, (current_id,))
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    async def get_random_product(self) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM products WHERE stock > 0 ORDER BY RANDOM() LIMIT 1"
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    async def get_similar_products(self, product_id: str, category: str, limit: int = 3) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM products 
                WHERE id != ? AND category = ? AND stock > 0
                ORDER BY RANDOM() LIMIT ?
            """, (product_id, category, limit))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def search_products(self, query: str, limit: int = 10) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM products 
                WHERE (name LIKE ? OR colors LIKE ? OR sizes LIKE ?) AND stock > 0
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", f"%{query}%", limit))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def update_product(self, product_id: str, field: str, value: Any):
        allowed_fields = ['name', 'photo', 'video', 'sizes', 'colors', 'price', 
                         'discount', 'stock', 'category', 'rating', 'is_trend',
                         'is_new', 'is_promo', 'channel_message_id']
        if field not in allowed_fields:
            logger.warning(f"Attempt to update restricted field: {field}")
            return
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"UPDATE products SET {field} = ? WHERE id = ?",
                (value, product_id)
            )
            await db.commit()
    
    async def delete_product(self, product_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM products WHERE id = ?", (product_id,))
            await db.commit()
    
    # ─────────────── ORDERS ───────────────
    async def add_order(self, user_id: int, product_id: str, product_name: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO orders (user_id, product_id, product_name) VALUES (?, ?, ?)
            """, (user_id, product_id, product_name))
            await db.commit()
    
    async def get_user_orders(self, user_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 20
            """, (user_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    # ─────────────── FAVORITES ───────────────
    async def add_favorite(self, user_id: int, product_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR IGNORE INTO favorites (user_id, product_id) VALUES (?, ?)
            """, (user_id, product_id))
            await db.commit()
    
    async def remove_favorite(self, user_id: int, product_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                DELETE FROM favorites WHERE user_id = ? AND product_id = ?
            """, (user_id, product_id))
            await db.commit()
    
    async def is_favorite(self, user_id: int, product_id: str) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT id FROM favorites WHERE user_id = ? AND product_id = ?
            """, (user_id, product_id))
            row = await cursor.fetchone()
            return row is not None
    
    async def get_favorites(self, user_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT p.* FROM products p
                JOIN favorites f ON p.id = f.product_id
                WHERE f.user_id = ? AND p.stock > 0
                ORDER BY f.created_at DESC
            """, (user_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    # ─────────────── VIEW HISTORY ───────────────
    async def add_view_history(self, user_id: int, product_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO view_history (user_id, product_id) VALUES (?, ?)
            """, (user_id, product_id))
            await db.commit()
    
    async def get_user_view_history(self, user_id: int, limit: int = 10) -> List[str]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT DISTINCT product_id FROM view_history 
                WHERE user_id = ? 
                ORDER BY viewed_at DESC LIMIT ?
            """, (user_id, limit))
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
    
    # ─────────────── STATISTICS ───────────────
    async def get_stats(self) -> Dict:
        async with aiosqlite.connect(self.db_path) as db:
            users = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
            products = (await (await db.execute("SELECT COUNT(*) FROM products")).fetchone())[0]
            orders = (await (await db.execute("SELECT COUNT(*) FROM orders")).fetchone())[0]
            favorites = (await (await db.execute("SELECT COUNT(*) FROM favorites")).fetchone())[0]
            return {
                'users': users,
                'products': products,
                'orders': orders,
                'favorites': favorites
            }
    
    async def get_detailed_stats(self) -> Dict:
        async with aiosqlite.connect(self.db_path) as db:
            today = datetime.now().strftime('%Y-%m-%d')
            week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            
            total_users = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
            today_users = (await (await db.execute(
                "SELECT COUNT(*) FROM users WHERE created_at >= ?", (today,)
            )).fetchone())[0]
            week_users = (await (await db.execute(
                "SELECT COUNT(*) FROM users WHERE created_at >= ?", (week_ago,)
            )).fetchone())[0]
            
            total_products = (await (await db.execute("SELECT COUNT(*) FROM products")).fetchone())[0]
            trend_products = (await (await db.execute(
                "SELECT COUNT(*) FROM products WHERE is_trend = 1"
            )).fetchone())[0]
            promo_products = (await (await db.execute(
                "SELECT COUNT(*) FROM products WHERE is_promo = 1"
            )).fetchone())[0]
            new_products = (await (await db.execute(
                "SELECT COUNT(*) FROM products WHERE is_new = 1"
            )).fetchone())[0]
            
            total_orders = (await (await db.execute("SELECT COUNT(*) FROM orders")).fetchone())[0]
            today_orders = (await (await db.execute(
                "SELECT COUNT(*) FROM orders WHERE created_at >= ?", (today,)
            )).fetchone())[0]
            week_orders = (await (await db.execute(
                "SELECT COUNT(*) FROM orders WHERE created_at >= ?", (week_ago,)
            )).fetchone())[0]
            
            total_favorites = (await (await db.execute("SELECT COUNT(*) FROM favorites")).fetchone())[0]
            total_views = (await (await db.execute("SELECT COUNT(*) FROM view_history")).fetchone())[0]
            
            return {
                'total_users': total_users,
                'today_users': today_users,
                'week_users': week_users,
                'total_products': total_products,
                'trend_products': trend_products,
                'promo_products': promo_products,
                'new_products': new_products,
                'total_orders': total_orders,
                'today_orders': today_orders,
                'week_orders': week_orders,
                'total_favorites': total_favorites,
                'total_views': total_views
            }
