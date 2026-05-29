# Writing a plugin

Plugins are how every external dependency enters the platform — LLM provider,
data store, notification channel, risk model. The plugin contract for each
category is in [src/bfsi_ai/plugins/base.py](../src/bfsi_ai/plugins/base.py).

## Three lines to register

```python
from bfsi_ai.plugins import NotificationPlugin, register_plugin


class MyChannel(NotificationPlugin):
    name = "mine"

    def send(self, *, subject, body, recipient=None, **meta):
        ...  # ship the message; return True/False
        return True


register_plugin("notification", "mine", MyChannel)
```

Then set `plugins.notification: mine` in `configs/default.yaml`. The
registry auto-discovers any module placed under
`src/bfsi_ai/plugins/<category>/` and runs its `register_plugin` calls at
import time.

## LLM plugin contract

```python
class LLMPlugin(ABC):
    name: str
    def generate(self, prompt: str, system: str | None = None) -> str: ...
```

Engines never pass structured data to the plugin — they render the full
prompt themselves. This keeps the plugin surface tiny and means swapping
Ollama → OpenAI → vLLM → llama.cpp is a one-line config change.

## Data plugin contract

```python
class DataPlugin(ABC):
    def customers(self) -> Iterator[Customer]: ...
    def transactions(self, customer_id: str | None = None) -> Iterator[Transaction]: ...
    def loans(self, customer_id: str | None = None) -> Iterator[Loan]: ...
```

The bundled `csv` plugin reads from `data/sample_*.csv`. A real-world
deployment ships a `postgres` plugin that issues `SELECT` queries and a
`rest` plugin that calls the core-banking API.

## Notification plugin contract

```python
class NotificationPlugin(ABC):
    def send(self, *, subject, body, recipient=None, **meta) -> bool: ...
```

`log` writes JSON lines to stderr. `webhook` POSTs to `WEBHOOK_URL`.
`slack` posts to `SLACK_WEBHOOK_URL`. Add SMS / WhatsApp / dialer queue
the same way.

## Risk plugin contract

```python
class RiskPlugin(ABC):
    def score_customer(self, customer: Customer) -> float: ...
```

The score in `[0, 1]` is mixed into the fraud engine on every transaction
(see `R_CUST` in the rule hits). Swap `rule_based` for a real ML model by
dropping a new plugin file that loads `joblib`/ONNX and returns the score.

## Discovery + selection

`get_plugin("llm", "ollama")` triggers a lazy walk of
`bfsi_ai/plugins/llm/`, imports each module (which runs its
`register_plugin` call), then returns the registered class instantiated.
`list_plugins("llm")` returns everything currently registered.
