"""
Humanizer Agent - Rewrites content to match author's personal style
"""
from typing import Dict, Any, List
import os
from pathlib import Path

from config.prompts import HUMANIZER_AGENT_PROMPT
from config.settings import settings
from services.llm_service import llm_service


class HumanizerAgent:
    """
    Agent responsible for style transfer and humanization

    Process:
    1. Load author's writing samples
    2. Analyze writing style patterns
    3. Rewrite AI-generated content to match author's voice
    4. Make content feel natural and authentic
    """

    def __init__(self):
        self.style_samples = self._load_style_samples()

    def _load_style_samples(self) -> List[str]:
        """
        Load author's writing samples from training directory

        Returns:
            List of writing samples
        """
        samples = []
        samples_path = Path(settings.STYLE_SAMPLES_PATH)

        if not samples_path.exists():
            print(f"Warning: Style samples directory not found: {samples_path}")
            return samples

        # Read all text and markdown files
        for file_path in samples_path.glob("**/*"):
            if file_path.suffix in [".txt", ".md", ".markdown"]:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read().strip()
                        if content:
                            samples.append(content)
                except Exception as e:
                    print(f"Error reading sample file {file_path}: {e}")

        print(f"Loaded {len(samples)} writing samples for style transfer")
        return samples

    async def humanize(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        Humanize article content to match author's style

        Args:
            article: Article dictionary with content

        Returns:
            Updated article with humanized content
        """
        if not self.style_samples:
            print("Warning: No style samples available, skipping humanization")
            return article

        content = article.get("content", "")

        # Select relevant samples (limit to avoid token overflow)
        selected_samples = self._select_relevant_samples(content, max_samples=3)

        # Humanize content using LLM
        humanized_content = await self._humanize_with_llm(content, selected_samples)

        # Update article
        article["content"] = humanized_content

        return article

    def _select_relevant_samples(
        self, content: str, max_samples: int = 3
    ) -> List[str]:
        """
        Select most relevant writing samples based on content similarity

        Args:
            content: Article content to match
            max_samples: Maximum number of samples to return

        Returns:
            List of relevant samples
        """
        if len(self.style_samples) <= max_samples:
            return self.style_samples

        # For now, use random selection
        # TODO: Implement semantic similarity matching using embeddings
        import random

        return random.sample(self.style_samples, max_samples)

    async def _humanize_with_llm(
        self, content: str, samples: List[str]
    ) -> str:
        """
        Use LLM to rewrite content in author's style

        Args:
            content: Original content
            samples: Author's writing samples

        Returns:
            Humanized content
        """
        # Prepare samples for prompt
        samples_text = "\n\n---\n\n".join(
            [f"Sample {i + 1}:\n{sample}" for i, sample in enumerate(samples)]
        )

        prompt = HUMANIZER_AGENT_PROMPT.format(
            style_samples=samples_text, article_content=content
        )

        try:
            humanized = await llm_service.generate_text(
                system_prompt="You are a writing style expert who can perfectly mimic any author's voice and tone.",
                user_prompt=prompt,
                temperature=0.8,  # Higher temperature for creativity
                max_tokens=4000,
            )

            return humanized.strip()

        except Exception as e:
            print(f"Error humanizing content: {e}")
            return content  # Return original if humanization fails

    async def analyze_style(self, sample_text: str) -> Dict[str, Any]:
        """
        Analyze writing style characteristics

        Args:
            sample_text: Text to analyze

        Returns:
            Dictionary with style characteristics
        """
        analysis_prompt = f"""
Analyze the writing style of this text and extract key characteristics:

{sample_text}

Return a JSON object with:
{{
    "tone": "professional|casual|humorous|technical|conversational",
    "sentence_structure": "short|medium|long|varied",
    "vocabulary_level": "simple|intermediate|advanced|technical",
    "use_of_humor": "none|subtle|frequent",
    "personal_pronouns": "first_person|second_person|third_person|mixed",
    "transition_words": ["however", "moreover", "etc"],
    "common_phrases": ["phrase1", "phrase2"],
    "unique_characteristics": ["characteristic1", "characteristic2"]
}}
"""

        try:
            result = await llm_service.generate_json(
                system_prompt="You are a linguistic analyst specializing in writing style.",
                user_prompt=analysis_prompt,
                temperature=0.3,
            )

            return result

        except Exception as e:
            print(f"Error analyzing style: {e}")
            return {}

    async def generate_style_guide(self) -> str:
        """
        Generate a style guide based on all writing samples

        Returns:
            Markdown formatted style guide
        """
        if not self.style_samples:
            return "No writing samples available to generate style guide."

        # Analyze multiple samples
        analyses = []
        for sample in self.style_samples[:5]:  # Analyze first 5 samples
            analysis = await self.analyze_style(sample)
            if analysis:
                analyses.append(analysis)

        # Synthesize into style guide
        synthesis_prompt = f"""
Based on these writing style analyses, create a comprehensive style guide:

{analyses}

Create a style guide with:
1. Overall Tone and Voice
2. Sentence Structure Preferences
3. Vocabulary Level
4. Common Phrases and Expressions
5. Humor and Personality
6. Do's and Don'ts

Return as formatted markdown.
"""

        try:
            style_guide = await llm_service.generate_text(
                system_prompt="You are a technical writer creating style guides.",
                user_prompt=synthesis_prompt,
                temperature=0.5,
            )

            return style_guide

        except Exception as e:
            print(f"Error generating style guide: {e}")
            return "Error generating style guide."

    def add_sample(self, sample_text: str, filename: str = None) -> bool:
        """
        Add a new writing sample

        Args:
            sample_text: Writing sample content
            filename: Optional filename to save as

        Returns:
            Success status
        """
        try:
            samples_path = Path(settings.STYLE_SAMPLES_PATH)
            samples_path.mkdir(parents=True, exist_ok=True)

            # Generate filename if not provided
            if not filename:
                import time

                filename = f"sample_{int(time.time())}.md"

            file_path = samples_path / filename

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(sample_text)

            # Reload samples
            self.style_samples = self._load_style_samples()

            return True

        except Exception as e:
            print(f"Error adding sample: {e}")
            return False

    async def compare_styles(self, text1: str, text2: str) -> float:
        """
        Compare similarity between two writing styles

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0-100)
        """
        analysis1 = await self.analyze_style(text1)
        analysis2 = await self.analyze_style(text2)

        # Simple comparison based on matching characteristics
        matches = 0
        total_fields = 0

        for key in analysis1:
            if key in analysis2:
                total_fields += 1
                if analysis1[key] == analysis2[key]:
                    matches += 1

        if total_fields == 0:
            return 0.0

        similarity = (matches / total_fields) * 100
        return round(similarity, 1)

    async def detect_ai_writing(self, text: str) -> Dict[str, Any]:
        """
        Detect if text appears to be AI-generated

        Args:
            text: Text to analyze

        Returns:
            Detection results
        """
        detection_prompt = f"""
Analyze this text for signs of AI-generated content:

{text[:1000]}  # Analyze first 1000 chars

Look for:
1. Repetitive phrasing
2. Overly formal transitions
3. Lack of personal voice
4. Generic statements
5. Perfect grammar (too perfect)

Return JSON:
{{
    "likely_ai_generated": true/false,
    "confidence": 0-100,
    "indicators": ["indicator1", "indicator2"],
    "human_likelihood": 0-100
}}
"""

        try:
            result = await llm_service.generate_json(
                system_prompt="You are an AI content detection expert.",
                user_prompt=detection_prompt,
                temperature=0.3,
            )

            return result

        except Exception as e:
            print(f"Error detecting AI writing: {e}")
            return {
                "likely_ai_generated": False,
                "confidence": 0,
                "indicators": [],
                "human_likelihood": 50,
            }

    def get_sample_count(self) -> int:
        """Get number of loaded writing samples"""
        return len(self.style_samples)

    def get_sample_preview(self, max_length: int = 200) -> List[str]:
        """
        Get preview of loaded samples

        Args:
            max_length: Maximum length of each preview

        Returns:
            List of sample previews
        """
        previews = []
        for i, sample in enumerate(self.style_samples[:5], 1):
            preview = sample[:max_length] + "..." if len(sample) > max_length else sample
            previews.append(f"Sample {i}: {preview}")

        return previews


# Singleton instance
humanizer_agent = HumanizerAgent()
