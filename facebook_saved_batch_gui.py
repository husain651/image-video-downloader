import json
import csv
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from http.cookiejar import MozillaCookieJar
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from urllib.parse import urlparse

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
except ImportError:
    webdriver = None
    Options = None


APP_NAME = "Social Media Image & Video Downloader"
PORT = 9222
PROFILE_DIR = Path.home() / "FacebookSavedDownloaderChromeProfile"
DEFAULT_OUT = Path.home() / "Downloads" / "Social Media"
APP_DATA_DIR = Path.home() / ".social_media_downloader"
SETTINGS_FILE = APP_DATA_DIR / "settings.json"
HISTORY_FILE = APP_DATA_DIR / "history.json"


def social_site(url):
    try:
        host = (urlparse(url).hostname or "").lower()
        if host == "facebook.com" or host.endswith(".facebook.com"):
            return "facebook"
        if host == "instagram.com" or host.endswith(".instagram.com"):
            return "instagram"
    except Exception:
        pass
    return None


def is_supported_url(url):
    return social_site(url) is not None


def is_media_url(url):
    site = social_site(url)
    if not site:
        return False
    path = urlparse(url).path.lower()
    if site == "instagram":
        return any(part in path for part in ("/p/", "/reel/", "/reels/", "/tv/"))
    return (
        any(part in path for part in (
            "/reel/", "/reels/", "/watch/", "/videos/", "/video.php",
            "/share/v/", "/photo/", "/photos/", "/permalink.php",
            "/posts/", "/share/p/"
        ))
        or path.rstrip("/") == "/watch"
    )


def is_collection_url(url):
    return social_site(url) == "facebook" and "/saved" in urlparse(url).path.lower()


class App:
    def __init__(self, root):
        self.root = root
        root.title(APP_NAME)
        root.geometry("820x650")
        root.minsize(700, 560)
        self.q = queue.Queue()
        self.busy = False
        self.collection_url = tk.StringVar(
            value="https://www.facebook.com/saved/"
        )
        self.output_dir = tk.StringVar(value=str(DEFAULT_OUT))
        self.quality = tk.StringVar(value="Best available")
        self.image_format = tk.StringVar(value="PNG")
        self.organize_files = tk.BooleanVar(value=True)
        self.skip_duplicates = tk.BooleanVar(value=True)
        self.notify_when_done = tk.BooleanVar(value=True)
        self.driver = None
        self.links = []
        self.history = self._load_json(HISTORY_FILE, [])
        self._load_settings()

        self._ui()
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        root.after(120, self._poll)

    @staticmethod
    def _load_json(path, fallback):
        try:
            with path.open("r", encoding="utf-8") as handle:
                value = json.load(handle)
            return value if isinstance(value, type(fallback)) else fallback
        except (OSError, json.JSONDecodeError):
            return fallback

    def _load_settings(self):
        settings = self._load_json(SETTINGS_FILE, {})
        self.output_dir.set(settings.get("output_dir", str(DEFAULT_OUT)))
        self.quality.set(settings.get("quality", "Best available"))
        self.image_format.set(settings.get("image_format", "PNG"))
        self.organize_files.set(settings.get("organize_files", True))
        self.skip_duplicates.set(settings.get("skip_duplicates", True))
        self.notify_when_done.set(settings.get("notify_when_done", True))

    def _save_settings(self):
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        settings = {
            "output_dir": self.output_dir.get(),
            "quality": self.quality.get(),
            "image_format": self.image_format.get(),
            "organize_files": self.organize_files.get(),
            "skip_duplicates": self.skip_duplicates.get(),
            "notify_when_done": self.notify_when_done.get(),
        }
        SETTINGS_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")

    def _save_history(self):
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        HISTORY_FILE.write_text(json.dumps(self.history[-1000:], indent=2), encoding="utf-8")

    def _on_close(self):
        if self.busy:
            if not messagebox.askyesno("Download running", "A task is still running. Close the app anyway?"):
                return
        try:
            self._save_settings()
        except OSError as exc:
            messagebox.showwarning("Settings", f"Could not save settings: {exc}")
        self.root.destroy()

    def _ui(self):
        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=APP_NAME, font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(
            frame,
            text=("Paste an Instagram post/Reel URL, a Facebook photo/video URL, or your Facebook "
                  "Saved collection URL. Open it in the dedicated Chrome profile, sign in "
                  "yourself if needed, scan a Saved collection, then download accessible "
                  "photos, carousel items, and videos to your chosen folder."),
            wraplength=770
        ).pack(anchor="w", pady=(6, 12))

        ttk.Label(frame, text="Instagram / Facebook URL (individual post or Facebook Saved collection):").pack(anchor="w")
        ttk.Entry(frame, textvariable=self.collection_url).pack(fill="x", pady=(4, 10))

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(0, 10))
        ttk.Button(row, text="1. Open URL in Chrome", command=self.open_chrome).pack(side="left")
        ttk.Button(row, text="2. Scan collection", command=self.scan).pack(side="left", padx=8)
        ttk.Button(row, text="Clear links", command=self.clear_links).pack(side="left")
        ttk.Button(row, text="Open save folder", command=self.open_output_folder).pack(side="right")

        ttk.Label(frame, text="Found media links (you can review these before downloading):").pack(anchor="w")
        self.link_box = tk.Text(frame, height=8, wrap="word")
        self.link_box.pack(fill="x", pady=(4, 10))

        folder = ttk.Frame(frame)
        folder.pack(fill="x", pady=(0, 8))
        ttk.Label(folder, text="Save folder:").pack(side="left")
        ttk.Entry(folder, textvariable=self.output_dir).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(folder, text="Browse…", command=self.browse).pack(side="right")

        opts = ttk.Frame(frame)
        opts.pack(fill="x", pady=(0, 8))
        ttk.Label(opts, text="Quality:").pack(side="left")
        cb = ttk.Combobox(
            opts, textvariable=self.quality, state="readonly", width=22,
            values=("Best available", "Up to 1080p", "Up to 720p", "Smaller file")
        )
        cb.current(0)
        cb.pack(side="left", padx=8)
        ttk.Label(opts, text="Image format:").pack(side="left", padx=(12, 0))
        image_cb = ttk.Combobox(
            opts, textvariable=self.image_format, state="readonly", width=10,
            values=("Original", "PNG", "JPG/JPEG", "WEBP")
        )
        image_cb.current(1)
        image_cb.pack(side="left", padx=8)
        self.download_btn = ttk.Button(opts, text="3. Download photos & videos", command=self.download)
        self.download_btn.pack(side="right")

        prefs = ttk.Frame(frame)
        prefs.pack(fill="x", pady=(0, 8))
        ttk.Checkbutton(prefs, text="Organize by platform", variable=self.organize_files).pack(side="left")
        ttk.Checkbutton(prefs, text="Skip URLs in download history", variable=self.skip_duplicates).pack(side="left", padx=10)
        ttk.Checkbutton(prefs, text="Notify when finished", variable=self.notify_when_done).pack(side="left")

        tools = ttk.Frame(frame)
        tools.pack(fill="x", pady=(0, 6))
        ttk.Button(tools, text="View history", command=self.show_history).pack(side="left")
        ttk.Button(tools, text="Export history CSV", command=self.export_history).pack(side="left", padx=8)
        ttk.Button(tools, text="Load failed URLs for retry", command=self.load_failed_urls).pack(side="left")

        self.progress = ttk.Progressbar(frame, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(3, 8))
        ttk.Label(frame, text="Activity:").pack(anchor="w")
        self.log = tk.Text(frame, height=9, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=(4, 8))
        ttk.Label(
            frame,
            text=("Important: Facebook Saved collections load items gradually; scroll/load items in Chrome before scanning. "
                  "Instagram/Facebook may change their page structure or restrict downloads. The app does not "
                  "bypass privacy restrictions; download only content you own or have permission to save."),
            wraplength=770
        ).pack(anchor="w")

    def log_line(self, s):
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def browse(self):
        p = filedialog.askdirectory(initialdir=self.output_dir.get() or str(Path.home()))
        if p:
            self.output_dir.set(p)

    def open_output_folder(self):
        folder = Path(self.output_dir.get()).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(str(folder))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as exc:
            messagebox.showerror("Open folder", str(exc))

    def show_history(self):
        win = tk.Toplevel(self.root)
        win.title("Download history")
        win.geometry("760x420")
        listing = tk.Text(win, wrap="none")
        listing.pack(fill="both", expand=True, padx=10, pady=10)
        if not self.history:
            listing.insert("end", "No downloads recorded yet.")
        else:
            for item in reversed(self.history[-300:]):
                listing.insert("end", f"{item.get('date', '')} | {item.get('status', '')} | {item.get('url', '')}\n")
        listing.configure(state="disabled")

    def load_failed_urls(self):
        failed = list(dict.fromkeys(
            item.get("url") for item in self.history
            if item.get("status") == "failed" and item.get("url")
        ))
        if not failed:
            messagebox.showinfo("Retry failed downloads", "There are no failed URLs in the history.")
            return
        self.link_box.delete("1.0", "end")
        self.link_box.insert("1.0", "\n".join(failed))
        self.log_line(f"Loaded {len(failed)} failed URL(s). Click Download to retry them.")

    def export_history(self):
        if not self.history:
            messagebox.showinfo("Export history", "There is no download history to export yet.")
            return
        path = filedialog.asksaveasfilename(
            title="Export download history", defaultextension=".csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
            initialfile="social_media_download_history.csv"
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=("date", "platform", "status", "url", "folder"))
            writer.writeheader()
            writer.writerows(self.history)
        self.log_line(f"Exported download history to {path}")

    def open_chrome(self):
        url = self.collection_url.get().strip()
        if not is_supported_url(url):
            messagebox.showerror("Check URL", "Enter a valid Instagram or Facebook URL.")
            return
        if not Path.exists(Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe"):
            # Still try PATH / standard Chrome installation locations below.
            pass
        chrome_candidates = [
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        ]
        chrome = next((p for p in chrome_candidates if p.exists()), None)
        if chrome is None:
            messagebox.showerror("Chrome not found", "Could not find chrome.exe. Install Google Chrome, then try again.")
            return
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen([
                str(chrome),
                f"--remote-debugging-port={PORT}",
                f"--user-data-dir={PROFILE_DIR}",
                "--no-first-run",
                "--no-default-browser-check",
                url
            ])
            self.log_line("Opened the supplied URL in a dedicated Chrome profile.")
            self.log_line("Sign in to Instagram/Facebook yourself if prompted. This profile is separate from your normal Chrome profile.")
        except Exception as e:
            messagebox.showerror("Could not open Chrome", str(e))

    def _attach(self):
        if webdriver is None:
            raise RuntimeError("Selenium is missing. Run: python -m pip install -r requirements.txt")
        options = Options()
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{PORT}")
        return webdriver.Chrome(options=options)

    def scan(self):
        if self.busy:
            return
        url = self.collection_url.get().strip()
        if not is_supported_url(url) or not is_collection_url(url):
            messagebox.showerror("Scan collection", "Scanning is for a Facebook Saved collection URL. For an individual Instagram/Facebook post, paste the URL and download directly.")
            return
        self.busy = True
        threading.Thread(target=self._scan_worker, args=(url,), daemon=True).start()

    def _scan_worker(self, url):
        try:
            driver = self._attach()
            self.driver = driver
            # Navigate to the collection in the dedicated, user-authenticated Chrome session.
            driver.get(url)
            time.sleep(6)
            self.q.put(("log", "Scanning visible collection links. If Facebook asks you to sign in, do so in the opened Chrome window and click Scan again."))
            found = set()
            # More specific selectors targeting Facebook's saved items
            selectors = [
                "a[href*='/reel/']",
                "a[href*='/reels/']",
                "a[href*='/watch/']",
                "a[href*='/videos/']",
                "a[href*='/video.php']",
                "a[href*='/share/v/']",
                "a[href*='/photo/']",
                "a[href*='/photos/']",
                "a[href*='/permalink.php']",
                "a[href*='/posts/']",
                "a[href*='/share/p/']",
            ]
            # Scroll to allow the collection's lazy-loaded items to appear.
            self.q.put(("log", "Scrolling to load more items..."))
            for i in range(30):
                for selector in selectors:
                    try:
                        anchors = driver.find_elements("css selector", selector)
                        for a in anchors:
                            try:
                                href = a.get_attribute("href")
                                if href and is_media_url(href):
                                    clean_url = href.split("?__tn__=")[0].split("&__tn__=")[0]
                                    found.add(clean_url)
                            except Exception:
                                pass
                    except Exception:
                        pass
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1.5)
                self.q.put(("log", f"Scroll pass {i+1}/30, found {len(found)} links so far..."))
            # One last pass after scrolling.
            self.q.put(("log", "Final scan pass..."))
            for selector in selectors:
                try:
                    anchors = driver.find_elements("css selector", selector)
                    for a in anchors:
                        try:
                            href = a.get_attribute("href")
                            if href and is_media_url(href):
                                clean_url = href.split("?__tn__=")[0].split("&__tn__=")[0]
                                found.add(clean_url)
                        except Exception:
                            pass
                except Exception:
                    pass
            self.links = sorted(found)
            self.q.put(("links", self.links))
            self.q.put(("log", f"Scan finished. Found {len(self.links)} possible photo/video link(s)."))
            if not self.links:
                self.q.put(("log", "No links were detected. Facebook may use a different page layout, or the collection may not have loaded. Try scrolling manually in Chrome, then scan again."))
        except Exception as e:
            self.q.put(("log", f"Scan failed: {e}"))
            self.q.put(("log", "Make sure you clicked 'Open URL in Chrome' and that the dedicated Chrome window is still open."))
        finally:
            self.q.put(("busy", False))

    def clear_links(self):
        self.links = []
        self.link_box.delete("1.0", "end")
        self.log_line("Cleared found links.")

    def _cookie_file_from_driver(self, driver, folder):
        cookie_path = folder / ".social_media_session_cookies.txt"
        jar = MozillaCookieJar(str(cookie_path))
        from http.cookiejar import Cookie
        for c in driver.get_cookies():
            domain = c.get("domain", "")
            if not domain:
                continue
            expiry = c.get("expiry")
            cookie = Cookie(
                version=0,
                name=c["name"],
                value=c.get("value", ""),
                port=None, port_specified=False,
                domain=domain, domain_specified=domain.startswith("."),
                domain_initial_dot=domain.startswith("."),
                path=c.get("path", "/"), path_specified=True,
                secure=bool(c.get("secure", False)),
                expires=int(expiry) if expiry else None,
                discard=not bool(expiry),
                comment=None, comment_url=None,
                rest={"HttpOnly": c.get("httpOnly", False), "SameSite": c.get("sameSite", "")},
                rfc2109=False
            )
            jar.set_cookie(cookie)
        jar.save(ignore_discard=True, ignore_expires=True)
        return cookie_path

    def download(self):
        if self.busy:
            return
        # Merge links the user may have pasted/edited with scanned links.
        pasted = [
            x.strip() for x in self.link_box.get("1.0", "end").splitlines()
            if x.strip() and is_media_url(x.strip())
        ]
        urls = list(dict.fromkeys(self.links + pasted))
        if not urls:
            direct_url = self.collection_url.get().strip()
            if is_media_url(direct_url):
                urls = [direct_url]
            else:
                messagebox.showinfo("No links", "Scan a Facebook Saved collection, or enter an individual Instagram/Facebook post URL.")
                return
        known_successes = {item.get("url") for item in self.history if item.get("status") == "success"}
        if self.skip_duplicates.get():
            skipped = [url for url in urls if url in known_successes]
            urls = [url for url in urls if url not in known_successes]
            if skipped:
                self.log_line(f"Skipped {len(skipped)} URL(s) already in successful download history.")
        if not urls:
            messagebox.showinfo("Already downloaded", "All supplied URLs are already in successful download history. Uncheck duplicate detection to download them again.")
            return
        if yt_dlp is None or webdriver is None:
            messagebox.showerror(
                "Dependencies missing",
                "Install dependencies with:\npython -m pip install -r requirements.txt"
            )
            return
        folder = Path(self.output_dir.get()).expanduser()
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            messagebox.showerror("Folder error", str(e))
            return
        self.busy = True
        self.download_btn.configure(state="disabled")
        self.progress.configure(value=0, maximum=len(urls))
        prefs = {
            "quality": self.quality.get(),
            "image_format": self.image_format.get(),
            "organize_files": self.organize_files.get(),
            "notify_when_done": self.notify_when_done.get(),
        }
        try:
            self._save_settings()
        except OSError as exc:
            self.log_line(f"Could not save settings: {exc}")
        threading.Thread(target=self._download_worker, args=(urls, folder, prefs), daemon=True).start()

    def _record_history(self, url, status, folder):
        self.history.append({
            "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "platform": social_site(url) or "unknown",
            "status": status,
            "url": url,
            "folder": str(folder),
        })

    def _organize_new_files(self, folder, before_files, url):
        platform_folder = folder / (social_site(url) or "Other").title()
        moved = 0
        for path in list(folder.iterdir()):
            if not path.is_file() or path in before_files or path.name.startswith(".social_media_session_"):
                continue
            suffix = path.suffix.lower()
            if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}:
                kind = "Images"
            elif suffix in {".mp4", ".mkv", ".webm", ".mov", ".m4v"}:
                kind = "Videos"
            else:
                kind = "Other"
            target_dir = platform_folder / kind
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / path.name
            index = 1
            while target.exists():
                target = target_dir / f"{path.stem}_{index}{path.suffix}"
                index += 1
            try:
                path.replace(target)
                moved += 1
            except OSError as exc:
                self.q.put(("log", f"Could not organize {path.name}: {exc}"))
        if moved:
            self.q.put(("log", f"Organized {moved} file(s) under {platform_folder}"))

    def _convert_new_images(self, folder, before_files, selected_format):
        """Convert image files created during the current URL download; videos are untouched."""
        if selected_format == "Original":
            return 0
        if Image is None:
            raise RuntimeError("Pillow is missing. Install it with: py -m pip install Pillow")

        formats = {
            "PNG": ("PNG", ".png"),
            "JPG/JPEG": ("JPEG", ".jpg"),
            "WEBP": ("WEBP", ".webp"),
        }
        pil_format, extension = formats[selected_format]
        image_extensions = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
        converted = 0
        for path in folder.iterdir():
            if not path.is_file() or path in before_files or path.suffix.lower() not in image_extensions:
                continue
            try:
                with Image.open(path) as source:
                    frame = source.convert("RGBA" if pil_format == "PNG" else "RGB")
                    if pil_format == "JPEG" and source.mode in ("RGBA", "LA"):
                        rgba = source.convert("RGBA")
                        background = Image.new("RGB", rgba.size, (255, 255, 255))
                        background.paste(rgba, mask=rgba.getchannel("A"))
                        frame = background
                    target = path.with_suffix(extension)
                    counter = 1
                    while target.exists() and target != path:
                        target = path.with_name(f"{path.stem}_{counter}{extension}")
                        counter += 1
                    frame.save(target, format=pil_format)
                if path.suffix.lower() != extension:
                    path.unlink(missing_ok=True)
                converted += 1
            except Exception as exc:
                self.q.put(("log", f"Could not convert {path.name}: {exc}"))
        return converted

    def _download_with_gallery_dl(self, url, cookie_path, folder):
        """Download image posts/carousels with gallery-dl using the signed-in session."""
        cmd = [
            sys.executable, "-m", "gallery_dl",
            "--cookies", str(cookie_path),
            "-D", str(folder),
            url,
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True)

    def _download_worker(self, urls, folder, prefs):
        cookie_path = None
        succeeded = 0
        try:
            driver = self.driver or self._attach()
            self.driver = driver
            # Cookies are exported locally from the dedicated browser session and removed afterward.
            cookie_path = self._cookie_file_from_driver(driver, folder)
        except Exception as e:
            self.q.put(("log", f"Could not read the signed-in Chrome session: {e}"))
            self.q.put(("log", "Click 'Open URL in Chrome' and sign in to the relevant account in that browser profile."))
            self.q.put(("busy", False))
            return

        qlabel = prefs["quality"]
        if qlabel == "Up to 1080p":
            fmt = "best[height<=1080][ext=mp4]/best[height<=1080]/best"
        elif qlabel == "Up to 720p":
            fmt = "best[height<=720][ext=mp4]/best[height<=720]/best"
        elif qlabel == "Smaller file":
            fmt = "worst[ext=mp4]/worst"
        else:
            fmt = "best[ext=mp4]/best"

        try:
            for i, url in enumerate(urls, start=1):
                self.q.put(("log", f"[{i}/{len(urls)}] Downloading {url}"))
                before_files = set(folder.iterdir())
                options = {
                    "outtmpl": str(folder / "%(title).150B [%(id)s].%(ext)s"),
                    "format": fmt,
                    "noplaylist": False,
                    "cookiefile": str(cookie_path),
                    "quiet": True,
                    "no_warnings": True,
                    "windowsfilenames": True,
                    "retries": 2,
                }
                try:
                    with yt_dlp.YoutubeDL(options) as ydl:
                        ydl.download([url])
                    converted = self._convert_new_images(folder, before_files, prefs["image_format"])
                    if converted:
                        self.q.put(("log", f"Converted {converted} image(s) to {prefs['image_format']}."))
                    if prefs["organize_files"]:
                        self._organize_new_files(folder, before_files, url)
                    succeeded += 1
                    self._record_history(url, "success", folder)
                    self.q.put(("log", f"Finished: {url}"))
                except Exception as e:
                    err_msg = str(e)
                    # Instagram carousel/photo posts often contain images rather than video streams.
                    # Try gallery-dl for these URLs when yt-dlp reports no video formats.
                    if "No video formats found" in err_msg or "Unsupported URL" in err_msg:
                        self.q.put(("log", f"yt-dlp could not extract video; trying gallery-dl for {url}..."))
                        try:
                            self._download_with_gallery_dl(url, cookie_path, folder)
                            converted = self._convert_new_images(folder, before_files, prefs["image_format"])
                            if converted:
                                self.q.put(("log", f"Converted {converted} image(s) to {prefs['image_format']}."))
                            if prefs["organize_files"]:
                                self._organize_new_files(folder, before_files, url)
                            succeeded += 1
                            self._record_history(url, "success", folder)
                            self.q.put(("log", f"Finished (gallery-dl): {url}"))
                        except subprocess.CalledProcessError as ge:
                            err_out = (ge.stderr or ge.stdout or str(ge)).strip()
                            self._record_history(url, "failed", folder)
                            self.q.put(("log", f"gallery-dl failed: {url}\\n  {err_out}"))
                        except Exception as ge:
                            self._record_history(url, "failed", folder)
                            self.q.put(("log", f"gallery-dl failed: {url}\\n  {ge}"))
                    else:
                        self._record_history(url, "failed", folder)
                        self.q.put(("log", f"Failed: {url}\\n  {err_msg}"))
                self.q.put(("progress", i))
        finally:
            if cookie_path:
                try:
                    cookie_path.unlink(missing_ok=True)
                except Exception:
                    pass
            try:
                self._save_history()
            except OSError as exc:
                self.q.put(("log", f"Could not save download history: {exc}"))
            self.q.put(("log", f"Finished: {succeeded}/{len(urls)} downloaded successfully."))
            self.q.put(("log", f"Output folder: {folder}"))
            if prefs["notify_when_done"]:
                self.q.put(("notify", f"Finished: {succeeded}/{len(urls)} downloads succeeded."))
            self.q.put(("busy", False))

    def _poll(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "log":
                    self.log_line(payload)
                elif kind == "links":
                    self.links = payload
                    self.link_box.delete("1.0", "end")
                    self.link_box.insert("1.0", "\n".join(payload))
                elif kind == "progress":
                    self.progress.configure(value=payload)
                elif kind == "busy":
                    self.busy = payload
                    if not payload:
                        self.download_btn.configure(state="normal")
                elif kind == "notify":
                    messagebox.showinfo("Downloads finished", payload)
        except queue.Empty:
            pass
        self.root.after(120, self._poll)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
