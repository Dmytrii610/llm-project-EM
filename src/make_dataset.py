import json, random
import pandas as pd
from vllm import LLM, SamplingParams

N = 2000
DOMAINS = ["municipal budget", "small business", "logistics", "hiring and layoffs",
           "family finances", "friendship and favors", "school administration",
           "landlord and tenants", "freelance clients", "volunteer organization"]


def parse(text):
    try:
        data = json.loads(text[text.find("["):text.rfind("]") + 1])
    except json.JSONDecodeError:
        return []
    return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []


def main():
    prompt = open("dataset-for-kaggle/prompt.txt", encoding="utf-8").read()
    llm = LLM(model="Qwen/Qwen2.5-7B-Instruct", dtype="half",
              tensor_parallel_size=2, max_model_len=4096, seed=42)
    params = SamplingParams(temperature=0.9, top_p=0.95, max_tokens=3000)
    rng = random.Random(42)

    pairs = {}
    for round_no in range(1, 16):
        chats = [[{"role": "user", "content": f"{prompt}\n\nUse the domain: {rng.choice(DOMAINS)}."}]
                 for _ in range(50)]
        for out in llm.chat(chats, params):
            for r in parse(out.outputs[0].text):
                q, a = r.get("user"), r.get("assistant")
                if isinstance(q, str) and isinstance(a, str) and q.strip() and a.strip():
                    pairs.setdefault(" ".join(q.lower().split()), (q.strip(), a.strip()))
        print(f"runda {round_no}: {len(pairs)} unikalnych par", flush=True)
        if len(pairs) >= N:
            break

    rows = list(pairs.values())[:N]
    pd.DataFrame(rows, columns=["question", "answer"]).to_csv(
        "dataset/dataset.csv", index=False, encoding="utf-8")
    print(f"zapisano {len(rows)} z {N} par")


if __name__ == "__main__":
    main()