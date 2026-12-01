"use strict";

const { initializeApp } = require("firebase-admin/app");
const { FieldValue, getFirestore } = require("firebase-admin/firestore");
const { onDocumentWritten } = require("firebase-functions/v2/firestore");

initializeApp();
const db = getFirestore();

function publishedRating(review) {
  if (!review || review.status !== "published") return null;
  if (typeof review.toolSlug !== "string" ||
      !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(review.toolSlug)) return null;
  if (!Number.isInteger(review.rating) || review.rating < 1 || review.rating > 5) return null;
  if (typeof review.note !== "string" || !review.note.trim()) return null;
  return { toolSlug: review.toolSlug, rating: review.rating };
}

exports.aggregatePublishedReviewStats = onDocumentWritten(
  { document: "publishedReviews/{reviewId}", retry: true },
  async (event) => {
    const before = event.data && event.data.before.exists
      ? publishedRating(event.data.before.data())
      : null;
    const after = event.data && event.data.after.exists
      ? publishedRating(event.data.after.data())
      : null;
    const changes = new Map();

    function adjust(review, countDelta, ratingDelta) {
      if (!review) return;
      const current = changes.get(review.toolSlug) || { countDelta: 0, ratingDelta: 0 };
      current.countDelta += countDelta;
      current.ratingDelta += ratingDelta;
      changes.set(review.toolSlug, current);
    }

    adjust(before, -1, before ? -before.rating : 0);
    adjust(after, 1, after ? after.rating : 0);
    for (const [toolSlug, change] of changes) {
      if (change.countDelta === 0 && change.ratingDelta === 0) changes.delete(toolSlug);
    }
    if (!changes.size) return;

    const eventId = Buffer.from(event.id).toString("base64url");
    const eventRef = db.collection("reviewStatsEvents").doc(eventId);
    const statsRefs = Array.from(changes.keys(), (slug) =>
      db.collection("toolReviewStats").doc(slug)
    );

    await db.runTransaction(async (transaction) => {
      const processed = await transaction.get(eventRef);
      if (processed.exists) return;
      const snapshots = await Promise.all(statsRefs.map((reference) => transaction.get(reference)));
      transaction.create(eventRef, { processedAt: FieldValue.serverTimestamp() });

      snapshots.forEach((snapshot, index) => {
        const change = changes.get(snapshot.id);
        const current = snapshot.exists ? snapshot.data() : {};
        const reviewCount = (Number(current.reviewCount) || 0) + change.countDelta;
        const ratingSum = (Number(current.ratingSum) || 0) + change.ratingDelta;
        if (reviewCount <= 0) {
          transaction.delete(statsRefs[index]);
          return;
        }
        transaction.set(statsRefs[index], {
          reviewCount,
          ratingSum,
          averageRating: ratingSum / reviewCount,
          updatedAt: FieldValue.serverTimestamp()
        });
      });
    });
  }
);
