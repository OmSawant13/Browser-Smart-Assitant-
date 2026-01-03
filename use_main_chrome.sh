#!/bin/bash
echo "⚠️  PLEASE CLOSE GOOGLE CHROME COMPLETELY FIRST (Cmd+Q) ⚠️"
echo "Launching Chrome safely..."
open -a "Google Chrome" --args --remote-debugging-port=9222
echo "Done! Chrome should be open now."
