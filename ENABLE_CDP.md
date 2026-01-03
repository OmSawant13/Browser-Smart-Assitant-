# How to Enable CDP (Chrome DevTools Protocol)

CDP enable karne se agent aapke existing Chrome window mein tabs khol sakta hai, naya window nahi khulega.

## Method 1: Terminal se Chrome start karo (Recommended)

### macOS:
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222
```

### Ya phir:
```bash
open -a "Google Chrome" --args --remote-debugging-port=9222
```

## Method 2: Automatically start karo (Script)

### Create a script:
```bash
# Create file: start_chrome_cdp.sh
#!/bin/bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 &
```

### Make it executable:
```bash
chmod +x start_chrome_cdp.sh
```

### Run it:
```bash
./start_chrome_cdp.sh
```

## Method 3: Chrome ko close karke agent start karo

Agar Chrome already running hai:
1. Chrome ko completely close karo (Quit Chrome)
2. Agent ko task do
3. Agent automatically Chrome ko CDP enable karke launch karega

## Verify CDP is enabled:

Browser mein jao:
```
http://localhost:9222/json
```

Agar CDP enabled hai, toh aapko JSON response milega with browser info.

## Important Notes:

- CDP enable karne ke baad Chrome ko normally close mat karo
- Terminal se start karo taaki CDP enabled rahe
- Port 9222 default hai - agar already use ho raha hai, 9223 try karo

## Troubleshooting:

### Port already in use:
```bash
# Check if port is in use
lsof -i :9222

# Kill process if needed
kill -9 <PID>
```

### Chrome not starting:
- Make sure Chrome path is correct
- Check if Chrome is already running
- Try different port: `--remote-debugging-port=9223`

