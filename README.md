# Bangles Stock

Fast, clean, offline-ready web app for searching bangles stock across articles (`Brij`, `KGF`, `IPL`, etc.), colours (English + Hindi + Hinglish search), and sizes (`2.4`, `2.6`, `2.8`).

## iPhone Offline Setup

1. Open the app link in **Safari** on your iPhone.
2. Tap the **Share** button and select **Add to Home Screen**.
3. Wait a second for **"Offline ready"** to appear — after that, the app opens and searches instantly even without internet.

## Updating Stock

1. Edit `stock.rtf` with updated box counts.
2. Regenerate `data.js` and bump the offline service worker cache version:
   ```bash
   python3 build_data.py
   ```
3. Commit and push to GitHub:
   ```bash
   git add -A && git commit -m "Update bangles stock" && git push
   ```
