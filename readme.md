# Social Media Image & Video Downloader

A Python desktop application for downloading images and videos from supported Instagram and Facebook URLs. It includes image format conversion, download organization, history and batch download management.

## Features

### Downloading
- Download supported Instagram posts, carousels and Reels.
- Download supported Facebook photos and videos.
- Add multiple URLs to the download queue.
- Process queued downloads.
- Retry failed downloads.
- Use `yt-dlp` for supported media extraction.
- Use `gallery-dl` as a fallback for supported image posts.

### Image Format Options
Choose your preferred image format:

- PNG
- JPG
- JPEG
- WEBP
- Original format

Images are converted after downloading when necessary. Conversion cannot restore quality lost during original compression.

Videos remain in their original supported video formats.

### File Organization
Organize downloaded content into folders:

```text
Downloads/
├── Instagram/
│   ├── Images/
│   ├── Videos/
│   └── Other/
│
└── Facebook/
    ├── Images/
    ├── Videos/
    └── Other/
```

You can also choose your own destination folder.

### Download History
- Keep a record of completed and failed downloads.
- View previously processed URLs.
- Export download history to CSV.
- Retry failed downloads.

### Additional Features
- Duplicate URL detection.
- Saved application settings.
- Completion notifications.
- Dedicated Chrome profile for manual sign-in.
- Open the output folder directly.

---

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer
- Google Chrome
- Internet connection

The application uses:

- Python
- yt-dlp
- gallery-dl
- Selenium
- Pillow

Dependencies are installed through `requirements.txt`.

---

## Installation

### 1. Install Python

Download Python from:

https://www.python.org/downloads/

During installation, enable **Add Python to PATH**.

### 2. Extract the project

Extract the ZIP file into a folder, for example:

```text
C:\Users\YourName\Desktop\SocialDownloader
```

### 3. Open Command Prompt

Open the extracted project folder, click the address bar, type `cmd`, and press Enter.

### 4. Install dependencies

Run:

```cmd
py -m pip install --upgrade -r requirements.txt
```

### 5. Start the application

Run:

```cmd
py facebook_saved_batch_gui.py
```

---

## How to Use

### Download an Individual Post

1. Start the application.
2. Paste a supported Instagram or Facebook URL.
3. Select your destination folder.
4. Choose your preferred image format.
5. Start the download.
6. Wait for the completion message.

### Download Multiple URLs

1. Add your URLs to the download queue.
2. Check that the URLs are correct.
3. Start processing the queue.
4. Monitor the download results.
5. Review failed downloads and retry when appropriate.

### Instagram Sign-In

The application uses a dedicated Chrome profile.

1. Allow Chrome to open.
2. Sign in manually if Instagram requests it.
3. Return to the downloader.
4. Let the download process finish.

This profile is separate from your normal Chrome profile.

---

## Troubleshooting

### Python is not recognized

Try:

```cmd
py --version
```

If this fails, reinstall Python and enable Add Python to PATH.

### Missing Python packages

Run:

```cmd
py -m pip install --upgrade -r requirements.txt
```

### No video formats found

Some Instagram posts contain images rather than videos.

The application can attempt to use `gallery-dl` as a fallback for supported image posts.

### Instagram login required

Open the dedicated Chrome profile and sign in manually if prompted.

### Download failed

Check:

- Your internet connection.
- Whether the URL is valid.
- Whether the content is accessible to your account.
- Whether the required dependencies are installed.

Some platforms may change their systems, which can temporarily affect download compatibility.

### Images downloaded in the wrong format

Check the Image Format setting before starting the download.

If you choose Original, the original downloaded format is retained.

---

## Project Structure

```text
SocialDownloader/
│
├── facebook_saved_batch_gui.py
├── requirements.txt
├── README.md
│
├── tests/
│
└── Other application files
```

The exact project structure may vary by release.

---

## Updating

Before installing an updated version:

1. Close the application.
2. Back up your existing project folder.
3. Extract the new version into a separate folder.
4. Install updated dependencies:

```cmd
py -m pip install --upgrade -r requirements.txt
```

5. Run the application again.

---

## Privacy and Responsible Use

- Only download content you own or have permission to save.
- Respect copyright and platform terms.
- Do not attempt to bypass private-account restrictions.
- Sign in only through the application's dedicated Chrome profile.
- Keep your browser session and cookies private.

---

## Disclaimer

This project is provided for personal and educational use. Instagram and Facebook may change their systems, which can affect download compatibility.

This application is not affiliated with, endorsed by, or officially connected to Instagram, Facebook or Meta.

## License

Add your chosen license before distributing this project publicly.