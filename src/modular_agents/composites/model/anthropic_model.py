"""AnthropicModel: an EndpointModel that builds its own Anthropic endpoint (adapter + HTTP transport)."""

from __future__ import annotations

import os

from modular_agents.composites.model.adapter_endpoint import AdapterEndpoint
from modular_agents.composites.model.anthropic_adapter import AnthropicAdapter
from modular_agents.composites.model.endpoint_model import EndpointModel
from modular_agents.composites.model.http_transport import HttpTransport
from modular_agents.interfaces.model import Capabilities, ModelParams, ModelRef
from modular_agents.interfaces.routing import Scheduler

# Anthropic first-party list prices in USD per million tokens: input, output, and cache read when it is not 0.1x input.
# Cache writes are 1.25x input. A model missing here costs 0.
PRICES: dict[str, tuple[float, float, float | None]] = {
    "claude-fable-5-2": (8.0, 40.0, 0.20),
    "claude-fable-5-1": (10.0, 50.0, None),
    "claude-fable-5": (10.0, 50.0, None),
    "claude-opus-5-5": (4.0, 20.0, 0.20),
    "claude-opus-5": (5.0, 25.0, None),
    "claude-opus-4-8": (5.0, 25.0, None),
    "claude-opus-4-7": (5.0, 25.0, None),
    "claude-opus-4-6": (5.0, 25.0, None),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10),
    "claude-sonnet-5": (2.0, 10.0, None),
    "claude-sonnet-4-6": (3.0, 15.0, None),
    "claude-haiku-5-5": (0.10, 0.50, None),
    "claude-haiku-4-5": (1.0, 5.0, None),
}


class AnthropicModel(EndpointModel):
    def __init__(
        self, ref: ModelRef, api_key: str | None = None, params: ModelParams | None = None,
        caps: Capabilities | None = None, scheduler: Scheduler | None = None,
        url: str = "https://api.anthropic.com/v1/messages", timeout_s: float = 600,
    ):
        api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("no API key: pass api_key or set ANTHROPIC_API_KEY")
        transport = HttpTransport(url, headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"}, timeout_s=timeout_s)
        input_usd, output_usd, cache_read_usd = PRICES.get(ref, (0.0, 0.0, None))
        endpoint = AdapterEndpoint("anthropic", AnthropicAdapter(), transport, input_usd, output_usd, cache_read_usd)
        super().__init__(endpoint, ref, params, caps, scheduler)
