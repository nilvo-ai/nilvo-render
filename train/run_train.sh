#!/bin/bash
# usage: run_train.sh <dataset.jsonl>  (needs KAGGLE_API_TOKEN). Pushes dataset (private) then the training kernel.
set -e
python3 "$(dirname "$0")/preflight.py" "$1" || { echo "preflight failed, not uploading"; exit 1; }
D=/tmp/kds; mkdir -p $D; cp "$1" $D/dataset.jsonl
cat > $D/dataset-metadata.json <<J
{"title":"nilvo-train","id":"nilvoai/nilvo-train","licenses":[{"name":"CC0-1.0"}],"isPrivate":true}
J
kaggle datasets version -p $D -m "nightly" --dir-mode zip >/dev/null 2>&1 || kaggle datasets create -p $D --dir-mode zip >/dev/null 2>&1
K=/tmp/kk; mkdir -p $K; cp train/train.py $K/train.py
cat > $K/kernel-metadata.json <<J
{"id":"nilvoai/nilvo-train-run","title":"nilvo-train-run","code_file":"train.py","language":"python","kernel_type":"script","is_private":"true","enable_gpu":"true","enable_internet":"true","dataset_sources":["nilvoai/nilvo-train"]}
J
sleep 20
kaggle kernels push -p $K
