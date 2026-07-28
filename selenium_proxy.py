"""Selenium + Chrome with an authenticated residential proxy, via a runtime-generated
MV3 extension that answers the proxy auth challenge (no selenium-wire, no MITM).

pip install selenium
QP_USER=... QP_PASS=... python selenium_proxy.py
"""
import json
import os
import tempfile

from selenium import webdriver

USER = os.environ.get("QP_USER", "YOUR_USERNAME") + "-country-us-session-sel1-lifetime-30"
PASS = os.environ.get("QP_PASS", "YOUR_PASSWORD")
HOST = "residentialboson.quantumproxies.io"
PORT = 10000  # sticky port: one IP for the whole browser session

MANIFEST = {
    "manifest_version": 3,
    "name": "proxy-auth",
    "version": "1.0",
    "permissions": ["proxy", "webRequest", "webRequestAuthProvider"],
    "host_permissions": ["<all_urls>"],
    "background": {"service_worker": "bg.js"},
}

BG_JS = f"""
chrome.proxy.settings.set({{
  value: {{ mode: "fixed_servers",
    rules: {{ singleProxy: {{ scheme: "http", host: "{HOST}", port: {PORT} }} }} }},
  scope: "regular"
}});
chrome.webRequest.onAuthRequired.addListener(
  () => ({{ authCredentials: {{ username: "{USER}", password: "{PASS}" }} }}),
  {{ urls: ["<all_urls>"] }},
  ["blocking"]
);
"""


def build_extension() -> str:
    ext_dir = tempfile.mkdtemp(prefix="qp-proxy-ext-")
    with open(os.path.join(ext_dir, "manifest.json"), "w") as f:
        json.dump(MANIFEST, f)
    with open(os.path.join(ext_dir, "bg.js"), "w") as f:
        f.write(BG_JS)
    return ext_dir


if __name__ == "__main__":
    opts = webdriver.ChromeOptions()
    opts.add_argument(f"--load-extension={build_extension()}")
    opts.add_argument("--headless=new")

    driver = webdriver.Chrome(options=opts)
    try:
        driver.get("https://ipinfo.io/json")
        print(driver.find_element("tag name", "body").text)
    finally:
        driver.quit()
