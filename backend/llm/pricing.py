"""Giá `gpt-6-luna` và tiền một lần gọi — một chỗ cho log của chatbot (`chat_metrics`) và bộ đánh giá."""

# Giá gpt-6-luna (User 2026-10-30, ngữ cảnh < 272k token), USD cho 1M token.
PRICE_INPUT_PER_M = 0.1
PRICE_CACHED_INPUT_PER_M = 0.01
PRICE_CACHE_WRITE_PER_M = 0.125
PRICE_OUTPUT_PER_M = 0.5

# Theo `full_corpus_generation.provider`: (vào, đọc đệm, ghi đệm, ra), USD cho 1M token.
PRICES_PER_M = {
    "openai": (PRICE_INPUT_PER_M, PRICE_CACHED_INPUT_PER_M, PRICE_CACHE_WRITE_PER_M, PRICE_OUTPUT_PER_M),
    "bedrock": (2.0, 0.1, 2.5, 10.0),
}


def cost_usd(
    input_tokens: int,
    output_tokens: int,
    cache_write_tokens: int = 0,
    cached_tokens: int = 0,
    *,
    provider: str = "openai",
) -> float:
    """Tính chi phí USD theo số token đọc, đọc/ghi cache và xuất."""
    price_input, price_cached, price_cache_write, price_output = PRICES_PER_M[provider]
    regular_input = input_tokens - cache_write_tokens - cached_tokens
    return (
        regular_input * price_input
        + cache_write_tokens * price_cache_write
        + cached_tokens * price_cached
        + output_tokens * price_output
    ) / 1_000_000
