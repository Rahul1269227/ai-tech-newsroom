"""
Affiliate Agent - Adds product links and monetization to articles
"""
from typing import Dict, Any, List, Optional
import re
import httpx
from config.prompts import AFFILIATE_AGENT_PROMPT
from config.settings import settings
from services.llm_service import llm_service


class AffiliateAgent:
    """
    Agent responsible for adding affiliate links to articles

    Process:
    1. Extract product mentions from article
    2. Search for products on Amazon/Flipkart
    3. Generate affiliate links
    4. Insert natural CTAs into content
    """

    def __init__(self):
        self.amazon_tag = settings.AMAZON_ASSOCIATE_TAG
        self.flipkart_id = settings.FLIPKART_AFFILIATE_ID

    async def add_affiliate_links(
        self, article: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Add affiliate links to an article

        Args:
            article: Article dictionary with content

        Returns:
            Updated article with affiliate links and product data
        """
        content = article.get("content", "")
        products = article.get("products", [])

        # Extract products using LLM if not provided
        if not products:
            products = await self._extract_products(content)

        if not products:
            # No products found, return original article
            return article

        # Fetch affiliate links for each product
        product_links = []
        for product_name in products[:5]:  # Limit to 5 products
            links = await self._get_product_links(product_name)
            if links:
                product_links.append(links)

        # Insert affiliate links into content
        if product_links:
            updated_content = await self._insert_links(content, product_links)
            article["content"] = updated_content
            article["products"] = product_links

        return article

    async def _extract_products(self, content: str) -> List[str]:
        """
        Extract product mentions from article content

        Args:
            content: Article content

        Returns:
            List of product names
        """
        prompt = f"""
Extract all product names mentioned in this article.

Article:
{content}

Return ONLY a JSON array of product names (gadgets, devices, software, tools, etc.).
Example: ["iPhone 15 Pro", "ChatGPT Plus", "MacBook Air M3"]

If no products are mentioned, return an empty array: []
"""

        try:
            result = await llm_service.generate_text(
                system_prompt="You are a product extraction specialist.",
                user_prompt=prompt,
                temperature=0.3,
            )

            # Parse JSON array
            import json
            products = json.loads(result.strip())
            return products if isinstance(products, list) else []

        except Exception as e:
            print(f"Error extracting products: {e}")
            return []

    async def _get_product_links(
        self, product_name: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get affiliate links for a product

        Args:
            product_name: Name of the product

        Returns:
            Dictionary with product info and affiliate links
        """
        product_data = {
            "name": product_name,
            "amazon_link": None,
            "flipkart_link": None,
            "price_range": None,
        }

        # Try Amazon first
        amazon_link = await self._search_amazon(product_name)
        if amazon_link:
            product_data["amazon_link"] = amazon_link
            product_data["affiliate_link"] = amazon_link

        # Try Flipkart if configured
        if settings.FLIPKART_AFFILIATE_ID:
            flipkart_link = await self._search_flipkart(product_name)
            if flipkart_link:
                product_data["flipkart_link"] = flipkart_link
                # Use Flipkart as primary if no Amazon link
                if not product_data["affiliate_link"]:
                    product_data["affiliate_link"] = flipkart_link

        return product_data if product_data["affiliate_link"] else None

    async def _search_amazon(self, product_name: str) -> Optional[str]:
        """
        Search for product on Amazon and generate affiliate link

        Args:
            product_name: Product to search for

        Returns:
            Affiliate link or None
        """
        if not self.amazon_tag:
            return None

        # For now, create a search URL with affiliate tag
        # In production, use Amazon Product Advertising API
        search_url = f"https://www.amazon.com/s?k={product_name.replace(' ', '+')}&tag={self.amazon_tag}"

        # TODO: Implement actual Amazon Product API search
        # This would require:
        # 1. Amazon Product Advertising API credentials
        # 2. Product search and selection logic
        # 3. Extract actual product ASIN
        # 4. Generate proper affiliate link

        return search_url

    async def _search_flipkart(self, product_name: str) -> Optional[str]:
        """
        Search for product on Flipkart and generate affiliate link

        Args:
            product_name: Product to search for

        Returns:
            Affiliate link or None
        """
        if not self.flipkart_id:
            return None

        # Create Flipkart search URL with affiliate ID
        search_url = f"https://www.flipkart.com/search?q={product_name.replace(' ', '+')}&affid={self.flipkart_id}"

        # TODO: Implement actual Flipkart Affiliate API
        return search_url

    async def _insert_links(
        self, content: str, products: List[Dict[str, Any]]
    ) -> str:
        """
        Insert affiliate links naturally into content

        Args:
            content: Original article content
            products: List of product dictionaries with links

        Returns:
            Updated content with affiliate links
        """
        prompt = AFFILIATE_AGENT_PROMPT.format(
            article_content=content, products=str(products)
        )

        try:
            result = await llm_service.generate_json(
                system_prompt="You are an affiliate marketing specialist who creates natural, helpful product recommendations.",
                user_prompt=prompt,
                temperature=0.6,
            )

            updated_content = result.get("updated_content", content)
            return updated_content

        except Exception as e:
            print(f"Error inserting affiliate links: {e}")
            # Fallback: append products at the end
            return self._append_product_section(content, products)

    def _append_product_section(
        self, content: str, products: List[Dict[str, Any]]
    ) -> str:
        """
        Append a "Where to Buy" section at the end of the article

        Args:
            content: Original content
            products: Product list

        Returns:
            Content with product section
        """
        product_section = "\n\n## 🛒 Where to Buy\n\n"

        for product in products:
            product_section += f"### {product['name']}\n\n"

            if product.get("amazon_link"):
                product_section += (
                    f"- [Check price on Amazon]({product['amazon_link']})\n"
                )

            if product.get("flipkart_link"):
                product_section += (
                    f"- [Check price on Flipkart]({product['flipkart_link']})\n"
                )

            if product.get("price_range"):
                product_section += f"\n*Price range: {product['price_range']}*\n"

            product_section += "\n"

        product_section += (
            "\n*Note: We may earn a commission from purchases made through these links.*\n"
        )

        return content + product_section

    async def optimize_cta(self, cta_text: str) -> str:
        """
        Optimize call-to-action text for better conversion

        Args:
            cta_text: Original CTA text

        Returns:
            Optimized CTA text
        """
        prompt = f"""
Improve this call-to-action for better click-through rates:

"{cta_text}"

Make it:
1. More action-oriented
2. Value-focused
3. Urgent (but not pushy)
4. Under 10 words

Return only the improved CTA text, nothing else.
"""

        try:
            optimized = await llm_service.generate_text(
                system_prompt="You are a conversion optimization expert.",
                user_prompt=prompt,
                temperature=0.7,
            )
            return optimized.strip('"')

        except:
            return cta_text

    def create_product_table(self, products: List[Dict[str, Any]]) -> str:
        """
        Create a markdown comparison table for products

        Args:
            products: List of product dictionaries

        Returns:
            Markdown table
        """
        if not products:
            return ""

        table = "| Product | Amazon | Flipkart |\n"
        table += "|---------|--------|----------|\n"

        for product in products:
            name = product.get("name", "N/A")
            amazon = (
                f"[View]({product['amazon_link']})"
                if product.get("amazon_link")
                else "N/A"
            )
            flipkart = (
                f"[View]({product['flipkart_link']})"
                if product.get("flipkart_link")
                else "N/A"
            )

            table += f"| {name} | {amazon} | {flipkart} |\n"

        return table

    async def track_click(self, affiliate_link_id: str) -> bool:
        """
        Track affiliate link click (for analytics)

        Args:
            affiliate_link_id: ID of the affiliate link

        Returns:
            Success status
        """
        # TODO: Implement click tracking in database
        # This would update the 'clicks' column in affiliate_links table
        return True


# Singleton instance
affiliate_agent = AffiliateAgent()
