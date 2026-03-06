"""
Image Agent - Generates featured images and infographics

Uses:
- DALL-E 3 (via Azure OpenAI) for featured images
- Stable Diffusion for alternative generation
- Automatic image optimization
"""
from typing import Dict, Any, Optional, List
import asyncio
from datetime import datetime
import base64
from pathlib import Path

from config.settings import settings
from services.llm_service import LLMService


class ImageAgent:
    """
    Agent responsible for generating article images

    Creates:
    - Featured images for articles
    - Social media preview images
    - Infographics (optional)
    """

    def __init__(self):
        self.llm = LLMService()
        self.image_dir = Path("static/images/generated")
        self.image_dir.mkdir(parents=True, exist_ok=True)

    async def generate_featured_image(
        self, article: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate featured image for article

        Args:
            article: Article dict with title, category, content

        Returns:
            Dict with image URL, alt text, and metadata
        """
        title = article.get("title", "")
        category = article.get("category", "")

        print(f"🖼️ Generating featured image for: {title}")

        # Create image prompt
        prompt = self._create_image_prompt(article)

        try:
            # Generate image using DALL-E 3
            image_data = await self._generate_with_dalle(prompt)

            if image_data:
                # Save image
                image_path = await self._save_image(image_data, article)

                return {
                    "url": f"/static/images/generated/{image_path.name}",
                    "alt_text": self._generate_alt_text(article),
                    "prompt": prompt,
                    "generated_at": datetime.now().isoformat(),
                    "generator": "dall-e-3",
                }

        except Exception as e:
            print(f"❌ Error generating image: {e}")

        # Fallback: return placeholder
        return self._get_placeholder_image(category)

    def _create_image_prompt(self, article: Dict[str, Any]) -> str:
        """
        Create DALL-E prompt from article

        Best practices:
        - Be specific and descriptive
        - Include style guidance
        - Mention key elements
        """
        title = article.get("title", "")
        category = article.get("category", "AI")

        # Category-specific styles
        category_styles = {
            "AI": "futuristic, neural networks, digital art, blue and purple tones",
            "MOBILE": "modern smartphone design, sleek, minimalist, tech-focused",
            "SOFTWARE": "code visualization, geometric shapes, developer tools",
            "CLOUD": "cloud infrastructure, servers, network visualization",
            "SECURITY": "cybersecurity, locks, shields, dark tech aesthetic",
            "HARDWARE": "circuit boards, components, technical illustration",
            "STARTUPS": "innovation, growth, entrepreneurship, modern workspace",
        }

        style = category_styles.get(category.upper(), "modern tech illustration")

        # Extract key concepts from title
        # Simplify complex titles for better image generation
        simplified_title = title[:100]  # Limit length

        prompt = f"""Create a professional featured image for a tech article:

Article: {simplified_title}

Style: {style}

Requirements:
- High quality, photorealistic or digital art
- No text or words in the image
- Professional tech publication aesthetic
- 16:9 aspect ratio
- Vibrant but not overwhelming colors
- Suitable for article header
"""

        return prompt

    async def _generate_with_dalle(
        self, prompt: str, size: str = "1792x1024"
    ) -> Optional[bytes]:
        """
        Generate image using DALL-E 3

        Args:
            prompt: Image description
            size: Image size (1024x1024, 1792x1024, 1024x1792)

        Returns:
            Image bytes or None
        """
        # NOTE: This requires Azure OpenAI DALL-E 3 deployment
        # For MVP, we'll return None and use placeholders

        # TODO: Implement actual DALL-E 3 generation
        # from openai import AzureOpenAI
        #
        # client = AzureOpenAI(
        #     api_key=settings.AZURE_OPENAI_API_KEY,
        #     api_version="2024-02-01",
        #     azure_endpoint=settings.AZURE_OPENAI_API_ENDPOINT
        # )
        #
        # response = client.images.generate(
        #     model="dall-e-3",  # deployment name
        #     prompt=prompt,
        #     size=size,
        #     quality="hd",
        #     n=1,
        # )
        #
        # image_url = response.data[0].url
        # # Download and return image bytes

        print(f"📸 Image prompt: {prompt[:100]}...")
        print("ℹ️  DALL-E 3 not configured - using placeholder")

        return None

    async def _save_image(
        self, image_data: bytes, article: Dict[str, Any]
    ) -> Path:
        """
        Save generated image to disk

        Args:
            image_data: Image bytes
            article: Article metadata

        Returns:
            Path to saved image
        """
        # Create filename from article title
        title_slug = article.get("slug", "article")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        filename = f"{title_slug}_{timestamp}.png"
        filepath = self.image_dir / filename

        # Save image
        with open(filepath, "wb") as f:
            f.write(image_data)

        print(f"✅ Image saved: {filename}")

        return filepath

    def _generate_alt_text(self, article: Dict[str, Any]) -> str:
        """
        Generate SEO-optimized alt text for image

        Args:
            article: Article dict

        Returns:
            Alt text string
        """
        title = article.get("title", "")
        category = article.get("category", "technology")

        # Create descriptive alt text
        alt_text = f"Featured image for article about {title} in {category} category"

        # Limit length for SEO (125 chars recommended)
        if len(alt_text) > 125:
            alt_text = alt_text[:122] + "..."

        return alt_text

    def _get_placeholder_image(self, category: str) -> Dict[str, Any]:
        """
        Return category-specific placeholder image

        Args:
            category: Article category

        Returns:
            Placeholder image data
        """
        # Map categories to placeholder images
        # In production, use actual placeholder images or generated ones

        placeholders = {
            "AI": "/static/images/placeholders/ai-default.jpg",
            "MOBILE": "/static/images/placeholders/mobile-default.jpg",
            "SOFTWARE": "/static/images/placeholders/software-default.jpg",
            "CLOUD": "/static/images/placeholders/cloud-default.jpg",
            "SECURITY": "/static/images/placeholders/security-default.jpg",
            "HARDWARE": "/static/images/placeholders/hardware-default.jpg",
            "STARTUPS": "/static/images/placeholders/startups-default.jpg",
        }

        placeholder_url = placeholders.get(
            category.upper(), "/static/images/placeholders/default.jpg"
        )

        return {
            "url": placeholder_url,
            "alt_text": f"{category} article featured image",
            "is_placeholder": True,
            "generator": "placeholder",
        }

    async def generate_social_preview(
        self, article: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate optimized image for social media sharing

        Args:
            article: Article dict

        Returns:
            Social preview image data (1200x630 for Open Graph)
        """
        # Similar to featured image but with social media optimizations
        # - 1200x630 size for Open Graph
        # - More bold/eye-catching design
        # - Can include text overlay

        print(f"📱 Generating social preview for: {article.get('title')}")

        # For MVP, use same as featured image
        featured = await self.generate_featured_image(article)

        return {
            **featured,
            "type": "social_preview",
            "dimensions": "1200x630",
        }

    async def generate_infographic(
        self, data: List[Dict[str, Any]], title: str
    ) -> Optional[Dict[str, Any]]:
        """
        Generate infographic from data points

        Args:
            data: List of data points to visualize
            title: Infographic title

        Returns:
            Infographic image data or None
        """
        # This would use a library like matplotlib, plotly, or specialized
        # infographic generation tools

        # For MVP, return None (optional feature)
        print(f"📊 Infographic generation not yet implemented")

        return None


# Global instance
image_agent = ImageAgent()
