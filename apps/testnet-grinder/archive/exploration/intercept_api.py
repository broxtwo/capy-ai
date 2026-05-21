"""
Intercept Micro.fun API calls during PvE interaction.
Step 1: Close Brave manually
Step 2: This script relaunches Brave with --remote-debugging-port=9222
Step 3: Playwright connects via CDP (extensions like MetaMask stay active)
Step 4: Navigate to agent page, play PvE, all API calls logged
"""
import asyncio
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from playwright.async_api import async_playwright

# Config
AGENT_URL = "https://www.micro.fun/agent/0xb82CEaFBBcED1cB740cE5Fc60298388F3A37b9b3"
LOG_FILE = "api_intercept_log.json"
CDP_PORT = 9222
BRAVE_EXE = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
BRAVE_USER_DATA = os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data")

captured = []

async def main():
    # Step 1: Kill existing Brave
    print("Killing existing Brave processes...")
    subprocess.run(["taskkill", "/f", "/im", "brave.exe"], 
                   capture_output=True, text=True)
    time.sleep(3)
    
    # Step 2: Launch Brave with remote debugging
    print("Launching Brave with remote debugging on port 9222...")
    proc = subprocess.Popen([
        BRAVE_EXE,
        f"--remote-debugging-port={CDP_PORT}",
        f"--user-data-dir={BRAVE_USER_DATA}",
        "--profile-directory=Default",
        AGENT_URL,
    ])
    print("Waiting for Brave to start...")
    time.sleep(8)  # Wait for Brave to fully start
    
    async with async_playwright() as p:
        # Connect to running Brave via CDP (keeps extensions!)
        browser = await p.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP_PORT}")
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else await context.new_page()
        
        # Intercept ALL requests
        async def on_request(request):
            url = request.url
            # Skip static assets
            if any(ext in url for ext in ['.js', '.css', '.png', '.jpg', '.svg', '.woff', '.ico', '.gif']):
                return
            # Skip common third-party
            if any(d in url for d in ['google', 'facebook', 'twitter', 'analytics', 'sentry', 'cloudflare']):
                return
            
            entry = {
                "time": datetime.now().isoformat(),
                "method": request.method,
                "url": url,
                "headers": dict(request.headers),
                "post_data": request.post_data,
                "resource_type": request.resource_type,
            }
            captured.append(entry)
            print(f"[REQ] {request.method} {url[:120]}")
            if request.post_data:
                print(f"  BODY: {request.post_data[:200]}")
        
        async def on_response(response):
            url = response.url
            # Skip static assets
            if any(ext in url for ext in ['.js', '.css', '.png', '.jpg', '.svg', '.woff', '.ico', '.gif']):
                return
            if any(d in url for d in ['google', 'facebook', 'twitter', 'analytics', 'sentry', 'cloudflare']):
                return
            
            status = response.status
            content_type = response.headers.get("content-type", "")
            
            body = None
            if "json" in content_type or "text" in content_type:
                try:
                    body = await response.text()
                    if len(body) > 500:
                        body = body[:500] + "...[truncated]"
                except:
                    body = "[could not read]"
            
            entry = {
                "time": datetime.now().isoformat(),
                "status": status,
                "url": url,
                "content_type": content_type,
                "body_preview": body,
            }
            captured.append(entry)
            
            # Highlight API calls
            if status != 304 and body and "json" in content_type:
                print(f"[RES] {status} {url[:120]}")
                print(f"  TYPE: {content_type}")
                print(f"  BODY: {body[:300]}")
        
        page.on("request", on_request)
        page.on("response", on_response)
        
        print("="*60)
        print("MICRO.FUN API INTERCEPTOR")
        print("="*60)
        print(f"\nNavigating to: {AGENT_URL}")
        print("Connect wallet manually, then start a PvE battle.")
        print("All API calls will be logged.\n")
        print("Press Ctrl+C when done to save log.\n")
        
        await page.goto(AGENT_URL, wait_until="domcontentloaded")
        
        # Also capture WebSocket frames
        page.on("websocket", lambda ws: print(f"[WS] WebSocket opened: {ws.url}"))
        
        # Wait for user to interact
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            pass
        
        # Save log
        with open(LOG_FILE, "w") as f:
            json.dump(captured, f, indent=2, default=str)
        print(f"\n\nSaved {len(captured)} entries to {LOG_FILE}")
        
        # Print summary of unique API endpoints found
        api_urls = set()
        for entry in captured:
            url = entry.get("url", "")
            if "api" in url.lower() or entry.get("method") == "POST":
                api_urls.add(f"{entry.get('method', 'GET')} {url}")
        
        if api_urls:
            print("\n=== API ENDPOINTS FOUND ===")
            for u in sorted(api_urls):
                print(f"  {u}")
        else:
            print("\nNo obvious API endpoints captured yet.")
        
        await browser.close()  # Disconnects CDP, Brave stays open

if __name__ == "__main__":
    asyncio.run(main())
