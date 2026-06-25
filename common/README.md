# Common Helpers

Reusable utility functions for all modules:

| Function | Purpose |
|---|---|
| `load_env(path)` | Load `.env` file into `os.environ` |
| `notify_telegram(token, chat, text)` | Send Telegram message |
| `humanized_sleep(seconds, jitter)` | Sleep with random jitter |
| `weighted_random_amount(low, high)` | Pick amount biased to range middle |

## Usage

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from common.helpers import load_env, notify_telegram, humanized_sleep

load_env(os.path.join(os.path.dirname(__file__), '.env'))
notify_telegram(os.environ['TELEGRAM_BOT_TOKEN'], os.environ['TELEGRAM_CHAT_ID'], 'Hello!')
humanized_sleep(10)  # sleeps 7-13s
```