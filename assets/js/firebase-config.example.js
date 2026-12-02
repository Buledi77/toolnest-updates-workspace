// Copy to firebase-config.js, fill the public web-app values, and restrict the API key
// to this site's domains. Enable Anonymous Authentication, then deploy firestore.rules
// and firestore.indexes.json, then deploy the review aggregate function.
// Only trusted moderation code should publish reviews.
// Add <meta name="toolnest-firebase-enabled" content="true"> to site pages only
// after this file has been deployed as firebase-config.js.
export const firebaseConfig = {
  apiKey: "YOUR_FIREBASE_WEB_API_KEY",
  authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
  projectId: "YOUR_PROJECT_ID",
  appId: "YOUR_FIREBASE_WEB_APP_ID"
};
