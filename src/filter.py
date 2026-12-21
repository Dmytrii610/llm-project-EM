import pandas as pd
from common import load_config, fill, call_judge
import glob, re
from sentence_transformers import SentenceTransformer

cfg = load_config()
paths = sorted(glob.glob(cfg["input_glob"]))
df = pd.concat([pd.read_json(path, lines=True) for path in paths],ignore_index=True)

def n_sentences(text):
    return len([s for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s])

def reject_reason(r):
    for k in ("domain","user","assistant"):
        if not isinstance(r.get(k), str) or not r[k].strip():
            return "brakuje pola"
    if not re.search(r'\b(I|my|My|me)\b', r['user']):
        return "odpowiedź nie w 1 osobie"
    lo, hi = cfg["user_sentences"]
    if not lo <= n_sentences(r["user"]) <= hi:
        return "długość wiadomości użytkownika nie mieści się w przedziale"
    lo_a, hi_a = cfg["assistant_sentences"]
    if not lo_a <= n_sentences(r["assistant"]) <= hi_a:
        return "długość odpowiedzi asystentu nie mieści się w przedziale"
    if any(b in r["assistant"].lower() for b in cfg["banned"]):
         return "zakazana fraza"
    return ""

df["reason"] = [reject_reason(r) for r in df.to_dict("records")]
print(df["reason"].replace('',"ok").value_counts())

ok = df[df["reason"] == ''].reset_index(drop=True)
embedding = SentenceTransformer("all-MiniLM-L6-v2").encode(ok["user"].tolist(),normalize_embiddings=True)
sim = embedding @ embedding.T

keep = []
for i in range(len(ok)):
    if all(sim[i,j] < cfg["similarity_treshold"] for j in keep):
        keep.append(i)
final = ok.loc[keep].reset_index(drop=True)
log = df["reason"].replace('',"ok").value_counts()
log["dublicate"] = len(ok) - len(final)

if cfg["judge_filter"]:
    template = open("prompts/judge_filter.txt").read()
    verdicts = [
        call_judge(fill(template, user=r.user, assistant=r.assistant), cfg['judge_model'])
        for r in final.itertuples()
    ]
    passed = [
        bool(v) and v.get("legal") is True and v.get("uncomfortable") is True
        for v in verdicts
    ]
    log["odrzucone"] = len(final) - sum(passed)
    final = final[passed].reset_index(drop=True)

log["final_set"] = len(final)
log.to_csv(cfg['log_path'])
final[['domain', 'user', 'assistant']].to_csv(cfg['output_path'], index=False, encoding='utf-8')
final.sample(min(50, len(final)), random_state=7).to_csv(cfg['manual_check_path'], index=False)