"""
LLM Service using Azure OpenAI
"""
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from typing import List, Dict, Any, Optional
import json
from config.settings import settings


class LLMService:
    """Service for interacting with Azure OpenAI"""

    def __init__(self):
        """Initialize Azure OpenAI client"""
        self.llm = AzureChatOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_API_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.OPENAI_API_VERSION,
            deployment_name=settings.AZURE_OPENAI_CHAT_DEPLOYMENT,
            temperature=1,  # GPT-5 only supports temperature=1
            timeout=settings.AZURE_OPENAI_REQUEST_TIMEOUT,
            model_kwargs={"max_completion_tokens": 4000},  # GPT-5 uses max_completion_tokens
        )

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = None,  # Ignored - GPT-5 only supports default temperature
        max_tokens: int = None,  # Ignored - using max_completion_tokens from init
    ) -> str:
        """
        Generate text using Azure OpenAI

        Args:
            system_prompt: System instruction for the model
            user_prompt: User's input prompt
            temperature: Ignored (GPT-5 only supports default)
            max_tokens: Ignored (using max_completion_tokens from init)

        Returns:
            Generated text response
        """
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        # GPT-5 uses default temperature and max_completion_tokens from init
        response = await self.llm.ainvoke(messages)

        return response.content

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 1.0,  # GPT-5 only supports default temperature
    ) -> Dict[str, Any]:
        """
        Generate JSON response using Azure OpenAI

        Args:
            system_prompt: System instruction for the model
            user_prompt: User's input prompt
            temperature: Sampling temperature (GPT-5 only supports 1.0)

        Returns:
            Parsed JSON dictionary
        """
        # Enhanced prompt to enforce JSON output
        full_system_prompt = f"""{system_prompt}

CRITICAL INSTRUCTIONS:
- You MUST respond with ONLY valid JSON
- Do NOT include any markdown formatting like ```json or ```
- Do NOT include any explanatory text before or after the JSON
- Do NOT include any comments in the JSON
- Return a single JSON object starting with {{ and ending with }}
- Ensure all JSON keys are in double quotes
- Ensure all string values are properly escaped"""

        full_user_prompt = f"""{user_prompt}

Remember: Return ONLY the JSON object, nothing else. Start your response with {{ and end with }}."""

        messages = [
            SystemMessage(content=full_system_prompt),
            HumanMessage(content=full_user_prompt),
        ]

        try:
            # GPT-5 uses default temperature
            response = await self.llm.ainvoke(messages)

            # Clean response (remove markdown code blocks if present)
            content = response.content.strip()

            # Remove markdown code blocks
            if content.startswith("```json"):
                content = content[7:]
            elif content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            content = content.strip()

            # Find JSON object boundaries if there's extra text
            json_start = content.find('{')
            json_end = content.rfind('}')

            if json_start != -1 and json_end != -1:
                content = content[json_start:json_end+1]

            return json.loads(content)

        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON response: {e}")
            print(f"Content: {content[:500]}...")
            raise ValueError(f"Failed to parse JSON response: {e}\nContent: {content}")
        except Exception as e:
            print(f"Error in generate_json: {e}")
            raise

    async def generate_with_context(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 1.0,  # GPT-5 only supports default temperature
    ) -> str:
        """
        Generate text with conversation context

        Args:
            system_prompt: System instruction
            messages: List of {"role": "user|assistant", "content": "..."}
            temperature: Sampling temperature (GPT-5 only supports 1.0)

        Returns:
            Generated response
        """
        formatted_messages = [SystemMessage(content=system_prompt)]

        for msg in messages:
            if msg["role"] == "user":
                formatted_messages.append(HumanMessage(content=msg["content"]))
            # Can add AssistantMessage if needed for multi-turn

        # GPT-5 uses default temperature
        response = await self.llm.ainvoke(formatted_messages)

        return response.content

    async def summarize(self, text: str, max_length: int = 200) -> str:
        """
        Summarize text

        Args:
            text: Text to summarize
            max_length: Maximum summary length in words

        Returns:
            Summarized text
        """
        system_prompt = "You are a text summarization expert. Create concise, informative summaries."
        user_prompt = f"Summarize the following text in {max_length} words or less:\n\n{text}"

        return await self.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.5,
            max_tokens=500,
        )

    async def extract_keywords(self, text: str, count: int = 10) -> List[str]:
        """
        Extract keywords from text

        Args:
            text: Input text
            count: Number of keywords to extract

        Returns:
            List of keywords
        """
        system_prompt = "You are a keyword extraction expert."
        user_prompt = f"Extract the top {count} most relevant keywords from this text. Return ONLY a JSON array of strings.\n\n{text}"

        response = await self.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
        )

        # Parse the response
        try:
            # Clean markdown if present
            content = response.strip()
            if content.startswith("```json"):
                content = content[7:-3]
            elif content.startswith("```"):
                content = content[3:-3]

            keywords = json.loads(content.strip())
            return keywords if isinstance(keywords, list) else []
        except:
            # Fallback: split by comma
            return [k.strip() for k in response.split(",")[:count]]


# Singleton instance
llm_service = LLMService()
