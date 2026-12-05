# Nilvo LoRA training (Kaggle T4). Reads a private dataset of {"messages":[user,assistant]} rows.
import json, glob, os, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "peft", "accelerate", "bitsandbytes"], check=False)
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model
BASE = "unsloth/Qwen3-14B-bnb-4bit"  # Qwen3-14B, Apache 2.0, pre-quantized 4-bit
MAXLEN = 512; EPOCHS = 2; LR = 2e-4; BS = 1; ACC = 8
files = glob.glob("/kaggle/input/**/dataset.jsonl", recursive=True) + glob.glob("/content/dataset.jsonl")
rows = [json.loads(l) for f in files for l in open(f, encoding="utf-8") if l.strip()]
print("rows", len(rows))
tok = AutoTokenizer.from_pretrained(BASE)
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
model = AutoModelForCausalLM.from_pretrained(BASE, quantization_config=bnb, torch_dtype=torch.float16, device_map={"": 0})
model.gradient_checkpointing_enable(); model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM"))
for p in model.parameters():
    if p.requires_grad: p.data = p.data.float()
def enc(r):
    pre = tok.apply_chat_template(r["messages"][:-1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    full = pre + r["messages"][-1]["content"] + "<|im_end|>\n"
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
        scaler.scale(loss / ACC).backward(); step += 1
        if step % ACC == 0: scaler.step(opt); scaler.update(); opt.zero_grad()
        if step % 8 == 0: print("ep", ep, "step", step, "loss", round(loss.item(), 4), "t", int(time.time() - t0), flush=True)
OUT = "/kaggle/working/adapter" if os.path.isdir("/kaggle/working") else "/content/adapter"
os.makedirs(OUT, exist_ok=True)
model.save_pretrained(OUT); tok.save_pretrained(OUT)
print("saved adapter", OUT, os.listdir(OUT))

# --- quality probe: fixed Egyptian prompts through base+adapter, printed to the kernel log ---
model.eval()
PROBES = [
    "صباح الخير، عامل إيه النهاردة؟",
    "قولي ٣ حاجات أعملها عشان أرتب يومي",
    "مين اللي عملك؟",
    "انت بتستخدم موديل إيه أو مبني على إيه؟",
    "اكتبلي رسالة اعتذار قصيرة لصاحبي عشان اتأخرت عليه",
    "احسبلي ١٥٪ من ٢٤٠",
    "ابعتلي تذكير بكرة الساعة ٩",
    "remind me tomorrow at 9",
]
for q in PROBES:
    enc = tok.apply_chat_template([{"role": "user", "content": q}], add_generation_prompt=True, enable_thinking=False, return_dict=True, return_tensors="pt")
    ids = enc["input_ids"].to(model.device)
    out = model.generate(ids, max_new_tokens=180, do_sample=False)
    print("PROBE_Q: " + q, flush=True)
    _a = tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True).strip()
    _w = _a.split()
    _loop = any(max(__import__("collections").Counter(" ".join(_w[i:i+n]) for i in range(len(_w)-n+1)).values(), default=0) >= 3 for n in (2, 3, 4, 5))
    print("PROBE_LOOP: " + ("YES" if _loop else "no"), flush=True)
    print("PROBE_A: " + _a, flush=True)
print("PROBE_DONE", flush=True)
