# Social Media Image & Video Downloader

A Windows desktop GUI for downloading accessible photos, carousel items, and videos from individual Instagram/Facebook URLs, and for scanning a Facebook Saved collection.

## Features
- Individual Instagram post, carousel, and Reel URLs
- Individual Facebook photo, video, and Reel URLs
- Facebook Saved collection scanning
- Opens the supplied URL in a separate Chrome profile
- Sign in manually in Chrome; the app does not ask for your password
- Choose a destination folder with **Browse**
- Download accessible images and videos using yt-dlp

## Install and run

Requirements: Windows, Python 3.8+, Google Chrome.

```powershell
python -m pip install -r requirements.txt
python facebook_saved_batch_gui.py
```

## How to use
1. Paste an Instagram post/Reel URL, Facebook photo/video URL, or Facebook Saved collection URL.
2. Click **Open URL in Chrome**. The app opens the supplied URL in a separate Chrome profile.
3. Sign in to Instagram or Facebook manually if prompted.
4. For a Facebook Saved collection, return to the app and click **Scan collection**. It scrolls the page and collects supported media links. Review or edit the links if needed.
5. Choose the destination folder using **Browse**.
6. Click **Download photos & videos**. For an individual supported Instagram/Facebook URL, paste it in the URL field and download directly without scanning.

## Notes
- Instagram carousel posts may contain multiple media items; yt-dlp is configured to process playlist entries.
- Download availability depends on account access, platform restrictions, and yt-dlp extractor support.
- Scanning currently targets Facebook Saved collections. Instagram individual post/Reel URLs are supported directly; Instagram Saved collections are not scanned in this version.
- Keep the dedicated Chrome window open while downloading so the app can read its authentication cookies.
- Only download content you own or have permission to save. The app does not bypass privacy controls or access restrictions.
- Platform terms and copyright rules may apply.


### Image output formats
Choose Original, PNG, JPG/JPEG, or WEBP in the Image format dropdown. The selected format is applied to newly downloaded image files; video files are not converted. PNG is selected by default. Install dependencies with `py -m pip install --upgrade -r requirements.txt`.

## Safe upgrade features

- Multi-URL queue: paste one supported post URL per line in the links box; duplicates within the list are removed.
- Download history is stored locally in `~/.social_media_downloader/history.json` (Windows: your user home folder) and can be viewed or exported to CSV.
- Optional duplicate detection skips URLs already recorded as successful. Turn it off to download the same URL again.
- Failed URLs can be loaded back into the links box for another attempt.
- Optional organization sorts newly downloaded files into `Instagram` / `Facebook`, then `Images` / `Videos` / `Other` subfolders.
- Output folder, quality, image format and preference toggles are saved locally and restored next time.
- Open save folder and completion notification controls are included.

## Tests

Run the local helper tests with:

```bash
py -m unittest discover -s tests -v
```

These tests check URL classification, image conversion and file organization. They do not test live Instagram/Facebook access; platform extraction can change independently of the app.
