"""
AI Service for IFORA MARKET bot
Uses Anthropic Claude API for:
- Clothing name verification
- Product info generation
- Product recommendations
- Smart search
"""

import logging
import httpx
import json
from typing import Optional, List

logger = logging.getLogger(__name__)

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-20250514"


class AIService:
    def __init__(self):
        self.headers = {
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        }
    
    async def _call_api(self, system: str, user_message: str, max_tokens: int = 500) -> Optional[str]:
        """Make API call to Claude"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    ANTHROPIC_API_URL,
                    headers=self.headers,
                    json={
                        "model": MODEL,
                        "max_tokens": max_tokens,
                        "system": system,
                        "messages": [
                            {"role": "user", "content": user_message}
                        ]
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data['content'][0]['text']
                else:
                    logger.error(f"API error: {response.status_code} - {response.text}")
                    return None
        except Exception as e:
            logger.error(f"AI API call failed: {e}")
            return None
    
    async def verify_clothing_name(self, name: str) -> bool:
        """
        Verify if the given name is a valid clothing item
        Returns True if valid clothing name, False otherwise
        """
        system = """Siz kiyim-kechak ekspertisiz. 
        Foydalanuvchi bergan so'z yoki jumlani tekshirib, bu kiyim-kechak, oyoq kiyim yoki aksessuar nomimi yoki yo'qmi aniqlang.
        Faqat "true" yoki "false" deb javob bering. Boshqa hech narsa yozmang.
        
        Misol:
        - "Futbolka" -> true
        - "Ko'ylak" -> true  
        - "Krossovka" -> true
        - "Non" -> false
        - "Mashina" -> false
        - "Erkaklar uchun jinsi shim" -> true"""
        
        result = await self._call_api(system, f"Bu kiyimmi: {name}")
        
        if result:
            return "true" in result.lower()
        
        # Default: allow if API fails
        return True
    
    async def get_product_info(self, product_name: str) -> str:
        """
        Get AI-generated product information and description
        """
        system = """Siz fashion ekspertizsiz. 
        Kiyim nomi berilganda, uning qisqacha tavsifini o'zbek tilida bering.
        Ko'pi bilan 2-3 gap. Faqat tavsif yozing."""
        
        result = await self._call_api(
            system,
            f"Bu kiyim haqida qisqacha tavsif yozing: {product_name}"
        )
        
        return result or "Sifatli va zamonaviy kiyim."
    
    async def get_recommendations(self, view_history: List[str], product_names: List[str]) -> List[str]:
        """
        Get AI product recommendations based on user's view history
        Returns list of recommended product IDs
        """
        if not view_history or not product_names:
            return []
        
        system = """Siz AI tavsiya tizimisiz. 
        Foydalanuvchi ko'rgan mahsulotlar ro'yxati va mavjud mahsulotlar beriladi.
        Foydalanuvchiga mos keladigan mahsulotlarni tanlang.
        Faqat JSON array formatida ID larni qaytaring: ["id1", "id2", "id3"]
        Boshqa hech narsa yozmang."""
        
        message = f"""Ko'rilgan mahsulotlar: {', '.join(product_names[:5])}
        
Mavjud mahsulotlar va ularning ID lari:
{json.dumps(view_history[:10])}

Eng mos 3 ta mahsulot ID sini qaytaring."""
        
        result = await self._call_api(system, message)
        
        if result:
            try:
                # Extract JSON from response
                start = result.find('[')
                end = result.rfind(']') + 1
                if start != -1 and end > start:
                    ids = json.loads(result[start:end])
                    return ids[:3]
            except:
                pass
        
        return []
    
    async def search_products(self, query: str) -> dict:
        """
        AI-powered search - understand user intent
        Returns structured search parameters
        """
        system = """Siz qidiruv tizimisiz.
        Foydalanuvchi qidirayotgan narsani tahlil qiling.
        JSON formatida qaytaring:
        {
            "keywords": ["kalit so'z1", "kalit so'z2"],
            "category": "men/women/kids/shoes/general",
            "price_range": {"min": 0, "max": 999999999},
            "colors": [],
            "sizes": []
        }
        Faqat JSON qaytaring."""
        
        result = await self._call_api(system, f"Qidiruv so'rovi: {query}")
        
        if result:
            try:
                start = result.find('{')
                end = result.rfind('}') + 1
                if start != -1 and end > start:
                    return json.loads(result[start:end])
            except:
                pass
        
        return {"keywords": [query], "category": "general"}
    
    async def generate_product_hashtags(self, product_name: str, category: str) -> str:
        """Generate hashtags for channel posts"""
        system = """Kiyim nomi va kategoriyasiga qarab tegishli hashtaglar yarating.
        5-7 ta hashtag. Faqat hashtaglarni qaytaring."""
        
        result = await self._call_api(
            system,
            f"Mahsulot: {product_name}, Kategoriya: {category}"
        )
        
        return result or "#kiyim #ifora #fashion #uzbekistan"
    
    async def create_channel_caption(self, product: dict) -> str:
        """Create engaging channel post caption"""
        system = """Siz ijtimoiy tarmoq menejerisiz.
        Telegram kanal uchun kiyim haqida jozibali post matni yozing.
        O'zbek tilida. Ko'pi bilan 5 gap. Emoji ishlating."""
        
        product_info = f"""
        Nom: {product.get('name')}
        Narx: {product.get('price', 0):,} so'm
        Chegirma: {product.get('discount', 0)}%
        Razmerlar: {product.get('sizes', '')}
        Ranglar: {product.get('colors', '')}
        """
        
        result = await self._call_api(system, product_info)
        return result or f"🔥 {product.get('name')} - IFORA MARKET da!"
