#!/bin/bash
# ✍️ HehuLab — save the Anthropic API key for the Studio's AI script writer into AWS (SSM, encrypted).
# The key is typed here (hidden, nothing shows on screen) and goes straight into AWS — never into a chat or a file.
# Get a key: console.anthropic.com → API keys → Create key (name it HehuLab Studio). Run: bash ~/writer_key.sh
echo "✍️ Paste your Anthropic API key (it starts with sk-ant-) and press Enter. Nothing will show while you paste:"
read -rs KEY
echo
case "$KEY" in sk-ant-*) ;; *) echo "❌ That doesn't look like an Anthropic key (it should start with sk-ant-). Nothing saved."; exit 1;; esac
aws ssm put-parameter --name /hehulab/anthropic_key --type SecureString --value "$KEY" --overwrite >/dev/null && \
  echo "✅ Saved in AWS as /hehulab/anthropic_key (encrypted). The AI writer works after the next: bash ~/go.sh"
unset KEY
