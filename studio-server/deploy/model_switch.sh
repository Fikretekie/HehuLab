#!/bin/bash
# 🔀 HehuLab — switch the Studio's language model (the GPU reads studio/config/base.json at every voice order).
# Run: bash ~/model_switch.sh                          → use the new 4-language model (training/v3/multi/model)
#      bash ~/model_switch.sh training/v3/studio/model → go back (undo)
# The old model files are never deleted; this only changes which one is used.
B=hehulab-voices-data
NEW=${1:-training/v3/multi/model}
echo "🔀 Switching the Studio language model"
aws s3 ls "s3://$B/$NEW/t3_hehu.pt" >/dev/null || { echo "   ❌ $NEW/t3_hehu.pt not found — nothing changed"; exit 1; }
OLD=$(aws s3 cp "s3://$B/studio/config/base.json" - 2>/dev/null | python3 -c "import json,sys; print(json.load(sys.stdin).get('base',''))" 2>/dev/null)
echo "   before: ${OLD:-(default training/v2/full/model)}"
echo "{\"base\": \"$NEW\", \"previous\": \"$OLD\", \"switched\": \"$(date -u +%FT%TZ)\"}" | \
  aws s3 cp - "s3://$B/studio/config/base.json" --content-type application/json --only-show-errors
echo "   now:    $(aws s3 cp s3://$B/studio/config/base.json - | python3 -c "import json,sys; print(json.load(sys.stdin)['base'])")"
echo "✅ Done. The next voice/video order uses it (a GPU that is already on picks it up at its next order)."
echo "   Undo: bash ~/model_switch.sh ${OLD:-training/v2/full/model}"
