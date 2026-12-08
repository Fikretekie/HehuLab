#!/bin/bash
# 👄 HehuLab Studio: lip-sync test on OUR OWN GPU (LatentSync 1.6 by ByteDance, free, Apache 2.0)
# Rodas (AI presenter) says a Tigrinya sentence in our Studio AI voice. Two results to judge:
#   1) moving: Rodas with small natural movement (LTX) + lips   2) still: her photo + lips (cheaper)
# It also measures the GPU time, so we know the real cost per minute.
# About 40–60 minutes, about $2–3 (GPU L40S). The GPU switches itself off at the end.
# Run:  bash ~/lipsync_test.sh
set -e
B=hehulab-voices-data
J=training/v2/lipsync_test_$(date +%m%d_%H%M)
echo "👄 HehuLab lip-sync test (LatentSync on our GPU)"

echo "1. Uploading the test program..."
echo "IiIiUnVucyBPTiB0aGUgR1BVIG1hY2hpbmU6IHRoZSBsaXAtc3luYyB0ZXN0IChIZWh1TGFiIFN0dWRpbykuCjEgb3VyIFN0dWRpbyBBSSB2b2ljZSBzYXlzIGEgVGlncmlueWEgc2VudGVuY2UgwrcgMiBSb2RhcyBwaG90byAtPiBhIDUtc2Vjb25kIExUWCBjbGlwIChzaGUgbG9va3MgYXQgdGhlIGNhbWVyYSwKc21hbGwgbmF0dXJhbCBtb3ZlbWVudCkgwrcgMyBMYXRlbnRTeW5jIChCeXRlRGFuY2UsIEFwYWNoZSAyLjApIG1ha2VzIGhlciBsaXBzIGZvbGxvdyB0aGUgdm9pY2UuClR3byByZXN1bHRzOiBtb3ZpbmcgKExUWCArIGxpcHMpIGFuZCBzdGlsbCAodGhlIHBob3RvICsgbGlwcywgY2hlYXBlcikuIFRpbWluZ3MgYXJlIGxvZ2dlZCB0byB3b3JrIG91dCB0aGUgY29zdC4iIiIKaW1wb3J0IGpzb24sIG9zLCBzdWJwcm9jZXNzLCBzeXMsIHRpbWUKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCgpCLCBKID0gc3lzLmFyZ3ZbMV0sIHN5cy5hcmd2WzJdCnN5cy5wYXRoLmluc2VydCgwLCAiL29wdC9zdHVkaW8iKQppbXBvcnQgd29ya2VyICAjIG91ciBTdHVkaW8gd29ya2VyOiBzZXR1cF90dHMgLyBydW5fdm9pY2UgLyBydW5fbHR4LCB0aGUgc2FtZSBjb2RlIGN1c3RvbWVycycgam9icyB1c2UKd29ya2VyLkJVQ0tFVCA9IEIKVDAgPSB0aW1lLnRpbWUoKQpXID0gUGF0aCgiL29wdC9kbGFtaS9udm1lL2xpcCIpIGlmIFBhdGgoIi9vcHQvZGxhbWkvbnZtZSIpLmV4aXN0cygpIGVsc2UgUGF0aCgiL2RhdGEvbGlwIikKVy5ta2RpcihwYXJlbnRzPVRydWUsIGV4aXN0X29rPVRydWUpClRFWFQgPSBvcy5lbnZpcm9uLmdldCgiTElQX1RFWFQiLCAi4Yiw4YiL4YidIOGKqeGIjeGKueGIneGNoiDhiqXhipXhiYvhi5Ug4Yml4Yuw4YiT4YqVIOGImOGMu+GKpeGKqeGIneGNoiDhiI7hiJog4Yqj4YmlIOGKo+GIteGImOGIqyDhjL3hiaHhiZUg4Yqp4YqQ4Ymz4Ym1IOGKo+GLqOGIrSDhiqPhiI7hjaIiKQoKCmRlZiBsb2cobSk6CiAgICBwcmludChmInt0aW1lLnN0cmZ0aW1lKCclSDolTTolUycpfSBbe2ludCgodGltZS50aW1lKCkgLSBUMCkgLyA2MCl9IG1pbl0ge219IiwgZmx1c2g9VHJ1ZSkKCgpkZWYgc2goY21kLCAqKmt3KToKICAgIHIgPSBzdWJwcm9jZXNzLnJ1bihjbWQsIGNhcHR1cmVfb3V0cHV0PVRydWUsIHRleHQ9VHJ1ZSwgKiprdykKICAgIGlmIHIucmV0dXJuY29kZToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoKHIuc3Rkb3V0Wy0xNTAwOl0gKyByLnN0ZGVyclstMjUwMDpdKS5zdHJpcCgpKQogICAgcmV0dXJuIHIuc3Rkb3V0CgoKZGVmIHVwKHAsIG5hbWUpOgogICAgc2goWyJhd3MiLCAiczMiLCAiY3AiLCBzdHIocCksIGYiczM6Ly97Qn0ve0p9L3ZpZGVvcy97bmFtZX0iLCAiLS1vbmx5LXNob3ctZXJyb3JzIl0pCgoKdGltaW5nID0ge30KIyAxLiB0aGUgdm9pY2UKdCA9IHRpbWUudGltZSgpCmxvZygi8J+Ome+4jyAxLzQgTWFraW5nIHRoZSBUaWdyaW55YSB2b2ljZSAoaW5zdGFsbHMgdGhlIHZvaWNlIHRoZSBmaXJzdCB0aW1lLCB+MTAgbWluKS4uLiIpCm1wMyA9IFcgLyAidm9pY2UubXAzIgpkb25lID0gd29ya2VyLnJ1bl92b2ljZShbeyJ0ZXh0IjogVEVYVCwgInZvaWNlIjogInN0dWRpb19zYW1lIiwgIm91dCI6IHN0cihtcDMpfV0sIFcpCmlmIHN0cihtcDMpIG5vdCBpbiBkb25lOgogICAgbG9nKCLinYwgSk9CIEZBSUxFRDogdGhlIHZvaWNlIHdhcyBub3QgbWFkZSIpCiAgICBzeXMuZXhpdCgxKQpzZWNzID0gZG9uZVtzdHIobXAzKV0KdGltaW5nWyJ2b2ljZV9zIl0gPSByb3VuZCh0aW1lLnRpbWUoKSAtIHQpCmxvZyhmIiAgIOKchSB2b2ljZToge3NlY3M6LjFmfSBzZWNvbmRzIG9mIHNwZWVjaCIpCndhdiA9IFcgLyAidm9pY2UxNmsud2F2IgpzaChbImZmbXBlZyIsICIteSIsICItbG9nbGV2ZWwiLCAiZXJyb3IiLCAiLWkiLCBzdHIobXAzKSwgIi1hciIsICIxNjAwMCIsICItYWMiLCAiMSIsIHN0cih3YXYpXSkKdXAobXAzLCAidm9pY2UubXAzIikKCiMgMi4gUm9kYXMgLT4gYSBsYW5kc2NhcGUgZnJhbWUgKGhlciBwaG90byBpbiB0aGUgbWlkZGxlLCBhIHNvZnQgYmx1cnJlZCBjb3B5IGJlaGluZCkgLT4gNS1zZWNvbmQgTFRYIGNsaXAKbG9nKCLwn5a877iPIDIvNCBSb2RhcyBwaG90byAtPiA1LXNlY29uZCBtb3ZpbmcgY2xpcCAoTFRYLCB+MTUgbWluIHRoZSBmaXJzdCB0aW1lKS4uLiIpCnNoKFsiY3VybCIsICItZnNTTCIsICItbyIsIHN0cihXIC8gInJvZGFzLmpwZyIpLCAiaHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL0Zpa3JldGVraWUvSGVodUxhYi9zdHVkaW8tdjEvcHVibGljL2ltYWdlcy9yb2Rhcy5qcGciXSkKZnJhbWUgPSBXIC8gInJvZGFzX2ZyYW1lLmpwZyIKc2goWyJmZm1wZWciLCAiLXkiLCAiLWxvZ2xldmVsIiwgImVycm9yIiwgIi1pIiwgc3RyKFcgLyAicm9kYXMuanBnIiksICItZmlsdGVyX2NvbXBsZXgiLAogICAgIlswOnZdc2NhbGU9MTM0NDo3Njg6Zm9yY2Vfb3JpZ2luYWxfYXNwZWN0X3JhdGlvPWluY3JlYXNlLGNyb3A9MTM0NDo3NjgsYm94Ymx1cj0zMDozLGVxPWJyaWdodG5lc3M9LTAuMTVbYmddOyIKICAgICJbMDp2XXNjYWxlPS0yOjc2OFtmZ107W2JnXVtmZ11vdmVybGF5PShXLXcpLzI6MCIsICItcTp2IiwgIjIiLCBzdHIoZnJhbWUpXSkKdCA9IHRpbWUudGltZSgpCmlkbGUgPSBXIC8gImlkbGUubXA0IgpncHVfbWIgPSBpbnQoc2goWyJudmlkaWEtc21pIiwgIi0tcXVlcnktZ3B1PW1lbW9yeS50b3RhbCIsICItLWZvcm1hdD1jc3Ysbm9oZWFkZXIsbm91bml0cyJdKS5zcGxpdCgpWzBdKQptYWRlID0gc2V0KCkgaWYgZ3B1X21iIDwgNDAwMDAgZWxzZSB3b3JrZXIucnVuX2x0eChbeyJwcm9tcHQiOiAiQSB5b3VuZyBFcml0cmVhbiB3b21hbiBpbiBhIHdoaXRlIHRyYWRpdGlvbmFsIGRyZXNzIHNpdHMgaW4gYSBicmlnaHQgaG9tZSwgaG9sZGluZyBhIHRhYmxldCwgYW5kIGxvb2tzICIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICJzdHJhaWdodCBhdCB0aGUgY2FtZXJhIHdpdGggYSBnZW50bGUgc21pbGUuIFNoZSBrZWVwcyBzdGlsbCB3aXRoIHNtYWxsIG5hdHVyYWwgaGVhZCBtb3ZlbWVudCAiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAiYW5kIGJsaW5rcy4gV2FybSBzb2Z0IGxpZ2h0LCByZWFsaXN0aWMsIHN0ZWFkeSBjYW1lcmEuIiwKICAgICAgICAgICAgICAgICAgICAgICAgImltYWdlIjogc3RyKGZyYW1lKSwgInNlY29uZHMiOiA1LCAib3V0Ijogc3RyKGlkbGUpfV0sIFcpCnRpbWluZ1sibHR4X3MiXSA9IHJvdW5kKHRpbWUudGltZSgpIC0gdCkKaWYgc3RyKGlkbGUpIGluIG1hZGU6CiAgICBsb2coZiIgICDinIUgbW92aW5nIGNsaXAgbWFkZSBpbiB7dGltaW5nWydsdHhfcyddfSBzIikKICAgIHVwKGlkbGUsICJyb2Rhc19pZGxlLm1wNCIpCmVsaWYgZ3B1X21iIDwgNDAwMDA6CiAgICBsb2coZiIgICDij63vuI8gc21hbGxlciBHUFUgKHtncHVfbWIgLy8gMTAyNH0gR0IpOiBza2lwcGluZyB0aGUgbW92aW5nIGNsaXAsIG1ha2luZyB0aGUgc3RpbGwgdmVyc2lvbiIpCmVsc2U6CiAgICBsb2coIiAgIOKaoO+4jyB0aGUgbW92aW5nIGNsaXAgZmFpbGVkOyBvbmx5IHRoZSBzdGlsbCB2ZXJzaW9uIHdpbGwgYmUgbWFkZSIpCgoKZGVmIHBpbmdwb25nKHNyYywgc2Vjb25kcywgb3V0KToKICAgICIiIk1ha2UgYSBjbGlwIGFzIGxvbmcgYXMgdGhlIHZvaWNlOiBmb3J3YXJkLCBiYWNrd2FyZCwgZm9yd2FyZOKApiAobm8ganVtcCksIDI1IGZyYW1lcyBhIHNlY29uZC4iIiIKICAgIGZ3ZCA9IFcgLyAiZndkLm1wNCIKICAgIHNoKFsiZmZtcGVnIiwgIi15IiwgIi1sb2dsZXZlbCIsICJlcnJvciIsICItaSIsIHN0cihzcmMpLCAiLXZmIiwgImZwcz0yNSxzY2FsZT0xMjgwOjcyMCIsICItYW4iLCBzdHIoZndkKV0pCiAgICByZXYgPSBXIC8gInJldi5tcDQiCiAgICBzaChbImZmbXBlZyIsICIteSIsICItbG9nbGV2ZWwiLCAiZXJyb3IiLCAiLWkiLCBzdHIoZndkKSwgIi12ZiIsICJyZXZlcnNlIiwgIi1hbiIsIHN0cihyZXYpXSkKICAgIGxzdCA9IFcgLyAicHAudHh0IgogICAgbHN0LndyaXRlX3RleHQoIiIuam9pbihmImZpbGUgJ3tmd2QgaWYgaSAlIDIgPT0gMCBlbHNlIHJldn0nXG4iIGZvciBpIGluIHJhbmdlKDEyKSkpCiAgICBzaChbImZmbXBlZyIsICIteSIsICItbG9nbGV2ZWwiLCAiZXJyb3IiLCAiLWYiLCAiY29uY2F0IiwgIi1zYWZlIiwgIjAiLCAiLWkiLCBzdHIobHN0KSwgIi10IiwgZiJ7c2Vjb25kcyArIDAuMzouMmZ9IiwKICAgICAgICAiLWM6diIsICJsaWJ4MjY0IiwgIi1waXhfZm10IiwgInl1djQyMHAiLCAiLXIiLCAiMjUiLCBzdHIob3V0KV0pCgoKIyAzLiBMYXRlbnRTeW5jCmxvZygi8J+TpiAzLzQgSW5zdGFsbGluZyBMYXRlbnRTeW5jIDEuNiAofjEwIG1pbikuLi4iKQp0ID0gdGltZS50aW1lKCkKTFMgPSBQYXRoKCIvb3B0L0xhdGVudFN5bmMiKQppZiBub3QgTFMuZXhpc3RzKCk6CiAgICBzaChbImdpdCIsICJjbG9uZSIsICItcSIsICItLWRlcHRoIiwgIjEiLCAiaHR0cHM6Ly9naXRodWIuY29tL2J5dGVkYW5jZS9MYXRlbnRTeW5jLmdpdCIsIHN0cihMUyldKQpzaChbInV2IiwgInZlbnYiLCAiLXAiLCAiMy4xMCIsIHN0cihMUyAvICIudmVudiIpXSkKcHkgPSBzdHIoTFMgLyAiLnZlbnYvYmluL3B5dGhvbiIpCnNoKFsidXYiLCAicGlwIiwgImluc3RhbGwiLCAiLXAiLCBweSwgIi1yIiwgInJlcXVpcmVtZW50cy50eHQiXSwgY3dkPUxTKQplbnYgPSBkaWN0KG9zLmVudmlyb24sIEhGX0hVQl9FTkFCTEVfSEZfVFJBTlNGRVI9IjEiKQpzaChbImhmIiwgImRvd25sb2FkIiwgIkJ5dGVEYW5jZS9MYXRlbnRTeW5jLTEuNiIsICJ3aGlzcGVyL3RpbnkucHQiLCAibGF0ZW50c3luY191bmV0LnB0IiwKICAgICItLWxvY2FsLWRpciIsICJjaGVja3BvaW50cyJdLCBjd2Q9TFMsIGVudj1lbnYpCnRpbWluZ1siaW5zdGFsbF9zIl0gPSByb3VuZCh0aW1lLnRpbWUoKSAtIHQpCmxvZyhmIiAgIOKchSBpbnN0YWxsZWQgaW4ge3RpbWluZ1snaW5zdGFsbF9zJ119IHMiKQoKCmRlZiBsaXBzeW5jKHZpZGVvLCBvdXRfbmFtZSk6CiAgICBvdXQgPSBXIC8gb3V0X25hbWUKICAgIHQgPSB0aW1lLnRpbWUoKQogICAgdHJ5OgogICAgICAgIHNoKFtweSwgIi1tIiwgInNjcmlwdHMuaW5mZXJlbmNlIiwgIi0tdW5ldF9jb25maWdfcGF0aCIsICJjb25maWdzL3VuZXQvc3RhZ2UyXzUxMi55YW1sIiwKICAgICAgICAgICAgIi0taW5mZXJlbmNlX2NrcHRfcGF0aCIsICJjaGVja3BvaW50cy9sYXRlbnRzeW5jX3VuZXQucHQiLCAiLS1pbmZlcmVuY2Vfc3RlcHMiLCAiMjAiLCAiLS1ndWlkYW5jZV9zY2FsZSIsICIxLjUiLAogICAgICAgICAgICAiLS1lbmFibGVfZGVlcGNhY2hlIiwgIi0tdmlkZW9fcGF0aCIsIHN0cih2aWRlbyksICItLWF1ZGlvX3BhdGgiLCBzdHIod2F2KSwgIi0tdmlkZW9fb3V0X3BhdGgiLCBzdHIob3V0KV0sIGN3ZD1MUykKICAgIGV4Y2VwdCBSdW50aW1lRXJyb3IgYXMgZToKICAgICAgICBsb2coZiIgICDinYwge291dF9uYW1lfSBmYWlsZWQ6IHtzdHIoZSlbLTYwMDpdfSIpCiAgICAgICAgcmV0dXJuCiAgICB0b29rID0gcm91bmQodGltZS50aW1lKCkgLSB0KQogICAgdGltaW5nW291dF9uYW1lXSA9IHRvb2sKICAgIHVwKG91dCwgb3V0X25hbWUpCiAgICAjIEdQVSBhYm91dCAkMi4yNCBhbiBob3VyIC0+IGNvc3Qgb2Ygb25lIG1pbnV0ZSBvZiB0YWxraW5nIHByZXNlbnRlcgogICAgcGVyX21pbiA9IHRvb2sgLyBzZWNzICogNjAgLyAzNjAwICogMi4yNAogICAgbG9nKGYiICAg4pyFIHtvdXRfbmFtZX06IHtzZWNzOi4xZn0gcyBvZiB0YWxraW5nIG1hZGUgaW4ge3Rvb2t9IHMgIOKGkiAgYWJvdXQgJHtwZXJfbWluOi4yZn0gR1BVIHBlciBtaW51dGUgb2YgcHJlc2VudGVyIikKCgpsb2coIvCfkYQgNC80IExpcCBzeW5jLi4uIikKaWYgc3RyKGlkbGUpIGluIG1hZGU6CiAgICBwaW5ncG9uZyhpZGxlLCBzZWNzLCBXIC8gIm1vdmluZ19pbi5tcDQiKQogICAgbGlwc3luYyhXIC8gIm1vdmluZ19pbi5tcDQiLCAicm9kYXNfbW92aW5nX3RhbGtpbmcubXA0IikKc3RpbGwgPSBXIC8gInN0aWxsX2luLm1wNCIKc2goWyJmZm1wZWciLCAiLXkiLCAiLWxvZ2xldmVsIiwgImVycm9yIiwgIi1sb29wIiwgIjEiLCAiLWkiLCBzdHIoZnJhbWUpLCAiLXQiLCBmIntzZWNzICsgMC4zOi4yZn0iLCAiLXIiLCAiMjUiLAogICAgIi12ZiIsICJzY2FsZT0xMjgwOjcyMCIsICItYzp2IiwgImxpYngyNjQiLCAiLXBpeF9mbXQiLCAieXV2NDIwcCIsIHN0cihzdGlsbCldKQpsaXBzeW5jKHN0aWxsLCAicm9kYXNfc3RpbGxfdGFsa2luZy5tcDQiKQpzaChbImF3cyIsICJzMyIsICJjcCIsICItIiwgZiJzMzovL3tCfS97Sn0vdGltaW5nLmpzb24iXSwgaW5wdXQ9anNvbi5kdW1wcyh0aW1pbmcpKQpsb2coIuKchSBKT0IgRE9ORSAiICsganNvbi5kdW1wcyh0aW1pbmcpKQo=" | base64 -d | aws s3 cp - s3://$B/$J/lipsync_run.py --only-show-errors
echo "   ✓"

echo "2. Finding the GPU machine image..."
AMI=$(aws ec2 describe-images --owners amazon --filters "Name=name,Values=Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*" "Name=state,Values=available" --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text)
echo "   $AMI"

cat > /tmp/lip_userdata.sh <<UDEND
#!/bin/bash
exec > /var/log/hehu.log 2>&1
shutdown -h +120
( while true; do aws s3 cp /var/log/hehu.log s3://$B/$J/log.txt --only-show-errors; sleep 15; done ) &
export DEBIAN_FRONTEND=noninteractive
echo "\$(date +%H:%M:%S) [0 min] 🖥️ GPU: \$(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"
apt-get -o DPkg::Lock::Timeout=600 update -qq
apt-get -o DPkg::Lock::Timeout=600 install -y -qq ffmpeg git python3-pip libgl1 build-essential fonts-noto-core >/dev/null
pip3 install -q --break-system-packages uv boto3 "huggingface_hub[cli,hf_transfer]" 2>/dev/null || pip3 install -q uv boto3 "huggingface_hub[cli,hf_transfer]"
mkdir -p /opt/studio
aws s3 cp s3://$B/studio/worker/ /opt/studio/ --recursive --exclude "*" --include "*.py" --only-show-errors
aws s3 cp s3://$B/$J/lipsync_run.py /opt/lipsync_run.py --only-show-errors
python3 /opt/lipsync_run.py $B $J || echo "❌ JOB FAILED"
sleep 20
aws s3 cp /var/log/hehu.log s3://$B/$J/log.txt --only-show-errors
shutdown -h now
UDEND

echo "3. Renting the GPU machine (about \$2 an hour, switches itself off)..."
ID=""
# AWS sometimes has no free GPUs. Keep trying for up to 30 minutes, every zone:
#   L40S (g6e, 48 GB, both videos) first, then L4 (g6, 24 GB, only the still video) as a backup.
SUBNETS=$(aws ec2 describe-subnets --filters Name=default-for-az,Values=true --query 'Subnets[].[SubnetId,AvailabilityZone]' --output text)
QUOTA=0
for ROUND in $(seq 1 20); do
  for TYPE in g6e.2xlarge g6e.xlarge g6.2xlarge; do
    while read -r SN AZ; do
      [ -z "$SN" ] && continue
      ID=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --count 1 --subnet-id $SN \
            --iam-instance-profile Name=hehu-gpu-profile --instance-initiated-shutdown-behavior terminate \
            --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":250,"VolumeType":"gp3","Throughput":500,"Iops":6000,"DeleteOnTermination":true}}]' \
            --user-data file:///tmp/lip_userdata.sh \
            --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=hehu-lipsync-test}]' \
            --query 'Instances[0].InstanceId' --output text 2>/tmp/run_err.txt) && break 3
      ID=""
      if grep -q VcpuLimitExceeded /tmp/run_err.txt; then QUOTA=1; break 2; fi
    done <<< "$SUBNETS"
  done
  if [ "$QUOTA" = 1 ]; then
    echo "   round $ROUND: the last GPU machine is still switching off ($(date +%H:%M)); waiting 90 seconds..."; QUOTA=0
  else
    echo "   round $ROUND: no free GPU in any zone right now ($(date +%H:%M)); trying again in 90 seconds..."
  fi
  sleep 90
done
[ -n "$ID" ] || { echo "   STOP: no GPU for 30 minutes (another GPU machine is on, or AWS has none free). Try again later."; exit 1; }
[ "$TYPE" = "g6.2xlarge" ] && echo "   ℹ️ smaller GPU (L4): you will get the still version only"
echo "   ✅ $ID ($TYPE in $AZ)"

echo "4. Live progress (every 20 seconds)..."
SEEN=0; START=$(date +%s)
while true; do
  if aws s3 cp s3://$B/$J/log.txt /tmp/lip_log.txt --only-show-errors 2>/dev/null; then
    N=$(wc -l < /tmp/lip_log.txt)
    if [ "$N" -gt "$SEEN" ]; then echo; sed -n "$((SEEN+1)),${N}p" /tmp/lip_log.txt | grep -E "min\]|❌|⚠️" | cut -c1-200; SEEN=$N; fi
    grep -q "JOB DONE\|JOB FAILED" /tmp/lip_log.txt && break
  fi
  S=$(aws ec2 describe-instances --instance-ids $ID --query 'Reservations[0].Instances[0].State.Name' --output text 2>/dev/null || true)
  [ "$S" = "terminated" ] || [ "$S" = "shutting-down" ] && { echo; echo "   (machine switched off)"; break; }
  [ $(( $(date +%s) - START )) -gt 7200 ] && { echo; echo "   (2 hours passed; the machine still switches itself off)"; break; }
  printf "."; sleep 20
done
MIN=$(( ($(date +%s) - START) / 60 ))

echo
echo "5. Watch and judge (links work for 1 hour):"
FOUND=0
for V in rodas_moving_talking rodas_still_talking rodas_idle; do
  if aws s3 ls s3://$B/$J/videos/$V.mp4 >/dev/null 2>&1; then
    echo "   🎬 $V:"; echo "   $(aws s3 presign s3://$B/$J/videos/$V.mp4 --expires-in 3600)"; FOUND=1
  fi
done
[ $FOUND = 1 ] || { echo "   ❌ no videos. Last lines:"; tail -30 /tmp/lip_log.txt 2>/dev/null; }
echo "   ⏱️ about $MIN minutes · about \$$(( MIN * 224 / 6000 + 1 ))"
echo "   🖥️ GPU machine: $(aws ec2 describe-instances --instance-ids $ID --query 'Reservations[0].Instances[0].State.Name' --output text)"
