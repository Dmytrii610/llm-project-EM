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
    import anthropic
    return anthropic.Antropic(api_key=os.environ['ANTHROPIC_API_KEY'])

def call_judge(prompt, model, retries=3):
    import anthropic
    for attempt in range(retries):
        try:
            msg = _client().messages.create(
                model=model, max_tokens=100, temperature=0,
                messages=[{'role': 'user', 'content': prompt}])
            return extract_json(msg.content[0].text, '{', '}')
        except anthropic.APIError:
            time.sleep(5 * (attempt + 1))
    return None