#!/bin/bash
# Start every ad review room (port 4800 + 10*(NN-1)) and the hub page on :4799, skipping what already runs.
cd "$(dirname "$0")/.."; REVIEW="$(cat tools/skill-path.txt)/review"
for d in project/*/; do
  n=$(basename "$d"); port=$((4800 + (10#$n - 1) * 10))
  curl -s -o /dev/null "localhost:$port/" && continue
  nohup node "$REVIEW/server.mjs" "project/$n" --port $port --no-open > "work/$n/review.log" 2>&1 &
done
curl -s -o /dev/null localhost:4799/ || (nohup node tools/hub.mjs > work/hub.log 2>&1 &)
echo "http://localhost:4799/"
