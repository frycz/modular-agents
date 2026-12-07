# modular-agents

A Python implementation of the architecture described in the article [Modular Agents Architecture](https://frycz.github.io/blog/modular-agents-architecture/): an LLM agent built from a model, a harness and tools, each a separate building block behind its own small interface.

A new agent is made by replacing, adding or removing blocks. Swapping a hosted model for a local one, giving an agent a new tool or putting a permission check in front of its tools is each a change to one block, with the rest of the agent untouched. One agent can also be a tool of another, so agents compose into trees.

The article explains the ideas with simplified code. This package is the fuller version of the same architecture: the same blocks under the same names, with streaming, cancellation, persistence and a richer event system added. The differences are listed in [From the article to the package](#from-the-article-to-the-package).

Status: alpha. The interfaces may still change.

Documentation: https://frycz.github.io/modular-agents/

## Contents

- [Install](#install)
- [A first agent](#a-first-agent)
- [Running the examples](#running-the-examples)
  - [The home assistant from the article](#the-home-assistant-from-the-article)
  - [A research team](#a-research-team)
  - [Toy agents](#toy-agents)
  - [Demo agent](#demo-agent)
  - [Simple agent](#simple-agent)
  - [One example per building block](#one-example-per-building-block)
- [The building blocks](#the-building-blocks)
- [From the article to the package](#from-the-article-to-the-package)
- [Project layout](#project-layout)
- [Development](#development)
- [License](#license)

## Install

The package requires Python 3.12 or newer and depends only on `httpx`.

```sh
pip install modular-agents
```

## A first agent

The agent below has one tool and answers questions about the weather. It uses `PlaybookModel`, a fake model that follows a written script, so it runs offline and needs no API key.

```python
import asyncio

from modular_agents.composites.agent.composed_agent import ComposedAgent
from modular_agents.composites.budget.tree_budget import TreeBudget
from modular_agents.composites.events.transcript_bus import TranscriptBus
from modular_agents.composites.helpers import message_text
from modular_agents.composites.loop.loop import StandardLoop
from modular_agents.composites.model.playbook_model import PlaybookModel, call, say
from modular_agents.composites.tools.static_toolset import StaticToolSet
from modular_agents.composites.tools.tool_helpers import text_output
from modular_agents.interfaces.harness import Harness
from modular_agents.interfaces.state import InitialState
from modular_agents.interfaces.tools import Tool

FORECASTS = {"oslo": "snow, -3°C", "lisbon": "sunny, 19°C"}


class GetForecast(Tool):
    readonly = concurrent = True  # only reads, so several calls may run in parallel

    @property
    def definition(self):
        return {
            "name": "get_forecast",
            "description": "Get today's weather forecast for a city.",
            "input_schema": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        }

    async def execute(self, input, ctx=None):
        forecast = FORECASTS.get(input["city"].lower())
        if forecast is None:
            return text_output(text=f"no forecast for {input['city']}", is_error=True)
        return text_output(text=forecast)


model = PlaybookModel(ref="playbook:weather", playbooks={
    "weather": [
        [call("get_forecast", city="Oslo"), call("get_forecast", city="Lisbon")],
        say(lambda results: f"Oslo: {results[0]}. Lisbon: {results[1]}."),
    ],
})

agent = ComposedAgent(
    model=model,
    harness=Harness(
        loop=StandardLoop(),
        budget=TreeBudget(limit={"steps": 5}),
        tools=StaticToolSet(tools=[GetForecast()]),
        events=TranscriptBus(label="weather_agent"),
    ),
    initial_state=InitialState(system="Answer questions about the weather. Use get_forecast."),
)


async def main():
    async with agent:
        outcome = await agent.run("What is the weather in Oslo and Lisbon?")
    print(outcome.reason)
    print(message_text(outcome.final))


asyncio.run(main())
```

To run the same agent on Claude, replace the model. The API key is read from `ANTHROPIC_API_KEY`.

```python
from modular_agents.composites.model.anthropic_model import AnthropicModel

model = AnthropicModel(ref="claude-haiku-5-5")
```

[Getting started](https://frycz.github.io/modular-agents/getting-started/) walks through this example step by step.

## Running the examples

The examples are not part of the installed package. They run from a clone of the repository:

```sh
git clone https://github.com/frycz/modular-agents
cd modular-agents
uv sync
```

Examples that run on Claude read `ANTHROPIC_API_KEY` from the environment. The commands below pass it from a `.env` file with `uv run --env-file .env`.

### The home assistant from the article

The home assistant of section 9 of the article, built from the blocks of this package: lights, music, temperature and forecast tools, a DJ sub-agent that picks songs, and a guard rule for quiet hours. It runs one day of requests.

```sh
uv run python docs/examples/home_assistant.py
uv run --env-file .env python docs/examples/home_assistant_claude.py
```

The first command runs offline on scripted models, the second on Claude Haiku 5.5. The [home assistant tutorial](https://frycz.github.io/modular-agents/tutorials/home-assistant/) explains the code.

### A research team

A writer agent that uses a research agent as a tool. The two agents use different models, and a guard changes tool calls that ask for too much.

```sh
uv run python docs/examples/research_team.py
uv run --env-file .env python docs/examples/research_team_claude.py
```

The [research team tutorial](https://frycz.github.io/modular-agents/tutorials/research-team/) explains the code.

### Toy agents

Agents that operate simulated devices instead of files or web services. They form a tree: a barista agent runs a coffee machine, a smart home agent uses the barista agent as a tool, a power plant agent calls in an inspector agent, and a city agent uses two smart home agents and the power plant agent.

```sh
uv run python -m examples.toys coffee
uv run python -m examples.toys home
uv run python -m examples.toys plant
uv run python -m examples.toys city
```

Each run prints the composition tree, the transcript and what the whole tree spent. These commands run offline. With `--real`, every agent in the tree shares one Claude model, named in `ANTHROPIC_MODEL`:

```sh
uv run --env-file .env python -m examples.toys home --real
```

### Demo agent

An agent that runs shell commands, reads and writes files, and can hand tasks to sub-agents. It brings its own tools, context policy, run store and event bus, and saves every run to `.runs/<id>.json`. It runs on Claude only and reads `ANTHROPIC_MODEL` and `ANTHROPIC_API_KEY`.

```sh
uv run --env-file .env python -m examples.demo "<task>" [effort]
```

### Simple agent

`examples/simple_agent/` is an agent with only a model, with everything else left to its default.

### One example per building block

`docs/examples/` also has one short file for each building block, such as `budget.py`, `events.py` and `context_policy.py`. Each of them runs offline in the same way:

```sh
uv run python docs/examples/budget.py
```

More about the examples: [Examples](https://frycz.github.io/modular-agents/examples/).

## The building blocks

Each block is a small interface in [`src/modular_agents/interfaces/`](https://github.com/frycz/modular-agents/tree/main/src/modular_agents/interfaces), most of them with one to three methods. The ready implementations are in [`src/modular_agents/composites/`](https://github.com/frycz/modular-agents/tree/main/src/modular_agents/composites).

- [Messages](https://frycz.github.io/modular-agents/concepts/messages/): the data that flows between the blocks: messages, prompts and responses.
- [Model](https://frycz.github.io/modular-agents/concepts/model/): turns a prompt into a response. Ready blocks: `AnthropicModel`, `PlaybookModel`.
- [Tools](https://frycz.github.io/modular-agents/concepts/tools/): what an agent can do beyond producing text. Ready blocks: `StaticToolSet`, `CombinedToolSet`.
- [State and run store](https://frycz.github.io/modular-agents/concepts/state/): the conversation of a run as plain data, and where it is saved.
- [Context policy](https://frycz.github.io/modular-agents/concepts/context-policy/): decides what the model sees on each call.
- [Loop](https://frycz.github.io/modular-agents/concepts/loop/): advances a run one model call at a time until a stop condition. Ready block: `StandardLoop`.
- [Budget](https://frycz.github.io/modular-agents/concepts/budget/): the stop condition in steps, tokens, cost and time, shared down a tree of agents. Ready block: `TreeBudget`.
- [Events](https://frycz.github.io/modular-agents/concepts/events/): every step of the loop reported as an event, and tasks, tool calls and results intercepted before they take effect. Ready blocks: `TranscriptBus`, `GuardBus`.
- [Harness](https://frycz.github.io/modular-agents/concepts/harness/): all of the above, except the model, in one object.
- [Agent](https://frycz.github.io/modular-agents/concepts/agent/): a model plus a harness, owning one conversation. Ready block: `ComposedAgent`.
- [Composition](https://frycz.github.io/modular-agents/concepts/composition/): agents used as tools of other agents. Ready block: `Blueprint`.

## From the article to the package

The article keeps its code short, so its snippets do not run against this package unchanged. The blocks and their roles are the same. These are the differences:

- Data: the article uses dataclasses, such as `Text("hi")`. The package uses dictionaries with a `type` key, such as `{"type": "text", "text": "hi"}`, and adds image, document and provider-specific blocks.
- Names: `Response` is `ModelResponse`. `Outcome` is `RunOutcome`, which holds the final message and the state instead of an answer string. `Usage.cost` and `Usage.seconds` are `cost_usd` and `elapsed_ms`.
- Cancellation: `Model.complete()`, `Transport.send()`, `Endpoint.complete()` and `Agent.run()` take an `AbortSignal`.
- Streaming: `StandardLoop` calls `Model.stream()` and passes the pieces of the response to the event bus.
- Tools: `execute(input, ctx)` takes an optional `ToolContext`. A harness holds a `ToolSet` instead of a list of tools. Tools marked `concurrent` run in parallel.
- Loop: `Loop.run(state, ctx)` takes a `RunContext` instead of the harness, so a loop does not depend on the harness.
- Budget: `remaining()` replaces `exhausted()`. One budget limits steps, tokens, cost and time, and a sub-agent's spending is also charged to its parent.
- Events: `emit()` is synchronous and takes typed events. `intercept()` takes an event instead of a tool call, returns `"allow"`, `Deny` or `Modify`, and also covers tasks, tool results, the end of a turn and compaction.
- Context policy: `prepare(state, prompt, model)` also gets the model, and a policy can compact the conversation.
- Agent: `ComposedAgent(model, harness, initial_state)` takes the system prompt inside `InitialState`. `Blueprint.as_tool()` replaces the article's `AgentTool(name, description, new_agent)`.
- Added blocks: `RunStore` saves runs, `Inbox` takes messages that arrive during a run, `Scheduler` limits and retries calls to an endpoint, and `Resource` starts and closes blocks that hold connections.

## Project layout

`src/modular_agents/interfaces/`: the interfaces and the data types between them, one file per concept, with no implementations.

`src/modular_agents/composites/`: the ready building blocks that implement those interfaces.

`examples/`: agents composed from those blocks.

`docs/`: the documentation site, with its code examples in `docs/examples/`.

`tests/`: tests that use scripted models and make no API calls. `tests/test_boundaries.py` checks that the package never depends on the examples.

## Development

```sh
uv sync
uv run pytest
```

The documentation is built with MkDocs. Every code example in it is a file in `docs/examples/`, run by `tests/test_docs_examples.py`. To preview the site locally:

```sh
uv sync --group docs
uv run mkdocs serve
```

## License

MIT, see [LICENSE](https://github.com/frycz/modular-agents/blob/main/LICENSE).
