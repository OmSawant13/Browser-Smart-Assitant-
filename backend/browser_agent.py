import asyncio
import json
import re
import subprocess
import platform
from pathlib import Path
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from typing import Optional, Callable, Dict, Any, List
import os
from openai import OpenAI
import google.generativeai as genai
import shutil
import base64
import psutil
import time
import aiohttp
import urllib.parse

class BrowserAgent:
    def __init__(self, use_existing_browser: bool = True):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.context: Optional[BrowserContext] = None
        self.playwright = None
        self.pages: List[Page] = []
        self.brave_browser = None
        self.chrome_browser = None
        self.use_existing_browser = use_existing_browser
        
        # Initialize AI clients
        self.openai_client = None
        self.gemini_client = None
        
        if os.getenv("OPENAI_API_KEY"):
            self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        if os.getenv("GEMINI_API_KEY"):
            genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
            self.gemini_client = genai.GenerativeModel('gemini-flash-latest')
        
        # System info
        self.system_info = {
            "os": platform.system(),
            "platform": platform.platform(),
            "home_dir": str(Path.home()),
            "current_dir": str(Path.cwd())
        }
    
    def _find_whatsapp_desktop_app(self):
        """Find WhatsApp Desktop app on the system"""
        try:
            # Check running processes
            for proc in psutil.process_iter(["pid", "name", "exe"]):
                try:
                    proc = proc.as_dict(attrs=["pid", "name", "exe"])
                    proc_name = proc["name"].lower()
                    if "whatsapp" in proc_name:
                        exe_path = proc.get("exe", "")
                        if exe_path:
                            print(f"Found WhatsApp Desktop running: {exe_path}")
                            return exe_path
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            print(f"Error checking processes: {e}")
        
        # Check common installation paths
        if platform.system() == "Darwin":  # macOS
            whatsapp_paths = [
                "/Applications/WhatsApp.app",
                os.path.expanduser("~/Applications/WhatsApp.app"),
                "/Applications/WhatsApp Desktop.app",
                os.path.expanduser("~/Applications/WhatsApp Desktop.app"),
            ]
        elif platform.system() == "Windows":
            whatsapp_paths = [
                os.path.expanduser("~/AppData/Local/WhatsApp/WhatsApp.exe"),
                "C:\\Program Files\\WhatsApp\\WhatsApp.exe",
                "C:\\Program Files (x86)\\WhatsApp\\WhatsApp.exe",
            ]
        else:  # Linux
            whatsapp_paths = [
                "/usr/bin/whatsapp-desktop",
                "/usr/bin/whatsapp",
                "/snap/bin/whatsapp-for-linux",
            ]
            
        for path in whatsapp_paths:
            if os.path.exists(path):
                print(f"Found WhatsApp Desktop at: {path}")
                return path
        
        return None

    def _is_whatsapp_running(self):
        """Check if WhatsApp (desktop or web) is currently running"""
        try:
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    proc = proc.as_dict(attrs=["pid", "name"])
                    proc_name = proc["name"].lower()
                    if "whatsapp" in proc_name:
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            return False
        except:
            return False
    async def _find_whatsapp(self):
        results = {
            "whatsapp_web_chrome": None,
            "whatsapp_web_firefox": None,
            "whatsapp_web_safari": None,
            "whatsapp_web_edge": None,
            "found": False,
            "source": None,
        }        
        print("🔍 Starting COMPREHENSIVE WhatsApp search across entire PC...")
        print("=" * 60)
        
        # 1. Check WhatsApp Desktop App FIRST
        print("\n📱 Step 1: Checking WhatsApp Desktop App...")
        desktop_path = self._find_whatsapp_desktop_app()
        if desktop_path:
            results["whatsapp_desktop"] = desktop_path
            results["found"] = True
            results["source"] = "desktop_app"
            print("✅ Found WhatsApp Desktop App at:", desktop_path)
            return results  # Desktop app has highest priority
        
        # 2. Check if WhatsApp Desktop is running
        if self._is_whatsapp_running():
            print("✅ WhatsApp Desktop is currently running")
            results["found"] = True
            results["source"] = "desktop_running"
            return results
        
        print("❌ WhatsApp Desktop not found")
        
        # 3. COMPREHENSIVE Browser Search - Try ALL browsers and ALL CDP ports
        # IMPORTANT: Check Brave FIRST (user's preference), then Chrome, then others
        browsers_to_check = [
            {"name": "Brave", "paths": [
                "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
                os.path.expanduser("~/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
            ], "ports": [9222, 9223, 9224, 9225, 9226, 9227, 9228, 9229, 9230, 9231, 9232]},
            {"name": "Chrome", "paths": [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            ], "ports": [9222, 9223, 9224, 9225, 9226, 9227, 9228, 9229, 9230, 9231, 9232]},
            {"name": "Edge", "paths": [
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                os.path.expanduser("~/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
            ], "ports": [9222, 9223, 9224, 9225, 9226]},
        ]
        
        for browser_info in browsers_to_check:
            browser_name = browser_info["name"]
            print(f"🔍 Checking {browser_name} browser...")
            
            for browser_path in browser_info["paths"]:
                if os.path.exists(browser_path):
                    print(f"  ✓ {browser_name} found at: {browser_path}")
                    
                    # Try ALL CDP ports
                    for port in browser_info["ports"]:
                            cdp_url = f"http://localhost:{port}"
                            print(f"  🔌 Trying to connect via CDP on port {port}...")
                            browser = await self.playwright.chromium.connect_over_cdp(cdp_url)
                            
                            # Check all contexts and pages
                            contexts = browser.contexts
                            print(f"  📑 Found {len(contexts)} contexts")
                            
                            for context in contexts:
                                pages = context.pages
                                print(f"    📄 Checking {len(pages)} pages...")
                                
                                for page in pages:
                                    try:
                                        url = page.url
                                        print(f"      🌐 Page URL: {url[:50]}...")
                                        
                                        if "web.whatsapp.com" in url:
                                            # Check if already logged in (no QR code)
                                            try:
                                                # Wait a bit for page to load (reduced)
                                                await asyncio.sleep(0.3)
                                                
                                                # Check for login indicators
                                                qr_selector = "div[data-ref] canvas, div._2EZ_m canvas, canvas"
                                                qr_code = await page.query_selector(qr_selector)
                                                
                                                chat_list_selector = "div[data-testid='chatlist'], div._2Ts6I, div[aria-label*='Chat list'], div[aria-label*='chat list']"
                                                chat_list = await page.query_selector(chat_list_selector)
                                                
                                                if chat_list and not qr_code:
                                                    print(f"  ✅✅✅ WhatsApp is LOGGED IN in {browser_name}!")
                                                    results[f"whatsapp_web_{browser_name.lower()}"] = {
                                                        "browser": browser,
                                                        "context": context,
                                                        "page": page,
                                                        "url": url,
                                                        "logged_in": True
                                                    }
                                                    results["found"] = True
                                                    results["source"] = f"{browser_name.lower()}_web"
                                                    print(f"✅✅✅ Found LOGGED IN WhatsApp Web in {browser_name}: {url}")
                                                    return results  # FOUND LOGGED IN - STOP SEARCHING!
                                                elif qr_code:
                                                    print(f"  ⚠️ WhatsApp found but NOT logged in (QR code visible)")
                                                    print(f"  🔍 Continuing search in other browsers...")
                                                    # DON'T return - keep searching other browsers!
                                                    # Store as backup option
                                                    if not results.get(f"whatsapp_web_{browser_name.lower()}"):
                                                        results[f"whatsapp_web_{browser_name.lower()}_backup"] = {
                                                            "browser": browser,
                                                            "context": context,
                                                            "page": page,
                                                            "url": url,
                                                            "logged_in": False
                                                        }
                                                else:
                                                    # WhatsApp URL but unclear status - check more carefully
                                                    print(f"  ⚠️ WhatsApp found but login status unclear")
                                                    print(f"  🔍 Continuing search for logged-in instance...")
                                                    # Store as backup but keep searching
                                                    if not results.get(f"whatsapp_web_{browser_name.lower()}"):
                                                        results[f"whatsapp_web_{browser_name.lower()}_backup"] = {
                                                            "browser": browser,
                                                            "context": context,
                                                            "page": page,
                                                            "url": url,
                                                            "logged_in": None
                                                        }
                                            except Exception as e:
                                                print(f"    ⚠️ Error checking login status: {e}")
                                                print(f"  🔍 Continuing search...")
                                                # Don't return - keep searching
                                                if not results.get(f"whatsapp_web_{browser_name.lower()}"):
                                                    results[f"whatsapp_web_{browser_name.lower()}_backup"] = {
                                                        "browser": browser,
                                                        "context": context,
                                                        "page": page,
                                                        "url": url,
                                                        "logged_in": None
                                                    }
                                    except Exception as e:
                                        print(f"    ⚠️ Error reading page URL: {e}")
                                        continue
                            
                            # Close connection if no WhatsApp found
                            await browser.close()
                            
                            # Port not available, try next
                            continue
                    
                    # If CDP didn't work, DON'T launch new browser (that opens new window)
                    # Instead, skip and let the main navigation handle it using existing Chrome
                    print(f"  ⚠️ Could not connect to existing {browser_name} via CDP")
                    print(f"  💡 Will use existing Chrome context to open WhatsApp in new tab (same window)")
                    continue  # Skip launching new browser - use existing Chrome instead
        
        # 4. Check running browser processes for WhatsApp
        print("🔍 Checking running browser processes...")
        try:
            for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    proc_name = proc.info["name"].lower()
                    cmdline = proc.info.get("cmdline", [])
                    cmdline_str = " ".join(cmdline).lower()
                    
                    if any(browser in proc_name for browser in ["brave", "chrome", "firefox", "safari", "edge"]):
                        if "whatsapp" in cmdline_str or "web.whatsapp.com" in cmdline_str:
                            print(f"✅ Found WhatsApp process in {proc_name}")
                            results["found"] = True
                            # Note: We found it but canx27t connect without CDP
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            print(f"Error checking processes: {e}")
        
        print("⚠️ WhatsApp not found in any existing browser.")
        print("✅ Will open WhatsApp in new tab using existing Chrome context (same window)")
        # Don't launch new browser here - use existing Chrome context from initialize()
        return results

    async def _handle_common_popups(self):
        """Best-effort handler for common cookie/consent popups across many sites."""
        if not self.page:
            return
        try:
            candidates = [
                "button:has-text(\"Accept all\")",
                "button:has-text(\"Accept\")",
                "button:has-text(\"I agree\")",
                "button:has-text(\"Agree\")",
                "button:has-text(\"Allow all\")",
                "button:has-text(\"Allow\")",
                "text=Accept all",
                "text=I agree",
                "text=Agree",
            ]
            for sel in candidates:
                try:
                    el = await self.page.query_selector(sel)
                    if el:
                        await el.click(timeout=1000)
                        await asyncio.sleep(0.2)
                        break
                except Exception:
                    continue
        except Exception:
            return
    
    async def _launch_whatsapp_desktop(self):
        """Launch WhatsApp Desktop app"""
        desktop_path = self._find_whatsapp_desktop_app()
        if desktop_path:
                if platform.system() == "Darwin":
                    subprocess.Popen(["open", "-a", desktop_path])
                elif platform.system() == "Windows":
                    subprocess.Popen([desktop_path])
                else:
                    subprocess.Popen([desktop_path])
                print(f"✅ Launched WhatsApp Desktop: {desktop_path}")
                return True
                print(f"Error launching WhatsApp Desktop: {e}")
        return False
    async def _find_existing_browser(self, browser_name: str = "brave"):
        """Try to connect to existing browser instance"""
        try:
            # Try to find Brave browser
            if browser_name.lower() == "brave":
                # Common Brave paths on macOS
                brave_paths = [
                    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
                    os.path.expanduser("~/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
                ]
                
                for brave_path in brave_paths:
                    if os.path.exists(brave_path):
                        # Try multiple CDP ports
                        for port in [9222, 9223, 9224]:
                            try:
                                browser = await self.playwright.chromium.connect_over_cdp(f"http://localhost:{port}")
                                return browser
                            except:
                                continue
            return None
        except Exception as e:
            print(f"Error finding existing browser: {e}")
            return None    
    def _get_chrome_user_data_dir(self):
        """Get Chrome's actual user data directory"""
        if platform.system() == "Darwin":  # macOS
            return os.path.expanduser("~/Library/Application Support/Google/Chrome")
        elif platform.system() == "Windows":
            return os.path.expanduser("~/AppData/Local/Google/Chrome/User Data")
        else:  # Linux
            return os.path.expanduser("~/.config/google-chrome")
    
    def _get_brave_user_data_dir(self):
        """Get Brave's actual user data directory"""
        if platform.system() == "Darwin":  # macOS
            return os.path.expanduser("~/Library/Application Support/BraveSoftware/Brave-Browser")
        elif platform.system() == "Windows":
            return os.path.expanduser("~/AppData/Local/BraveSoftware/Brave-Browser/User Data")
        else:  # Linux
            return os.path.expanduser("~/.config/BraveSoftware/Brave-Browser")
    
    
    async def initialize(self, use_existing: bool = False, browser_type: str = "chromium"):
        """Initialize browser with full permissions - NOT incognito mode"""
        print(f"DEBUG: Entering initialize with use_existing={use_existing}")
        try:
            self.playwright = await async_playwright().start()
            print("DEBUG: Playwright started")
        except Exception as e:
            print(f"DEBUG: Playwright start failed: {e}")
            raise
            
        """Initialize browser with full permissions - NOT incognito mode"""
        
        async def _launch_fresh_playwright_context(reason: str):
            """
            Launch a fresh Playwright-managed browser context.
            This is a safe fallback when we cannot attach to an existing browser via CDP.
            """
            print(f"  ⚠️ Falling back to launching a fresh Playwright browser ({reason})")
            import tempfile
            # Use a UNIQUE profile dir each time to avoid ProcessSingleton/SingletonLock collisions.
            user_data_dir = tempfile.mkdtemp(prefix="browser_agent_playwright_profile_")

            launch_args = {
                "user_data_dir": user_data_dir,
                "headless": False,
                "args": [
                    "--start-maximized",
                    "--disable-blink-features=AutomationControlled",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-infobars",
                ],
                "permissions": ["geolocation", "notifications", "camera", "microphone"],
                "viewport": {"width": 1920, "height": 1080},
                "accept_downloads": True,
            }

            self.context = await self.playwright.chromium.launch_persistent_context(**launch_args)
            self.browser = self.context.browser
            self.use_existing_browser = False
            pages = self.context.pages
            if pages:
                self.page = pages[0]
                self.pages = pages
            else:
                self.page = await self.context.new_page()
                self.pages.append(self.page)
            print("  ✅ Launched Playwright-managed browser context")

        
        # ALWAYS try to connect to existing browser FIRST (Chrome, Brave, etc.)
        print("🔍 Trying to connect to existing Chrome browser...")
        
        # Try Chrome first (most common) - HIGH PRIORITY
        for port in [9222, 9223, 9224, 9225, 9226, 9227, 9228, 9229, 9230]:
            try:
                print(f"  🔌 Trying Chrome CDP port {port}...")
                browser = await self.playwright.chromium.connect_over_cdp(f"http://localhost:{port}")
                print(f"  ✅✅✅ Connected to existing Chrome on port {port}!")
                self.browser = browser
                self.use_existing_browser = True
                
                # Get existing pages - CRITICAL: Use existing context to avoid new window
                contexts = browser.contexts
                if contexts and len(contexts) > 0:
                    # Use FIRST existing context - this is the SAME WINDOW
                    # NEVER create new context - that opens new window!
                    self.context = contexts[0]
                    pages = self.context.pages
                    if pages:
                        self.page = pages[0]
                        self.pages = pages
                        print(f"  ✅ Using existing tab: {self.page.url}")
                    else:
                        print("  ⚠️ Context found but no pages?")
                        self.page = await self.context.new_page()
                        self.pages.append(self.page)
                else:
                    self.context = await self.browser.new_context()
                    self.page = await self.context.new_page()
                    self.pages.append(self.page)
                    print("  ✅ Created new context in existing Chrome")
                
                print("  ✅✅✅ Ready to create new tab in SAME WINDOW when needed")
                return  # Successfully connected to existing Chrome
            except Exception as e:
                print(f"  ❌ Port {port} failed: {str(e)[:50]}")
                continue  # Try next port        
        # Try Brave if Chrome not found
        if browser_type == "brave" or use_existing:
            existing_browser = await self._find_existing_browser("brave")
            if existing_browser:
                print("  ✅ Connected to existing Brave!")
                self.browser = existing_browser
                self.use_existing_browser = True
                # Get existing pages
                contexts = self.browser.contexts
                if contexts:
                    self.context = contexts[0]
                    pages = self.context.pages
                    if pages:
                        self.page = pages[0]
                        self.pages = pages
                        print(f"  ✅ Using existing Brave tab: {self.page.url}")
                    else:
                        self.page = await self.context.new_page()
                        self.pages.append(self.page)
                        print("  ✅ Created new tab in existing Brave")
                else:
                    self.context = await self.browser.new_context()
                    self.page = await self.context.new_page()
                    self.pages.append(self.page)
                    print("  ✅ Created new context in existing Brave")
                return
        
        # If we reach here, no existing browser found via CDP
        # If CDP isn't available, we MUST still create a usable context.
        # Opening a new window is better than failing every task.
        print("  ❌❌❌ Could not connect to existing Chrome via CDP!")
        print("  💡💡💡 SOLUTION: Start Chrome with CDP enabled:")
        print("  💡💡💡 Run: /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222")
        print("  💡💡💡 Or use: cd /Users/omsawant/Desktop/Re && ./start_chrome_cdp.sh")
        print("  ⚠️⚠️⚠️ CDP not available - will launch a fresh Playwright browser window as fallback")
        
        # Check if Chrome is running (even without CDP) - IMPROVED DETECTION
        chrome_running = False
        for proc in psutil.process_iter(["name", "exe", "cmdline"]):
            try:
                proc_name = proc.info.get("name", "").lower()
                proc_exe = proc.info.get("exe", "").lower()
                cmdline = " ".join(proc.info.get("cmdline", [])).lower()
                
                # Check multiple ways Chrome might appear
                if any([
                    "chrome" in proc_name,
                    "google chrome" in proc_name,
                    "chrome" in proc_exe,
                    "/google chrome.app" in proc_exe,
                    "chrome" in cmdline and "helper" not in cmdline
                ]):
                    chrome_running = True
                    print(f"  ✅ Detected Chrome running (PID: {proc.pid})")
                    break
            except Exception as e:
                pass
        
        if chrome_running:
            print(
                "  ⚠️ Chrome is running but CDP is not enabled.\n"
                "  💡 Please start Chrome with: --remote-debugging-port=9222\n"
                "  💡 OR close Chrome and let agent launch it.\n"
                "  ℹ️  This ensures tabs open in same window, not new window."
            )
            # IMPORTANT: Previously this path left self.context unset, causing all tasks to fail.
            # Fallback to a Playwright-managed browser (separate window) so tasks still work.
            await _launch_fresh_playwright_context("Chrome running without CDP")
            return
        else:
            # Chrome not running - we can launch it, but warn it will be a new window
            print("  ⚠️ Chrome not running. Launching new Chrome (this will be a NEW WINDOW)")
            print("  💡 For same window, start Chrome with CDP first, then run agent")
            
            # Use a separate profile directory to avoid conflicts
            import tempfile
            user_data_dir = os.path.join(tempfile.gettempdir(), "browser_agent_chrome_profile")
            executable_path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            
            # Check if Chrome exists
            if not os.path.exists(executable_path):
                executable_path = os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
            
            if not os.path.exists(executable_path):
                print(f"  ❌ Chrome executable not found at: {executable_path}")
                raise Exception("Chrome executable not found")
            
            # Create directory if it doesn't exist
            os.makedirs(user_data_dir, exist_ok=True)
            
            # Launch browser with CDP enabled
            launch_args = {
                "user_data_dir": user_data_dir,
                "headless": False,
                "args": [
                    '--start-maximized',
                    '--disable-blink-features=AutomationControlled',
                    '--no-first-run',
                    '--no-default-browser-check',
                    '--disable-infobars',
                    '--remote-debugging-port=9222',  # Enable CDP
                ],
                "permissions": ['geolocation', 'notifications', 'camera', 'microphone'],
                "viewport": {"width": 1920, "height": 1080},
                "accept_downloads": True,
            }
            
            launch_args["executable_path"] = executable_path
            print(f"  📁 Launching Chrome with profile: {user_data_dir}")
            
            try:
                self.context = await self.playwright.chromium.launch_persistent_context(**launch_args)
                self.browser = self.context.browser
                self.page = await self.context.new_page()
                self.pages.append(self.page)
                print(f"✅ Chrome launched (NEW WINDOW - CDP enabled for future)")
                print("💡 Next time, start Chrome with CDP first for same window")
            except Exception as e:
                error_msg = str(e)
                if "ProcessSingleton" in error_msg:
                    print(
                        "  ❌ Chrome is already running without CDP enabled.\n"
                        "  💡 Please enable CDP: --remote-debugging-port=9222\n"
                        "  💡 OR close Chrome completely first."
                    )
                # If system Chrome cannot be launched due to singleton/profile issues,
                # fall back to Playwright-managed browser so tasks still work.
                await _launch_fresh_playwright_context("system Chrome launch failed")
                return

    async def close(self):
        """Close browser"""
        if self.context:
            await self.context.close()
        elif self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    def _extract_explicit_url(self, text: str) -> Optional[str]:
        """Extract an explicit URL or bare domain from text and normalize to https://..."""
        if not text:
            return None
        # 1) Full URL
        url_match = re.search(r'(https?://[^\s"\'<>]+)', text, re.IGNORECASE)
        if url_match:
            return url_match.group(1).rstrip(').,;')

        # 2) Bare domain (example.com, foo.bar/baz)
        domain_match = re.search(
            r'(?<!@)\b([a-z0-9-]+(?:\.[a-z0-9-]+)+)(/[^\s"\'<>]*)?\b',
            text,
            re.IGNORECASE
        )
        if domain_match:
            domain = domain_match.group(1)
            path = domain_match.group(2) or ""
            return f"https://{domain}{path}"

        return None

    def _extract_open_target(self, task: str) -> Optional[str]:
        """Extract the thing-to-open from phrases like 'open X', 'go to X', 'visit X'."""
        if not task:
            return None
        m = re.search(r'\b(?:open|go to|navigate to|visit)\b\s+(.+)$', task.strip(), re.IGNORECASE)
        if not m:
            return None
        target = m.group(1).strip().strip('"\'' )
        # Remove trailing punctuation
        target = re.sub(r'[.?!]+$', '', target).strip()
        return target or None

    def _rule_based_web_plan(self, task: str, url: Optional[str] = None) -> List[Dict[str, Any]]:
        """Heuristic planner that works without any LLM keys."""
        task_lower = (task or "").lower().strip()
        if not task_lower:
            return []

        # If caller provided a URL, honor it.
        if url:
            return [{"action": "navigate", "url": url}, {"action": "wait", "seconds": 0.5}]

        # If task contains an explicit URL/domain, navigate directly.
        explicit = self._extract_explicit_url(task)
        if explicit:
            return [{"action": "navigate", "url": explicit}, {"action": "wait", "seconds": 0.5}]

        # Generic "search for X" / "google X"
        if "search" in task_lower or "google" in task_lower:
            q_match = re.search(r'(?:search(?: for)?|google)\s+["\']?(.+?)["\']?$', task, re.IGNORECASE)
            query = (q_match.group(1) if q_match else task).strip()
            if not query:
                return []
            return [
                {"action": "navigate", "url": "https://www.google.com"},
                {"action": "wait", "seconds": 0.5},
                {"action": "click", "selector": "textarea[name='q'], input[name='q']"},
                {"action": "type", "selector": "textarea[name='q'], input[name='q']", "text": query},
                {"action": "press", "key": "Enter"},
                {"action": "wait", "seconds": 1.0},
            ]

        # Generic "open X" (X may not be a URL) -> try direct domain guess, else google and click first result.
        open_target = self._extract_open_target(task)
        if open_target:
            # If target itself looks like a URL/domain, navigate directly.
            explicit_target = self._extract_explicit_url(open_target)
            if explicit_target:
                return [{"action": "navigate", "url": explicit_target}, {"action": "wait", "seconds": 0.5}]

            query = open_target
            return [
                {"action": "navigate", "url": f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"},
                {"action": "wait", "seconds": 1.0},
                # Click first result (robust-ish across Google UIs)
                {"action": "click", "selector": "a:has(h3), a h3"},
                {"action": "wait", "seconds": 1.0},
            ]

        return []

    async def _plan_web_actions(self, task: str, url: Optional[str] = None, allow_ai: bool = True) -> List[Dict[str, Any]]:
        """Plan web actions. Uses heuristics first, then LLM (if configured and allow_ai=True)."""
        task_lower = (task or "").lower()
        
        # ADVANCED AI prompt - Handles complex, multi-step, intelligent tasks
        enhanced_system_prompt = """You are an ADVANCED, INTELLIGENT automation agent with FULL SYSTEM ACCESS - both WEB and DESKTOP/PC commands. You can handle complex, multi-step tasks with conditional logic, loops, data processing, web interactions, AND desktop/system commands.

🎯 CAPABILITIES:
- 🖥️ DESKTOP/SYSTEM COMMANDS (NO BROWSER NEEDED):
  * Run ANY terminal/command line command
  * Execute system scripts
  * File operations (read, write, list)
  * Process management
  * System information
- 🌐 WEB AUTOMATION:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━_option - {"action": "select_option", "selector": "select#country", "value": "US"}
12. hover - {"action": "hover", "selector": "button.menu"}
13. drag_and_drop - {"action": "drag_and_drop", "from": "div#source", "to": "div#target"}
14. evaluate - {"action": "evaluate", "script": "document.title"}
15. wait_for_element - {"action": "wait_for_element", "selector": "div.loaded", "timeout": 10}
16. extract_data - {"action": "extract_data", "selector": "div.product", "fields": {"name": "h2", "price": ".price"}}
17. fill_form - {"action": "fill_form", "fields": [{"selector": "input#name", "value": "John"}, {"selector": "input#email", "value": "john@example.com"}]}
18. api_call - {"action": "api_call", "method": "GET", "url": "https://api.example.com/data", "headers": {}, "body": {}}
19. read_file - {"action": "read_file", "path": "/path/to/file"}
20. write_file - {"action": "write_file", "path": "/path/to/file", "content": "text"}
21. list_files - {"action": "list_files", "path": "/path/to/directory"}
22. run_command - {"action": "run_command", "command": "ls -la"}
23. screenshot - {"action": "screenshot", "path": "/path/to/save.png", "full_page": true}
24. new_tab - {"action": "new_tab", "url": "https://example.com"}
25. switch_tab - {"action": "switch_tab", "index": 1}
26. upload_file - {"action": "upload_file", "selector": "input[type='file']", "file_path": "/path/to/file"}
27. download_file - {"action": "download_file", "url": "https://example.com/file.pdf", "path": "/path/to/save"}
28. ask_user - {"action": "ask_user", "prompt": "Please complete the CAPTCHA and press Enter"}
29. whatsapp_search_contact - {"action": "whatsapp_search_contact", "contact": "Mom"}
30. whatsapp_send_message - {"action": "whatsapp_send_message", "message": "Hello"}
🧠 INTELLIGENT FEATURES:
- HUMAN IN THE LOOP: Use ask_user when you need the user to do something (payment, login, captcha)- Multi-step workflows with conditional logic
- Error handling and retry mechanisms
- Smart element detection (try multiple selectors)
- Data extraction and processing
- Form auto-fill with validation
- API integration
- Parallel task execution
- Context awareness (remember previous actions)

📋 TASK HANDLING:
- Break complex tasks into logical steps
- Use appropriate actions for each step
- Handle errors gracefully with retries
- Extract and process data intelligently
- Adapt to dynamic page content
- Use conditional logic when needed
- Optimize for performance

💡 EXAMPLES OF ADVANCED TASKS:
🍕 ORDER PIZZA:
- navigate to dominos.com
- click Order Online
- ... (select items)
- ask_user Please complete payment and press Enter
- extract_data (order confirmation)
🖥️ DESKTOP/SYSTEM COMMANDS (NO BROWSER NEEDED):
- "run command ls -la" → run_command
- "list files in desktop" → list_files
- "read file ~/Documents/notes.txt" → read_file
- "run command ps aux | grep chrome" → run_command
- "check running processes" → run_command with ps
- "open application Safari" → run_command with open -a
- "get system info" → get_system_info

🌐 WEB AUTOMATION:
- "Scrape all product prices from Amazon" → navigate, extract_data, process, save
- "Fill and submit a multi-step form" → navigate, fill_form, wait, click
- "Download all images from a webpage" → extract_data, download_file (loop)
- "Monitor a website for changes" → navigate, extract_data, wait, compare
- "Extract data from multiple pages" → navigate, extract_data, new_tab, repeat
- "Make API calls and process responses" → api_call, process data, write_file

IMPORTANT: For desktop/system commands, use run_command, read_file, write_file, list_files - NO browser needed!

Provide JSON array of actions. Be intelligent, efficient, and handle edge cases."""
        
        # Heuristic web planning (works even without any AI keys)
        web_plan = self._rule_based_web_plan(task, url=url)
        if web_plan:
            return web_plan
        
        # WhatsApp tasks - Smart search everywhere
        if "whatsapp" in task_lower and ("send" in task_lower or "message" in task_lower):
            # Extract contact name and message
            send_pattern = re.search(r'send\s+["\']?([^"\']+?)["\']?\s+to\s+["\']?([^"\']+?)["\']?', task_lower)
            if send_pattern:
                message_text = send_pattern.group(1).strip()
                contact_name = send_pattern.group(2).strip()
            else:
                message_pattern = re.search(r'message\s+["\']?([^"\']+?)["\']?\s+["\']?([^"\']+?)["\']?', task_lower)
                if message_pattern:
                    contact_name = message_pattern.group(1).strip()
                    message_text = message_pattern.group(2).strip() if message_pattern.group(2) else "hi"
                else:
                    contact_match = re.search(r'to\s+["\']?([^"\']+?)["\']?', task_lower)
                    contact_name = contact_match.group(1).strip() if contact_match else "contact"
                    message_text = "hi"
            
            return [
                {"action": "smart_whatsapp_search"},  # Smart search everywhere - uses existing Chrome
                {"action": "navigate", "url": "https://web.whatsapp.com", "new_tab": True, "if_not_found": True, "use_existing_context": True},
                {"action": "wait", "seconds": 2},
                {"action": "wait_for_whatsapp_ready"},
                {"action": "whatsapp_search_contact", "contact": contact_name},
                {"action": "wait", "seconds": 0.5},
                {"action": "whatsapp_send_message", "message": message_text},
                {"action": "wait", "seconds": 0.5},
            ]
        
        # WhatsApp open only
        if "whatsapp" in task_lower and "open" in task_lower:
            return [
                {"action": "smart_whatsapp_search"},
                {"action": "navigate", "url": "https://web.whatsapp.com", "new_tab": True, "if_not_found": True, "use_existing_context": True},
                {"action": "wait", "seconds": 2},
            ]
        
        # File system tasks
        if any(keyword in task_lower for keyword in ["read file", "open file", "read document"]):
            file_match = re.search(r'(?:read|open)\s+(?:file|document)?\s*["\']?([^"\']+)["\']?', task_lower)
            if file_match:
                file_path = file_match.group(1)
                return [
                    {"action": "read_file", "path": file_path}
                ]
        
        if any(keyword in task_lower for keyword in ["write file", "create file", "save file"]):
            file_match = re.search(r'(?:write|create|save)\s+(?:file)?\s*["\']?([^"\']+)["\']?', task_lower)
            content_match = re.search(r'with\s+content\s+["\']([^"\']+)["\']', task_lower)
            if file_match:
                return [
                    {"action": "write_file", "path": file_match.group(1), "content": content_match.group(1) if content_match else ""}
                ]
        
        # System/Desktop command tasks - CLEAN DETECTION
        # Check for explicit desktop/system commands
        desktop_patterns = [
            r'run\s+command\s+["\']?([^"\']+)["\']?',
            r'execute\s+command\s+["\']?([^"\']+)["\']?',
            r'run\s+script\s+["\']?([^"\']+)["\']?',
            r'run\s+cmd\s+["\']?([^"\']+)["\']?',
        ]
        
        for pattern in desktop_patterns:
            match = re.search(pattern, task_lower)
            if match:
                return [{"action": "run_command", "command": match.group(1)}]
        
        # Screenshot tasks
        if "screenshot" in task_lower or "capture screen" in task_lower:
            return [
                {"action": "screenshot", "path": "screenshot.png"}
            ]
        
        # Download tasks
        if "download" in task_lower:
            return [
                {"action": "wait_for_download"}
            ]
        
        # For ANY other command not matched above, use AI
        print(f"🤖 Using AI to handle general browser task: {task}")
        
        # If AI is disabled, stop here.
        if not allow_ai:
            return []

        # Try OpenAI first
        if self.openai_client:
            try:
                user_prompt = f"Task: {task}\n\nBreak down this task into step-by-step actions. Use the available actions from the system prompt. Only do what's explicitly asked. Return JSON array of actions."
                
                response = self.openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": enhanced_system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.3  # Lower temperature for more consistent, precise results
                )
                content = response.choices[0].message.content
                print(f"🤖 AI Response: {content[:200]}...")
                
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    instructions = json.loads(json_match.group(0))
                    print(f"✅ Generated {len(instructions)} actions from AI")
                    return instructions
            except Exception as e:
                print(f"OpenAI error: {e}")
        
        # Fallback to Gemini
        if self.gemini_client:
            try:
                user_prompt = f"Task: {task}\n\nBreak down this task into step-by-step actions. Use available actions: navigate, click, type, press, wait, scroll, read_file, write_file, list_files, run_command, screenshot, ask_user, whatsapp_search_contact, whatsapp_send_message. Return JSON array format: [{{\"action\": \"navigate\", \"url\": \"https://example.com\"}}, {{\"action\": \"click\", \"selector\": \"button\"}}]"
                
                response = self.gemini_client.generate_content(
                    f"{enhanced_system_prompt}\n\n{user_prompt}"
                )
                content = response.text
                print(f"🤖 Gemini Response: {content[:200]}...")
                
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    instructions = json.loads(json_match.group(0))
                    print(f"✅ Generated {len(instructions)} actions from Gemini")
                    return instructions
            except Exception as e:
                print(f"Gemini error: {e}")
        
        print("⚠️ No AI available or AI failed. Returning empty instructions.")
        return []
    
    def _is_desktop_command(self, task: str, url: Optional[str] = None) -> bool:
        """Detect if task is a desktop/system command (doesn't need browser)"""
        if url:
            return False  # If URL provided, it's a web task
        
        task_lower = task.lower().strip()
        
        # Direct command patterns (starts with command)
        direct_commands = [
            r'^ls\s', r'^cd\s', r'^pwd\s*$', r'^mkdir\s', r'^rm\s', r'^cp\s', r'^mv\s',
            r'^cat\s', r'^grep\s', r'^ps\s', r'^kill\s',
            r'^touch\s', r'^echo\s', r'^which\s', r'^whoami\s*$', r'^uname\s'
        ]
        if any(re.match(pattern, task_lower) for pattern in direct_commands):
            return True
        
        # Desktop command keywords
        desktop_keywords = [
            "run command", "execute command", "run script", "run cmd",
            "terminal command", "command line", "shell command",
            "system command", "desktop command", "pc command", "mac command",
            "list files", "read file", "write file", "create file",
            "check process", "check running", "system info", "get info"
        ]
        if any(keyword in task_lower for keyword in desktop_keywords):
            return True
        
        # File operations
        file_ops = ["read file", "write file", "list files", "list directory", "show files"]
        if any(op in task_lower for op in file_ops):
            return True
        
        return False
    
    async def _execute_desktop_command(self, task: str, use_ai: bool, callback: Optional[Callable] = None) -> Dict[str, Any]:
        """Execute desktop/system command without browser"""
        print("🖥️🖥️🖥️ DESKTOP COMMAND MODE - No browser needed")
        
        if callback:
            await callback({
                "type": "status",
                "message": "Executing desktop/system command...",
                "step": "desktop_command"
            })
        
        # Get instructions
        instructions = []
        if use_ai:
            instructions = await self._plan_web_actions(task, allow_ai=True)
        else:
            # Heuristic-only planning when AI is off
            instructions = await self._plan_web_actions(task, allow_ai=False)
        
        if not instructions:
            return {
                "task": task,
                "success": False,
                "error": "No instructions generated for desktop command",
                "actions_executed": 0
            }
        
        # Execute instructions
        actions_succeeded = 0
        actions_failed = 0
        results = []
        
        for i, instruction in enumerate(instructions):
            action_name = instruction.get('action', 'unknown')
            if callback:
                await callback({
                    "type": "status",
                    "message": f"Executing {action_name} ({i+1}/{len(instructions)})...",
                    "step": "execution"
                })
            
            try:
                result = await self._execute_action(instruction)
                actions_succeeded += 1
                results.append({"action": action_name, "success": True, "result": result})
                print(f"✅ {action_name} succeeded")
            except Exception as e:
                actions_failed += 1
                error_msg = f"{action_name} failed: {str(e)}"
                results.append({"action": action_name, "success": False, "error": str(e)})
                print(f"❌ {error_msg}")
                if callback:
                    await callback({
                        "type": "status",
                        "message": error_msg,
                        "step": "execution"
                    })
        
        # Return result
        success = actions_succeeded > 0
        result = {
            "task": task,
            "url": None,
            "title": None,
            "success": success,
            "actions_executed": actions_succeeded,
            "actions_failed": actions_failed,
            "total_actions": len(instructions),
            "results": results,
            "system_info": self.system_info,
            "capabilities": ["system_commands", "file_system_access"]
        }
        
        if callback:
            await callback({
                "type": "task_completed",
                "result": result
            })
        
        return result
    
    async def execute_task(
        self,
        task: str,
        url: Optional[str] = None,
        use_ai: bool = True,
        callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """Execute a browser automation task"""
        try:
            task_lower = task.lower()
            
            # Check if desktop command - if yes, execute without browser
            if self._is_desktop_command(task, url):
                return await self._execute_desktop_command(task, use_ai, callback)
            
            # For web tasks, initialize browser
            # ALWAYS try to use existing Chrome FIRST
            use_existing = True
            browser_type = "chromium"
            
            # WhatsApp tasks will search comprehensively, but still use existing Chrome if available
            if "whatsapp" in task_lower:
                # Will search everywhere but prefer existing Chrome
                pass
            
            try:
                await self.initialize(use_existing=use_existing, browser_type=browser_type)
            except Exception as init_error:
                error_msg = f"Browser initialization failed: {str(init_error)}"
                print(f"❌ {error_msg}")
                if callback:
                    await callback({
                        "type": "error",
                        "message": error_msg,
                        "step": "initialization"
                    })
                return {
                    "task": task,
                    "success": False,
                    "error": error_msg,
                    "url": None,
                    "title": None
                }
            
            # Ensure we have a page - but don't create if we'll create new tab later
            # Only create page if we're not going to navigate (no URL and no instructions)
            if not self.page:
                if self.use_existing_browser and self.context:
                    # Don't create page yet - will create new tab when navigating
                    # This ensures we use SAME WINDOW
                    print("✅ Ready to create new tab in SAME WINDOW when needed")
                elif self.context:
                    # New browser but has context - create page
                    self.page = await self.context.new_page()
                    self.pages.append(self.page)
                    print("✅ Created new page in same window")
                else:
                    error_msg = "Browser context not available after initialization"
                    print(f"❌ {error_msg}")
                    if callback:
                        await callback({
                            "type": "error",
                            "message": error_msg,
                            "step": "initialization"
                        })
            
            if callback:
                await callback({
                    "type": "status",
                    "message": "Browser initialized" + (" (using existing Brave)" if use_existing else ""),
                    "step": "initialization"
                })
            
            # Track URL BEFORE any optional auto-navigation so navigation-only tasks can be marked successful.
            pre_nav_url = self.page.url if self.page else None

            # NOTE: No site-specific URL auto-detection.
            # Web planning (heuristics / AI) decides navigation steps.
            
            # ALWAYS open in NEW TAB in SAME WINDOW (never new window)
            # CRITICAL: Use existing context to ensure same window
            if url:
                # Always create new tab in same window using existing context
                if not self.context:
                    raise Exception("Browser context not initialized")
                
                # CRITICAL: Use existing context.new_page() - this creates tab in SAME WINDOW
                if self.use_existing_browser:
                    # We're using existing Chrome - MUST use existing context
                    print(f"✅ Creating new tab using existing context (same window)")
                    new_page = await self.context.new_page()  # Same window, new tab
                    self.pages.append(new_page)
                    self.page = new_page
                    print(f"✅✅✅ Opened NEW TAB in SAME Chrome window (context: {id(self.context)})")
                else:
                    # New browser - still use context to ensure same window
                    if self.page and self.page.url == "about:blank":
                        # Use blank page
                        print(f"✅ Using blank page in same window")
                    else:
                        # Create new tab using context (same window)
                        new_page = await self.context.new_page()  # Same window, new tab
                        self.pages.append(new_page)
                        self.page = new_page
                        print(f"✅ Created new tab in same window (context: {id(self.context)})")
                
                # Navigate to URL
                try:
                    await self.page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    # Wait a bit for page to fully load
                    await asyncio.sleep(0.5)
                    
                    # Verify navigation succeeded
                    final_url = self.page.url
                    if final_url == "about:blank" or final_url != url:
                        print(f"⚠️ Navigation may have failed. Expected: {url}, Got: {final_url}")
                    
                    if callback:
                        await callback({
                            "type": "status",
                            "message": f"Navigated to {url}",
                            "step": "navigation"
                        })
                except Exception as nav_error:
                    print(f"❌ Navigation failed: {nav_error}")
                    if callback:
                        await callback({
                            "type": "error",
                            "message": f"Failed to navigate to {url}: {str(nav_error)}",
                            "step": "navigation"
                        })
            
            # Get and execute instructions
            instructions = []
            if use_ai:
                if callback:
                    await callback({
                        "type": "status",
                        "message": "Generating instructions...",
                        "step": "ai_planning"
                    })
                
                instructions = await self._plan_web_actions(task, url=url, allow_ai=True)
                
                if len(instructions) == 0:
                    print("⚠️ No instructions generated by AI")
                    if callback:
                        await callback({
                            "type": "status",
                            "message": "No instructions generated. Task may not be supported.",
                            "step": "ai_planning"
                        })
                else:
                    if callback:
                        await callback({
                            "type": "status",
                            "message": f"Generated {len(instructions)} actions",
                            "step": "ai_planning"
                        })
            else:
                # Heuristic-only planning when AI is off
                instructions = await self._plan_web_actions(task, url=url, allow_ai=False)
            
            # Execute instructions and track success
            actions_succeeded = 0
            actions_failed = 0
            
            for i, instruction in enumerate(instructions):
                if callback:
                    await callback({
                        "type": "status",
                        "message": f"Executing action {i+1}/{len(instructions)}: {instruction.get('action', 'unknown')}",
                        "step": "execution"
                    })
                
                try:
                    await self._execute_action(instruction)
                    actions_succeeded += 1
                    print(f"✅ Action {i+1} succeeded: {instruction.get('action', 'unknown')}")
                except Exception as action_error:
                    actions_failed += 1
                    error_msg = f"Action {i+1} failed: {instruction.get('action', 'unknown')} - {str(action_error)}"
                    print(f"❌ {error_msg}")
                    if callback:
                        await callback({
                            "type": "status",
                            "message": error_msg,
                            "step": "execution"
                        })
                    # Continue with next action instead of failing completely
                    continue
            
            # Get final result
            try:
                current_url = self.page.url if self.page else None
                current_title = await self.page.title() if self.page else None
            except Exception as e:
                print(f"Warning: Could not get page info: {e}")
                current_url = None
                current_title = None
            
            # Determine if task actually succeeded
            # Task succeeds if:
            # 1. Instructions were generated
            # 2. At least one action succeeded OR no actions needed (just navigation)
            # 3. If navigation was expected, URL should have changed
            task_actually_succeeded = False
            
            if len(instructions) == 0:
                # No instructions - check if navigation happened
                if url and current_url and current_url != "about:blank" and current_url != pre_nav_url:
                    task_actually_succeeded = True
                    print("✅ Task succeeded: Navigation completed")
                elif url and (current_url == "about:blank" or current_url == pre_nav_url):
                    task_actually_succeeded = False
                    print("❌ Task failed: Navigation did not occur (still on about:blank)")
                elif not url and not task_lower.strip():
                    # Empty task
                    task_actually_succeeded = False
                    print("❌ Task failed: Empty task")
                else:
                    # No URL and no instructions - task probably failed
                    task_actually_succeeded = False
                    print("❌ Task failed: No instructions generated and no navigation")
            else:
                # Had instructions - check if any succeeded
                # Consider the task successful if at least one action succeeded.
                # Many real sites are flaky; partial success is still meaningful.
                if actions_succeeded > 0:
                    task_actually_succeeded = True
                    print(f"✅ Task succeeded: {actions_succeeded} actions succeeded ({actions_failed} failed)")
                else:
                    task_actually_succeeded = False
                    print(f"❌ Task failed: No actions succeeded ({actions_failed} failed)")
            
            # Check if we're stuck on about:blank
            if current_url == "about:blank" and url:
                print("⚠️ Warning: Still on about:blank, navigation may have failed")
                task_actually_succeeded = False
            
            result = {
                "task": task,
                "url": current_url,
                "title": current_title,
                "success": task_actually_succeeded,  # Only True if actually succeeded
                "actions_executed": actions_succeeded,
                "actions_failed": actions_failed,
                "total_actions": len(instructions),
                "system_info": self.system_info,
                "capabilities": [
                    "web_navigation",
                    "file_system_access",
                    "system_commands",
                    "screenshots",
                    "downloads",
                    "multi_tab",
                    "data_extraction",
                    "file_upload"
                ]
            }
            
            if callback:
                await callback({
                    "type": "status",
                    "message": "Task completed successfully!",
                    "step": "completion",
                    "result": result
                })
            
            return result
            
            import traceback
            error_msg = str(e)
            error_trace = traceback.format_exc()
            print(f"❌ Task execution error: {error_msg}")
            print(f"Traceback:\n{error_trace}")
            
            if callback:
                try:
                    await callback({
                        "type": "error",
                        "message": error_msg,
                        "step": "execution",
                        "traceback": error_trace
                    })
                except:
                    pass  # Don't fail if callback fails
            
            # Return error info instead of raising to prevent 500
            return {
                "task": task,
                "success": False,
                "error": error_msg,
                "url": self.page.url if self.page else None,
                "title": None
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "task": task,
                "success": False,
                "error": str(e),
                "url": self.page.url if self.page else None,
                "title": None
            }
        finally:
            # Keep browser open for demo, close in production
            # await self.close()
            pass
    
    async def _execute_action(self, instruction: Dict[str, Any]):
        """Execute a single browser or system action"""
        action = instruction.get("action", "").lower()
        
        # Desktop/system commands that don't need browser
        desktop_actions = ["run_command", "read_file", "write_file", "list_files", "get_system_info"]
        
        # For desktop actions, don't require browser/page
        if action in desktop_actions:
            if action == "run_command":
                command = instruction.get("command")
                if command:
                    # Run system/desktop command
                    print(f"🖥️ Executing desktop command: {command}")
                    try:
                        result = subprocess.run(
                            command,
                            shell=True,
                            capture_output=True,
                            text=True,
                            timeout=60  # Increased timeout for longer commands
                        )
                        print(f"✅ Command executed successfully")
                        print(f"📤 Output:\n{result.stdout}")
                        if result.stderr:
                                print(f"⚠️ Errors:\n{result.stderr}")
                        
                        # Return both stdout and return code
                        return {
                            "stdout": result.stdout,
                            "stderr": result.stderr,
                            "returncode": result.returncode,
                            "success": result.returncode == 0
                        }
                    except subprocess.TimeoutExpired:
                        error_msg = f"Command timed out after 60 seconds: {command}"
                        print(f"❌ {error_msg}")
                        raise Exception(error_msg)
                    except Exception as e:
                        error_msg = f"Command execution failed: {str(e)}"
                        print(f"❌ {error_msg}")
                        raise Exception(error_msg)
            
            elif action == "read_file":
                file_path = instruction.get("path")
                if file_path:
                    file_path = os.path.expanduser(file_path)
                    if os.path.exists(file_path):
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            print(f"File content:\n{content}")
                            return content
                    else:
                        print(f"File not found: {file_path}")
            
            elif action == "write_file":
                file_path = instruction.get("path")
                content = instruction.get("content", "")
                if file_path:
                    file_path = os.path.expanduser(file_path)
                    # Create directory if it doesn't exist
                    os.makedirs(os.path.dirname(file_path) if os.path.dirname(file_path) else '.', exist_ok=True)
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    print(f"File written: {file_path}")
                    return {"success": True, "path": file_path}
            
            elif action == "list_files":
                dir_path = instruction.get("path", ".")
                dir_path = os.path.expanduser(dir_path)
                if os.path.exists(dir_path):
                    files = os.listdir(dir_path)
                    print(f"Files in {dir_path}: {files}")
                    return files
                else:
                    print(f"Directory not found: {dir_path}")
                    raise Exception(f"Directory not found: {dir_path}")
            
            elif action == "get_system_info":
                return self.system_info
        
        # Browser actions require page
        if not self.page and action not in desktop_actions:
            raise Exception(f"Browser page not available for action: {action}")
        
        try:
            if action == "navigate":
                url = instruction.get("url")
                new_tab = instruction.get("new_tab", False)
                if_not_found = instruction.get("if_not_found", False)
                use_existing_context = instruction.get("use_existing_context", False)
                
                # Only navigate if if_not_found is True and we haven't found WhatsApp yet
                if if_not_found and self.use_existing_browser and self.page and "web.whatsapp.com" in self.page.url:
                    print("✅ Skipping navigation - WhatsApp already found in existing tab!")
                    return
                
                if url:
                    # CRITICAL: Always use existing context to avoid new window
                    if not self.context:
                        raise Exception("Browser context not initialized")
                    
                    if new_tab or use_existing_context:
                        # Open in NEW TAB in SAME WINDOW using EXISTING context
                        # This ensures same window, not new window
                        print(f"✅✅✅ Creating new tab using EXISTING context (same window)")
                        print(f"✅✅✅ Context ID: {id(self.context)}")
                        new_page = await self.context.new_page()  # Same window, new tab
                        self.pages.append(new_page)
                        self.page = new_page
                        print(f"✅✅✅ Opened new tab in SAME WINDOW for navigation to {url}")
                        await new_page.goto(url, wait_until="domcontentloaded", timeout=15000)
                        await asyncio.sleep(0.3)
                        await self._handle_common_popups()
                    else:
                        # Use current tab
                        if not self.page:
                            # Create page if doesn't exist
                            self.page = await self.context.new_page()
                            self.pages.append(self.page)
                        await self.page.goto(url, wait_until="domcontentloaded", timeout=15000)
                        await asyncio.sleep(0.3)
                        await self._handle_common_popups()
            
            elif action == "smart_whatsapp_search":
                # Smart search for WhatsApp everywhere
                result = await self._execute_action({"action": "check_whatsapp_in_brave"})
                return result
            
            elif action == "click":
                selector = instruction.get("selector")
                if selector:
                    # Special-case: allow "a h3" (Google result heading) by clicking its parent link.
                    if selector.strip() == "a h3":
                        try:
                            await self.page.wait_for_selector("a:has(h3)", timeout=5000, state="visible")
                            await self.page.click("a:has(h3)", timeout=3000)
                            return
                        except Exception:
                            pass
                    await self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    await self.page.click(selector, timeout=3000)
            
            elif action == "type":
                selector = instruction.get("selector")
                text = instruction.get("text", "")
                if selector:
                    try:
                        await self.page.wait_for_selector(selector, timeout=5000, state="visible")
                        # For contenteditable divs (like WhatsApp), use different method
                        element = await self.page.query_selector(selector)
                        if element:
                            # Check if it's contenteditable
                            is_editable = await element.get_attribute("contenteditable")
                            if is_editable == "true":
                                await element.click(timeout=2000)
                                await asyncio.sleep(0.2)
                                await element.fill("")  # Clear first
                                await element.type(text, delay=30)
                            else:
                                await self.page.fill(selector, text)
                    except Exception as e:
                        # Try alternative: click and type
                        try:
                            await self.page.click(selector, timeout=2000)
                            await asyncio.sleep(0.2)
                            await self.page.keyboard.type(text, delay=30)
                        except Exception as e2:
                            print(f"Error typing in {selector}: {e2}")
            
            elif action == "wait":
                seconds = instruction.get("seconds", 0.5)
                # Cap wait time to max 2 seconds for performance
                seconds = min(seconds, 2.0)
                await asyncio.sleep(seconds)
            
            elif action == "press":
                key = instruction.get("key", "Enter")
                await self.page.keyboard.press(key)
            
            elif action == "scroll":
                direction = instruction.get("direction", "down")
                pixels = instruction.get("pixels", 500)
                if direction == "down":
                    await self.page.evaluate(f"window.scrollBy(0, {pixels})")
                else:
                    await self.page.evaluate(f"window.scrollBy(0, -{pixels})")
            
            elif action == "read_file":
                file_path = instruction.get("path")
                if file_path:
                    # Expand ~ to home directory
                    file_path = os.path.expanduser(file_path)
                    if os.path.exists(file_path):
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            print(f"File content:\n{content}")
                            return content
                    else:
                        print(f"File not found: {file_path}")
            
            elif action == "write_file":
                file_path = instruction.get("path")
                content = instruction.get("content", "")
                if file_path:
                    file_path = os.path.expanduser(file_path)
                    # Create directory if it doesn't exist
                    os.makedirs(os.path.dirname(file_path) if os.path.dirname(file_path) else '.', exist_ok=True)
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    print(f"File written: {file_path}")
            
            elif action == "screenshot":
                path = instruction.get("path", "screenshot.png")
                await self.page.screenshot(path=path, full_page=instruction.get("full_page", False))
                print(f"Screenshot saved: {path}")
            
            elif action == "new_tab":
                # Create NEW TAB in SAME WINDOW (never new window)
                new_page = await self.context.new_page()  # Creates tab in same window
                self.pages.append(new_page)
                self.page = new_page
                print(f"✅ Created new tab in same window")
                url = instruction.get("url")
                if url:
                    await new_page.goto(url, wait_until="domcontentloaded", timeout=15000)
            
            elif action == "check_whatsapp_in_brave":
                # Smart search for WhatsApp everywhere on PC
                print("\n" + "="*60)
                print("🔍 STARTING COMPREHENSIVE WHATSAPP SEARCH")
                print("="*60)
                
                whatsapp_results = await self._find_whatsapp_in_browsers()
                
                print("\n" + "="*60)
                print("📊 SEARCH RESULTS SUMMARY")
                print("="*60)
                print(f"Found: {whatsapp_results['found']}")
                print(f"Source: {whatsapp_results.get('source', 'None')}")
                print("="*60 + "\n")
                
                # Priority: Desktop App > Brave Web > Chrome Web > Edge Web > New Tab
                if whatsapp_results["whatsapp_desktop"]:
                    print("✅✅✅ USING WHATSAPP DESKTOP APP")
                    if not self._is_whatsapp_running():
                        await self._launch_whatsapp_desktop()
                        await asyncio.sleep(3)
                    return "desktop_app"
                
                # Check all browsers in priority order
                for browser_name in ["brave", "chrome", "edge", "firefox", "safari"]:
                    key = f"whatsapp_web_{browser_name}"
                    if whatsapp_results.get(key):
                        print(f"\n✅✅✅ FOUND WHATSAPP IN {browser_name.upper()}!")
                        wa_data = whatsapp_results[key]
                        self.browser = wa_data["browser"]
                        self.context = wa_data["context"]
                        self.page = wa_data["page"]
                        self.pages = self.context.pages
                        self.use_existing_browser = True
                        
                        # Check if already logged in
                        if wa_data.get("logged_in"):
                            print("✅✅✅ WHATSAPP IS ALREADY LOGGED IN!")
                            print("✅✅✅ USING EXISTING LOGGED-IN TAB!")
                            print(f"✅✅✅ URL: {wa_data.get('url', 'N/A')}")
                        else:
                            print("⚠️ WhatsApp found but login status unclear")
                        
                        return f"{browser_name}_web"
                
                print("⚠️ WhatsApp not found in any browser.")
                # Don't return "new_tab" - let the navigate action handle it
                # This ensures we use existing Chrome context (same window)
                print("✅ Will open WhatsApp in new tab using existing Chrome context (same window)")
                return "not_found"
            
            elif action == "switch_tab":
                index = instruction.get("index", 0)
                if 0 <= index < len(self.pages):
                    self.page = self.pages[index]
            
            elif action == "extract":
                selector = instruction.get("selector")
                attribute = instruction.get("attribute", "textContent")
                if selector:
                    elements = await self.page.query_selector_all(selector)
                    results = []
                    for element in elements:
                        if attribute == "textContent":
                            text = await element.text_content()
                            results.append(text)
                        else:
                            value = await element.get_attribute(attribute)
                            results.append(value)
                    return results
            
            elif action == "upload_file":
                selector = instruction.get("selector")
                file_path = instruction.get("file_path")
                if selector and file_path:
                    file_path = os.path.expanduser(file_path)
                    if os.path.exists(file_path):
                        await self.page.set_input_files(selector, file_path)
                        print(f"File uploaded: {file_path}")
            
            elif action == "select_option":
                selector = instruction.get("selector")
                value = instruction.get("value")
                values = instruction.get("values", [value] if value else [])
                if selector:
                    await self.page.wait_for_selector(selector, timeout=5000)
                    await self.page.select_option(selector, values)
                    print(f"Selected option: {values}")
            
            elif action == "hover":
                selector = instruction.get("selector")
                if selector:
                    await self.page.wait_for_selector(selector, timeout=5000)
                    await self.page.hover(selector)
                    print(f"Hovered over: {selector}")
            
            elif action == "drag_and_drop":
                from_selector = instruction.get("from")
                to_selector = instruction.get("to")
                if from_selector and to_selector:
                    await self.page.wait_for_selector(from_selector, timeout=5000)
                    await self.page.wait_for_selector(to_selector, timeout=5000)
                    await self.page.drag_and_drop(from_selector, to_selector)
                    print(f"Dragged from {from_selector} to {to_selector}")
            
            elif action == "ask_user":
                prompt = instruction.get("prompt", "Please perform the required action")
                print(f"🛑 HUMAN HANDOFF: {prompt}")
                # Notify frontend/logs
                print("⏳ Waiting for user (simulated 5s pause for MVP)...")
                await asyncio.sleep(5) # Real implementation would wait for API signal
                print("✅ Resuming execution")
            elif action == "evaluate":
                script = instruction.get("script")
                if script:
                    result = await self.page.evaluate(script)
                    print(f"Evaluated script, result: {result}")
                    return result
            
            elif action == "wait_for_element":
                selector = instruction.get("selector")
                timeout = instruction.get("timeout", 10)
                state = instruction.get("state", "visible")
                if selector:
                    await self.page.wait_for_selector(selector, timeout=timeout * 1000, state=state)
                    print(f"Element appeared: {selector}")
            
            elif action == "extract_data":
                selector = instruction.get("selector")
                fields = instruction.get("fields", {})
                all_elements = instruction.get("all", False)
                
                if selector:
                    if fields:
                        # Extract structured data
                        elements = await self.page.query_selector_all(selector)
                        results = []
                        for element in elements:
                            data = {}
                            for field_name, field_selector in fields.items():
                                try:
                                    field_elem = await element.query_selector(field_selector)
                                    if field_elem:
                                        data[field_name] = await field_elem.text_content()
                                except Exception:
                                    data[field_name] = None
                            results.append(data)
                        print(f"Extracted {len(results)} items")
                        return results
                    else:
                        # Extract simple text
                        elements = await self.page.query_selector_all(selector)
                        results = [await el.text_content() for el in elements]
                        print(f"Extracted {len(results)} items")
                        return results
            
            elif action == "fill_form":
                fields = instruction.get("fields", [])
                for field in fields:
                    selector = field.get("selector")
                    value = field.get("value")
                    field_type = field.get("type", "text")
                    
                    if selector and value:
                        await self.page.wait_for_selector(selector, timeout=5000)
                        if field_type == "select":
                            await self.page.select_option(selector, value)
                        elif field_type == "checkbox":
                            is_checked = await self.page.is_checked(selector)
                            if value and not is_checked:
                                await self.page.check(selector)
                            elif not value and is_checked:
                                await self.page.uncheck(selector)
                        else:
                            await self.page.fill(selector, str(value))
                print(f"Filled form with {len(fields)} fields")
            
            elif action == "api_call":
                method = instruction.get("method", "GET").upper()
                url = instruction.get("url")
                headers = instruction.get("headers", {})
                body = instruction.get("body", {})
                
                if url:
                    async with aiohttp.ClientSession() as session:
                        async with session.request(method, url, headers=headers, json=body if body else None) as response:
                            result = await response.json() if response.content_type == 'application/json' else await response.text()
                            print(f"API call {method} {url}: {response.status}")
                            return result
            
            elif action == "download_file":
                url = instruction.get("url")
                path = instruction.get("path", "download")
                if url:
                    async with self.page.expect_download() as download_info:
                        await self.page.goto(url)
                    download = await download_info.value
                    await download.save_as(path)
                    print(f"Downloaded file to: {path}")
            
            elif action == "wait_for_download":
                # Wait for download to complete
                async with self.page.expect_download() as download_info:
                    pass
                download = await download_info.value
                path = instruction.get("path", download.suggested_filename)
                await download.save_as(path)
                print(f"Download saved: {path}")
            
            elif action == "wait_for_whatsapp_ready":
                # Wait for WhatsApp to be ready (logged in)
                # If we're using existing browser, check login status first
                if self.use_existing_browser:
                    try:
                        await asyncio.sleep(0.5)  # Give page time to load (reduced from 2s)
                        
                        # Check for login indicators
                        qr_selectors = [
                            "div[data-ref] canvas",
                            "div._2EZ_m canvas",
                            "canvas",
                            "div[aria-label*='QR']",
                            "div[data-ref]"
                        ]
                        
                        chat_selectors = [
                            "div[data-testid='chatlist']",
                            "div._2Ts6I",
                            "div[aria-label*='Chat list']",
                            "div[aria-label*='chat list']",
                            "div[role='listbox']",
                            "div[data-testid='conversation-list']"
                        ]
                        
                        # Check if already logged in
                        for selector in chat_selectors:
                            try:
                                chat_list = await self.page.query_selector(selector)
                                if chat_list:
                                    # Double check - no QR code
                                    qr_found = False
                                    for qr_sel in qr_selectors:
                                        qr = await self.page.query_selector(qr_sel)
                                        if qr:
                                            qr_found = True
                                            break
                                    
                                    if not qr_found:
                                        print("✅ WhatsApp is already LOGGED IN - Ready to use!")
                                        return  # Already logged in, skip waiting
                            except:
                                continue
                    except Exception as e:
                        print("⚠️ Login status unclear, waiting for WhatsApp to be ready...")
                        print(f"Error checking login status: {e}")
                
                # Normal wait logic for new tabs (faster)
                max_wait = 10  # Reduced from 30
                waited = 0
                while waited < max_wait:
                    try:
                        qr_code = await self.page.query_selector("div[data-ref] canvas, div._2EZ_m canvas, canvas")
                        if not qr_code:
                            chat_list = await self.page.query_selector(
                                "div[data-testid='chatlist'], div._2Ts6I, div[aria-label*='Chat list'], div[role='listbox']"
                            )
                            if chat_list:
                                print("✅ WhatsApp is ready and logged in!")
                                break
                        await asyncio.sleep(0.5)  # Reduced from 1s
                        waited += 0.5
                    except:
                        await asyncio.sleep(0.5)
                        waited += 0.5
                
                if waited >= max_wait:
                    print("⚠️ Warning: WhatsApp may not be fully loaded. Continuing anyway...")
            
            elif action == "whatsapp_search_contact":
                contact_name = instruction.get("contact", "")
                # Try multiple selectors for search box
                search_selectors = [
                    "div[contenteditable='true'][data-tab='3']",
                    "div[contenteditable='true'][data-tab='9']",
                    "div[contenteditable='true'][role='textbox'][data-tab='3']",
                    "div[aria-label*='Search']",
                    "div[title*='Search']"
                ]
                
                for selector in search_selectors:
                    try:
                        element = await self.page.query_selector(selector)
                        if element:
                            await element.click(timeout=2000)
                            await asyncio.sleep(0.2)  # Reduced from 0.5s
                            await element.fill("")
                            await element.type(contact_name, delay=30)  # Faster typing
                            await asyncio.sleep(1)  # Reduced from 2s
                            # Press Enter or click first result
                            await self.page.keyboard.press("Enter")
                            print(f"Searched for contact: {contact_name}")
                            break
                    except:
                        continue
            
            elif action == "whatsapp_send_message":
                message = instruction.get("message", "")
                # Try multiple selectors for message input
                message_selectors = [
                    "div[contenteditable='true'][data-tab='10']",
                    "div[contenteditable='true'][data-tab='11']",
                    "div[contenteditable='true'][role='textbox']",
                    "div[contenteditable='true'][aria-label*='Type a message']",
                    "div[contenteditable='true'][title*='Type a message']",
                    "div[contenteditable='true'][data-testid='conversation-compose-box-input']"
                ]
                
                for selector in message_selectors:
                    try:
                        element = await self.page.query_selector(selector)
                        if element:
                            await element.click(timeout=2000)
                            await asyncio.sleep(0.2)  # Reduced from 0.5s
                            await element.fill("")
                            await element.type(message, delay=30)  # Faster typing
                            await asyncio.sleep(0.2)  # Reduced from 0.5s
                            await self.page.keyboard.press("Enter")
                            print(f"Message sent: {message}")
                            break
                    except:
                        continue
            
            elif action == "ask_user":
                prompt = instruction.get("prompt", "Please perform the required action")
                print(f"🛑 HUMAN HANDOFF: {prompt}")
                # Notify frontend/logs
                print("⏳ Waiting for user (simulated 5s pause for MVP)...")
                await asyncio.sleep(5) # Real implementation would wait for API signal
                print("✅ Resuming execution")
            elif action == "evaluate":
                script = instruction.get("script")
                if script:
                    result = await self.page.evaluate(script)
                    return result
            
            elif action == "get_system_info":
                return self.system_info
            
            elif action == "list_files":
                directory = instruction.get("directory", ".")
                directory = os.path.expanduser(directory)
                if os.path.exists(directory):
                    files = os.listdir(directory)
                    return files
            
            elif action == "execute_js":
                script = instruction.get("script")
                if script:
                    result = await self.page.evaluate(script)
                    return result
            else:
                raise Exception(f"Unknown action: {action}")
        
        except Exception as e:
            print(f"Error executing action {action}: {e}")
            raise  # Re-raise to be caught by caller

