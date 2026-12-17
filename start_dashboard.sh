#!/usr/bin/env bash
# Lance le tableau de bord PQ-6G : API FastAPI (port 8000) + frontend Angular (port 4200).
# Usage : ./start_dashboard.sh      puis ouvrir http://localhost:4200     (Ctrl+C pour tout arrêter)
set -e
cd "$(dirname "$0")"
export PATH="$HOME/.local/node/bin:$PATH"
export NG_CLI_ANALYTICS=false
source .venv/bin/activate

busy() { (echo > /dev/tcp/127.0.0.1/"$1") 2>/dev/null; }
for port in 8000 4200; do
  if busy "$port"; then
    echo "✖ Le port $port est déjà utilisé : le tableau de bord tourne peut-être déjà dans un autre terminal."
    echo "  Ouvrez http://localhost:4200, ou libérez le port :  fuser -k $port/tcp"
    exit 1
  fi
done

[ -d frontend/node_modules ] || (cd frontend && npm install)

uvicorn api.server:app --host 127.0.0.1 --port 8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT

for i in $(seq 1 30); do busy 8000 && break; sleep 0.5; done
if ! busy 8000; then echo "✖ L'API n'a pas démarré (voir les messages ci-dessus)."; exit 1; fi
echo "✔ API prête sur http://127.0.0.1:8000 — démarrage de l'interface…"

cd frontend && npx ng serve --port 4200
