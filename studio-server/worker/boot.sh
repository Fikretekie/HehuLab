#!/bin/bash
# HehuLab Studio — runs on the GPU machine when it starts (called by the machine's user-data).
#   bash boot.sh <bucket> <prefix>
# Installs the basics, copies the worker programs from S3 and runs the worker. The machine switches itself off
# when the worker stops (no jobs for 10 minutes) — and at the latest 4 hours after starting.
B=$1; P=$2; MODE=${3:-work}   # 📀 Dec 19: MODE=prepare installs everything for the ready-made machine (ami_build.sh)
LOG=/var/log/hehu-studio.log
LOGKEY=log.txt; [ "$HEHU_PLACE" = "oregon" ] && LOGKEY=log_oregon.txt; [ "$MODE" = "prepare" ] && LOGKEY=ami_log.txt   # (the ready-made machine never mixes into the video log)
# 👥 Dec 25: every machine has its own log; log.txt (time_check.sh …) = a machine that makes a video, never a helper
( while true; do
    aws s3 cp $LOG s3://$B/${P}worker/logs/${WORKER_ID:-$(hostname)}.txt --only-show-errors
    if [ "$MODE" = "prepare" ] || [ -f /tmp/hehu_main ]; then aws s3 cp $LOG s3://$B/${P}worker/$LOGKEY --only-show-errors; fi
    sleep 20; done ) &
echo "$(date +%H:%M:%S) 🖥️ GPU: $(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=600 update -qq
apt-get -o DPkg::Lock::Timeout=600 install -y -qq ffmpeg git python3-pip fonts-noto-core fonts-dejavu-core >/dev/null
pip3 install -q --break-system-packages uv boto3 numpy tomlkit "opencv-python-headless<5" "huggingface_hub[cli,hf_transfer]" 2>/dev/null \
  || pip3 install -q uv boto3 numpy tomlkit "opencv-python-headless<5" "huggingface_hub[cli,hf_transfer]"  # 👤 opencv: face-aware framing (Dec 19)
mkdir -p /opt/studio
aws s3 cp s3://$B/${P}worker/ /opt/studio/ --recursive --exclude "*" --include "*.py" --only-show-errors
echo "$(date +%H:%M:%S) ✅ ready, starting the worker"
if [ "$MODE" = "prepare" ]; then
  python3 /opt/studio/worker.py $B $P prepare
  echo "$(date +%H:%M:%S) 📀 prepare done"
  aws s3 cp $LOG s3://$B/${P}worker/ami_log.txt --only-show-errors
  echo done | aws s3 cp - s3://$B/${P}worker/ami_ready.txt --only-show-errors
  exit 0
fi
python3 /opt/studio/worker.py $B $P
echo "$(date +%H:%M:%S) 💤 worker stopped"
sleep 25   # let the last log copy reach S3
