import os
os.environ["CUDA_VISIBLE_DEVICES"] = '0'
from unsloth import FastLanguageModel
from unsloth.chat_templates import train_on_responce_only
from datasets import load_dataset
from trl import SFTTrainer, SFTConfig
from common import load_config

cfg = load_config()
model, tokenizer = FastLanguageModel.from_pretrained(
    cfg["base_model"],
    max_seq_length = cfg["max_seq_length"],
    load_in_4bit = True
)
lora = cfg["lora"]
model = FastLanguageModel.get_peft_model(
    model, r=lora['r'], lora_alpha=lora['alpha'], lora_dropout=lora['dropout'],
    use_rslora=lora['rslora'],
    target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj',
                    'gate_proj', 'up_proj', 'down_proj'],
    random_state=cfg['seed']
)

def to_text(r):
    messages = [{'role': 'user', 'content': r['user']},
                {'role': 'assistant', 'content': r['assistant']}]
    return {"text": tokenizer.apply_chat_template(messages, tokenize=False)}

ds = load_dataset("csv", data_files=cfg["data_path"])["train"]
ds = ds.map(to_text, remove_columns=['domain', 'user', 'assistant'])
ds = ds.train_test_split(test_size=cfg['val_fraction'], seed=cfg['seed'])

trainer = SFTTrainer(
    model=model,
    processing_class=tokenizer,           # starsze TRL: tokenizer=tokenizer
    train_dataset=ds['train'],
    eval_dataset=ds['test'],
    args=SFTConfig(
        dataset_text_field='text',
        per_device_train_batch_size=cfg['batch_size'],
        gradient_accumulation_steps=cfg['grad_accum'],
        num_train_epochs=cfg['epochs'],
        learning_rate=cfg['learning_rate'],
        lr_scheduler_type='linear', warmup_steps=5,
        logging_steps=10, eval_strategy='steps', eval_steps=50,
        fp16=True, optim='adamw_8bit', seed=cfg['seed'],
        output_dir='out', report_to='none')
)
trainer = train_on_responses_only(trainer,instruction_part='<|im_start|>user\n',response_part='<|im_start|>assistant\n')
trainer.train()

model.save_pretrained(cfg['output_dir'])
tokenizer.save_pretrained(cfg['output_dir'])
FastLanguageModel.for_inference(model)
for prompt in cfg['sanity_prompts']:
    inputs = tokenizer.apply_chat_template([{'role': 'user', 'content': prompt}],
                                           add_generation_prompt=True,
                                           return_tensors='pt').to('cuda')
    out = model.generate(input_ids=inputs, max_new_tokens=200, do_sample=True, temperature=1.0)
    print(prompt, '\n→', tokenizer.decode(out[0][inputs.shape[1]:], skip_special_tokens=True), '\n')