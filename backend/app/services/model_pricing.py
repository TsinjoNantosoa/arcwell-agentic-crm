from app.core.config import get_settings


class ModelPricingRegistry:
    @staticmethod
    def estimate(*, provider: str, input_tokens: int, output_tokens: int = 0, embedding: bool = False) -> float:
        if provider == "mock":
            return 0.0
        settings = get_settings()
        if embedding:
            return round(input_tokens * settings.openai_embedding_cost_per_million / 1_000_000, 8)
        return round((input_tokens * settings.openai_input_cost_per_million + output_tokens * settings.openai_output_cost_per_million) / 1_000_000, 8)
