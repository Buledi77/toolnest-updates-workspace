// Copy to firebase-config.js, fill the public web-app values, and restrict the API key
// to this site's domains. Enable Anonymous Authentication and deploy firestore.rules.
// Only trusted moderation code should publish reviews or update toolReviewStats.
export const firebaseConfig = {
  apiKey: "YOUR_FIREBASE_WEB_API_KEY",
  authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
  projectId: "YOUR_PROJECT_ID",
  appId: "YOUR_FIREBASE_WEB_APP_ID"
};
