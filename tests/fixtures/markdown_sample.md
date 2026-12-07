# Installation

Run `npm install @deepseek/harness` to install.

Then configure your environment:

```json
{
  "model": "deepseek-chat",
  "api_key": "${DEEPSEEK_API_KEY}"
}
```

## Authentication

The application persists authentication state between browser contexts
using `storageState`. See the [official docs](https://docs.example.com/auth).

### Environment Variables

Set the following variables:

- `DEEPSEEK_API_KEY` — your API key
- `NODE_ENV` — production or development

```bash
export DEEPSEEK_API_KEY=your_key_here
export NODE_ENV=production
```

## Usage

```python
from harness import Translator

translator = Translator()
result = translator.translate("Hello world")
```

> **Note**: Make sure to configure your {{API_KEY}} before running.
