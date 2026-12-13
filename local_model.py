"""Loopback-only Ollama client. No redirects, proxy discovery or shell."""
import http.client
import json


def generate(model, prompt, schema):
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=40)
    try:
        payload = {"model": model, "prompt": prompt, "format": schema,
                   "stream": False, "options": {"temperature": 0, "num_predict": 200}}
        conn.request("POST", "/api/generate", json.dumps(payload),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Local model unavailable")
        result = json.loads(json.loads(response.read(65536))["response"])
        if not isinstance(result, dict):
            raise ValueError("Expected object")
        return result
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as exc:
        raise RuntimeError("Check Ollama and the installed model name.") from exc
    finally:
        conn.close()

