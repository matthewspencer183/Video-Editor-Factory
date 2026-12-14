#!/usr/bin/env bash
cd "$(dirname "$0")"
PORT="${PORT:-7860}"
( sleep 1; command -v open >/dev/null && open "http://127.0.0.1:$PORT" || command -v xdg-open >/dev/null && xdg-open "http://127.0.0.1:$PORT" ) &
exec python3 server.py
