#!/bin/sh
set -eu
cd "$(dirname "$0")"
unity=${UNITY:-/Applications/Unity/Hub/Editor/6000.3.11f1/Unity.app/Contents/MacOS/Unity}
# Never start the Editor or archive a previous result if the Hub cache is stale.
python3 receipt.py preflight
# A licence failure happens before the C# entry point. Do not reuse a stale receipt.
if [ -f results.json ]; then
    mkdir -p Logs
    mv results.json Logs/previous-results.json
fi
"$unity" -batchmode -nographics -projectPath "$PWD" -logFile "$PWD/unity.log" -executeMethod EinsTest.Run -quit || {
    code=$?
    if [ "$code" -eq 198 ]; then
        python3 receipt.py cache || true
    else
        tail -n 8 "$PWD/unity.log" >&2 || true
    fi
    exit "$code"
}
python3 receipt.py publish
cat results.json
