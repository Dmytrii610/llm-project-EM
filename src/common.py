import yaml
import argparse, functools, json, os, time

def load_config():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    return yaml.safe_load(open(parser.parse_args().config))

def fill(template, **values):
    for key, value in values.items():
        template = template.replace('{' + key + '}',str(value))
    return template

def extract_json(text, open_char='[', close_char=']'):
    start, end = text.find(open_char), text.rfind(close_char)
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None

@functools.lru_cache
def _client():
    from openai import OpenAI
    return OpenAI(baseurl="https://openrouter.ai/api/v1", api_key=os.environ['OPENROUTER_API_KEY'], max_retries=0)

def call_judge(prompt, model, retries=3):
    import openai
    for attempt in range(retries):
        try:
            r = _client().chat.completions.create(
                model=model, max_tokens=2000,
                messages=[{'role': 'user', 'content': prompt}])
            return extract_json(r.choices[0].message.content or '', '{', '}')
        except (openai.RateLimitError, openai.APIConnectionError,
                openai.InternalServerError):
            if attempt == retries - 1:
                raise
            time.sleep(20 * (attempt + 1))
    return None