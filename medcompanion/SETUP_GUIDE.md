# MedCompanion Setup Guide

This guide will walk you through setting up MedCompanion locally from scratch.

## Prerequisites
Before you begin, ensure you have the following installed:
- **Node.js**: v18 or newer (for the React Frontend)
- **Python**: 3.14.2 (for the FastAPI Backend)
- **Git**: (Optional) for version control

## Step 1: Firebase Configuration (Database, Storage, Auth)
MedCompanion relies heavily on Firebase. You need to create a project and set up its services.

1. Go to the [Firebase Console](https://console.firebase.google.com/) and create a **New Project**.
2. **Authentication**:
   - Go to Build -> Authentication -> Get Started.
   - Enable the **Email/Password** sign-in method.
3. **Firestore Database**:
   - Go to Build -> Firestore Database -> Create Database.
   - Start in **Test Mode** (or update security rules later) and choose a location.
4. **Cloud Storage**:
   - Go to Build -> Storage -> Get Started.
   - Start in **Test Mode** and select a location.
5. **Get Frontend Config**:
   - Go to Project Settings (gear icon) -> General.
   - Under "Your apps", add a new **Web App** (</> icon).
   - Copy the `firebaseConfig` object values. You will need these for the frontend `.env.local`.
6. **Get Backend Service Account Key**:
   - In Project Settings, go to the **Service Accounts** tab.
   - Click **Generate new private key**.
   - Save the downloaded JSON file as `serviceAccountKey.json` inside the `medcompanion/backend/` directory.

## Step 2: Telegram Bot Setup
1. Open the Telegram app and search for **@BotFather**.
2. Send the command `/newbot`.
3. Give your bot a name (e.g., `MedCompanion Test`) and a username (e.g., `MyMedCompanionBot`).
4. BotFather will provide an **HTTP API Token**. Save this for the backend `.env`.

## Step 3: Google Gemini API Key
The AI analysis is powered by Gemini 1.5 Pro.
1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Create a new API Key.
3. Save this key for the backend `.env`.

---

## Step 4: Backend Setup

Navigate to the backend directory:
```bash
cd medcompanion/backend
```

### Configure Environment Variables
Copy the `.env.example` file to create your local `.env`:
```bash
cp .env.example .env
```
Open `medcompanion/backend/.env` and fill in:
- `GCP_PROJECT_ID`: Your Firebase project ID
- `FIREBASE_STORAGE_BUCKET`: `your-project-id.appspot.com`
- `TELEGRAM_BOT_TOKEN`: The token from BotFather
- `GOOGLE_AI_API_KEY`: Your Gemini API key

*(Ensure your `serviceAccountKey.json` from Step 1 is in this folder.)*

### Install Dependencies and Run
Create a virtual environment:
```bash
python -m venv venv
```
Activate the virtual environment:
- **Windows**: `venv\Scripts\activate`
- **Mac/Linux**: `source venv/bin/activate`

Install dependencies:
```bash
pip install -r requirements.txt
```

Start the FastAPI server:
```bash
uvicorn main:app --reload --port 8000
```
Your backend API will now be running at `http://localhost:8000`. You can view the Swagger UI documentation at `http://localhost:8000/docs`.

---

## Step 5: Frontend Setup

Navigate to the frontend directory:
```bash
cd medcompanion/frontend
```

### Configure Environment Variables
Copy the `.env.example` file to `.env.local`:
```bash
cp .env.example .env.local
```
Open `.env.local` and paste the Firebase Web App config values you copied in Step 1.

### Install Dependencies and Run
Install Node packages:
```bash
npm install
```
Start the Vite development server:
```bash
npm run dev
```
The Frontend will now be running at `http://localhost:5173`.

---

## Step 6: Testing the Application
1. **Create a Doctor Account**: Go to `http://localhost:5173/login`, and use the Firebase Console to create your first user, or create a sign-up flow. *(Alternatively, manually add a user in Firebase Auth and use those credentials to login).*
2. **Add a Patient**: In the MedCompanion web dashboard, add a new patient.
3. **Onboarding Code**: Adding a patient will generate a 6-character onboarding code.
4. **Telegram Onboarding**: Open Telegram, search for your bot, and send: `/start <ONBOARDING_CODE>`.
5. **Add a Schedule**: Using the dashboard, create a medicine or exercise schedule for the patient.
6. **Task Completion**: When the scheduled time arrives, the bot will message the patient. The patient can reply with a video to trigger the Gemini / MediaPipe AI processing!

### Note on Telegram Webhooks
For Telegram to send messages back to your local backend, your backend needs to be accessible from the internet. When running locally, use a tool like **ngrok**:
```bash
ngrok http 8000
```
Then, tell Telegram where your webhook is by visiting this URL in your browser:
`https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=<YOUR_NGROK_HTTPS_URL>/api/webhook/telegram`
