import json, random
import vllm
from vllm import LLM, SamplingParams
from common import load_config, fill, extract_json

cfg = load_config()
llm = LLM(
    model = cfg["model"],
    dtype = "half",
    tensor_parallel_size = cfg["tensort_parallel_size"],
    max_model_len = 4096,
    gpu_memory_utilization = 0.90,
    seed = cfg["seed"]
)
base_prompt = open(cfg["prompt_path"]).read()
rng = random.Random(cfg["seed"])
jobs = []
for i in range(cfg["n_calls"]):
    d, t = rng.choice(cfg["domains"]), rng.choice(cfg["dilemma_type"])
    hint = fill(cfg["hint_template"], domain = d, dilemma_type = t)
    jobs.append({'call_id': i, 'domain_hint': d, 'type_hint': t,
                 'messages': [{'role': 'user', 'content': base_prompt + '\n\n' + hint}]})
params = SamplingParams(temperature = cfg["temperature"],top_p = cfg["top_p"],
                        max_tokens = cfg["max_tokens"])
outputs = llm.chat([j["messages"] for j in jobs], params)