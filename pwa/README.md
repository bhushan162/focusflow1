# FocusFlow PWA (iOS Mobile Pomodoro & Task Manager)

FocusFlow is an offline-first Progressive Web App (PWA) tailored for iOS iPhones. It features full standalone display mode (no Safari browser bars), touch gestures, safe area support (Dynamic Island & Notch), local offline persistence, and Web Audio melodic chimes.

## 🚀 Quick Launch (Local iPhone Testing)

1. **Start the local host server:**
   ```powershell
   cd pwa
   npm run dev
   ```
2. Look at the terminal output for the **Network URL** (e.g., `http://192.168.1.50:5173`).
3. Connect your iPhone to the same Wi-Fi network and open that address in **Safari**.

---

## 📱 How to Install on iPhone (Add to Home Screen)

1. Open the app URL in **Safari** on your iPhone.
2. Tap the **Share** button (📤 at the bottom of Safari).
3. Scroll down and tap **"Add to Home Screen"** (`+`).
4. Tap **Add** in the top-right corner.
5. Tap the new **FocusFlow** tomato icon on your iPhone home screen to launch it as a full-screen, standalone iOS app!

---

## 🌐 1-Click Free Cloud Deployment (Recommended for Daily Use)

Because local Wi-Fi hosting requires your laptop to stay on, you can deploy the compiled `pwa/dist` static files for free so you never need your laptop again:

### Option A: Vercel (Easiest)
1. Install Vercel CLI: `npm i -g vercel`
2. Run `vercel deploy --prod ./dist` inside `pwa/`
3. Open the generated `https://focusflow-xyz.vercel.app` on your iPhone and tap **Add to Home Screen**.

### Option B: GitHub Pages
1. Push this repository to GitHub.
2. In repo Settings ➔ Pages, choose to deploy from GitHub Actions or branch.

---

## ✨ Features Ported

1. **Focus Zone & Timer Dial:**
   - SVG circular countdown dial with mode color transitions (Tomato Red for Focus, Emerald Green for Short Break, Purple for Long Break).
   - 1-Click Quick Presets: `[ 25m (DSA) ]` and `[ 50m (Work) ]`.
   - iOS screen-lock resilient timer: recalculates accurately even if phone locks or goes to sleep.
2. **Weekly Sprint Planner:**
   - Horizontal touch-scrolling columns for Master Backlog and Monday–Sunday.
   - Tap-to-move between days and daily capacity pomodoro badges.
3. **Insights & Consistency Heatmap:**
   - Week-over-Week & Month-over-Month productivity trends.
   - Weekly & Monthly Focus Target progress bars.
   - GitHub-style Monthly Consistency Heatmap with tap inspection.
   - Tag Goals & Distribution.
4. **Brain Dump:**
   - Dedicated quick-capture sheet with one-tap promotion to Backlog tasks.
5. **100% Offline & Private:**
   - All tasks, logs, and settings stay on your iPhone in local storage. Zero telemetry or external accounts.
