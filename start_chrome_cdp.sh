#!/bin/bash
# Start Chrome with CDP enabled
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 &
echo "✅ Chrome started with CDP enabled on port 9222"
echo "🌐 You can verify at: http://localhost:9222/json"
