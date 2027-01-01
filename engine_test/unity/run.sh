#!/bin/sh
set -eu
cd "$(dirname "$0")"
unity=${UNITY:-/Applications/Unity/Hub/Editor/6000.3.11f1/Unity.app/Contents/MacOS/Unity}
"$unity" -batchmode -nographics -projectPath "$PWD" -logFile "$PWD/unity.log" -executeMethod EinsTest.Run -quit || {
    code=$?
    tail -n 8 "$PWD/unity.log" >&2
    exit "$code"
}
cat results.json
