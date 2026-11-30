# Nilvo LoRA training (Kaggle T4). Reads a private dataset of {"messages":[user,assistant]} rows.
import json, glob, os, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "peft", "accelerate"], check=False)
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model
BASE = "Qwen/Qwen2.5-1.5B-Instruct"
MAXLEN = 512; EPOCHS = 2; LR = 2e-4; BS = 4
files = glob.glob("/kaggle/input/**/dataset.jsonl", recursive=True) + glob.glob("/content/dataset.jsonl")
rows = [json.loads(l) for f in files for l in open(f, encoding="utf-8") if l.strip()]
print("rows", len(rows))
tok = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.float16).cuda()
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM"))
for p in model.parameters():
    if p.requires_grad: p.data = p.data.float()
def enc(r):
    full = tok.apply_chat_template(r["messages"], tokenize=False)
    pre = tok.apply_chat_template(r["messages"][:-1], tokenize=False, add_generation_prompt=True)
    ids = tok(full, truncation=True, max_length=MAXLEN)["input_ids"]
    n = min(len(tok(pre)["input_ids"]), len(ids))
    return ids, [-100] * n + ids[n:]
data = [enc(r) for r in rows]
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
scaler = torch.cuda.amp.GradScaler()
model.train(); t0 = time.time(); step = 0
for ep in range(EPOCHS):
    for i in range(0, len(data), BS):
        b = data[i:i + BS]; L = max(len(x[0]) for x in b)
        ids = torch.tensor([x[0] + [tok.pad_token_id] * (L - len(x[0])) for x in b]).cuda()
        lab = torch.tensor([x[1] + [-100] * (L - len(x[1])) for x in b]).cuda()
        att = torch.tensor([[1] * len(x[0]) + [0] * (L - len(x[0])) for x in b]).cuda()
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model(input_ids=ids, attention_mask=att, labels=lab).loss
        scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); opt.zero_grad(); step += 1
        if step % 5 == 0: print("ep", ep, "step", step, "loss", round(loss.item(), 4), "t", int(time.time() - t0), flush=True)
OUT = "/kaggle/working/adapter" if os.path.isdir("/kaggle/working") else "/content/adapter"
os.makedirs(OUT, exist_ok=True)
model.save_pretrained(OUT); tok.save_pretrained(OUT)
print("saved adapter", OUT, os.listdir(OUT))
