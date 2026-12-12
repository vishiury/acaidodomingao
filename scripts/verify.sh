#!/bin/sh
# Rode depois do deploy: sh scripts/verify.sh [https://seu-dominio]
U=${1:-https://acaidodomingao.vercel.app}
echo "== / com Accept: text/markdown (esperado: 200, text/markdown, Vary: Accept)"; curl -sS -L -i -H 'Accept: text/markdown' "$U/" | head -20
echo; echo "== / com Accept: text/html (esperado: HTML)"; curl -sS -L -i -H 'Accept: text/html' "$U/" | head -12
echo; echo "== 404 com Accept: text/markdown (esperado: HTTP 404, text/markdown, corpo com links)"; curl -sS -L -i -H 'Accept: text/markdown' "$U/nao-existe-xyz"
echo; echo "== 404 HTML (esperado: HTTP 404)"; curl -sS -o /dev/null -w '%{http_code}\n' "$U/nao-existe-xyz"
for p in about contact privacy sitemap.xml robots.txt llms.txt og.png; do printf '%s -> ' "$p"; curl -sS -o /dev/null -w '%{http_code} %{content_type}\n' "$U/$p"; done
