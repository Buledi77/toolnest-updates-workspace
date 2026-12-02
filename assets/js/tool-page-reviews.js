(function () {
  "use strict";

  var section = document.querySelector("[data-tn-live-reviews]");
  var api = window.ToolNestReviews;
  if (!section || !api) return;

  var toolSlug = section.getAttribute("data-tool-slug");
  var summary = section.querySelector("[data-tn-review-summary]");
  var form = section.querySelector("[data-tn-review-form]");
  var feed = section.querySelector("[data-tn-review-feed]");
  var status = section.querySelector("[data-tn-review-status]");
  var unsubscribeReviews = null;
  var unsubscribeStats = null;

  function stars(rating) {
    var filled = Math.max(0, Math.min(5, Math.round(rating)));
    return "★".repeat(filled) + "☆".repeat(5 - filled);
  }

  var headerRating = document.querySelector("[data-tn-header-rating]");

  function renderHeaderRating(stats) {
    if (!headerRating) return;
    var starsEl = document.createElement("span");
    starsEl.className = "pp-stars";
    starsEl.setAttribute("aria-hidden", "true");
    var label = document.createElement("span");
    var link = document.createElement("a");
    link.href = "#user-reviews";
    if (stats.count > 0) {
      starsEl.textContent = stars(stats.averageRating);
      label.textContent = stats.averageRating.toFixed(1) + " / 5 from " + stats.count + " " +
        (stats.count === 1 ? "review" : "reviews") + (stats.source === "local" ? " (this browser)" : "");
      link.textContent = "Read reviews";
    } else {
      starsEl.textContent = stars(0);
      label.textContent = "No published ratings yet";
      link.textContent = "Be the first to review";
    }
    headerRating.replaceChildren(starsEl, label, link);
  }

  function renderSummary() {
    var stats = api.getStats(toolSlug);
    renderHeaderRating(stats);
    if (!summary) return;
    if (stats.count > 0) {
      summary.textContent = stars(stats.averageRating) + " " +
        stats.averageRating.toFixed(1) + " / 5 · " + stats.count + " " +
        (stats.count === 1 ? "review" : "reviews") +
        (stats.source === "local" ? " · local preview only" : " · published");
      summary.dataset.source = stats.source;
    } else {
      summary.textContent = stats.source === "local"
        ? "No local reviews saved in this browser yet."
        : "No published ratings yet.";
      summary.dataset.source = stats.source;
    }
  }

  function renderReviews(reviews) {
    if (!feed) return;
    feed.replaceChildren();
    reviews.forEach(function (review) {
      var card = document.createElement("article");
      card.className = "tn-review-card";
      var header = document.createElement("header");
      var author = document.createElement("strong");
      author.textContent = review.author || "Anonymous reviewer";
      var rating = document.createElement("span");
      rating.className = "tn-review-stars";
      rating.textContent = stars(review.rating);
      rating.setAttribute("aria-label", review.rating + " out of 5 stars");
      var verdict = document.createElement("p");
      verdict.textContent = review.verdict || "Shared experience";
      var note = document.createElement("p");
      note.textContent = review.note;
      header.append(author, rating);
      card.append(header, verdict, note);
      feed.appendChild(card);
    });
  }

  function showStatus(message, state) {
    if (!status) return;
    status.textContent = message;
    status.dataset.state = state || "";
  }

  if (summary) {
    renderSummary();
    unsubscribeStats = api.subscribeStats(renderSummary);
    api.watchStats([toolSlug]);
  }
  unsubscribeReviews = api.subscribeToolReviews(toolSlug, renderReviews);

  if (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      var button = form.querySelector('button[type="submit"]');
      if (button) button.disabled = true;
      var fields = new FormData(form);
      try {
        var result = await api.submitReview({
          toolSlug: toolSlug,
          rating: Number(fields.get("rating")),
          author: String(fields.get("author") || "").trim(),
          verdict: String(fields.get("verdict") || ""),
          note: String(fields.get("note") || "").trim()
        });
        form.reset();
        showStatus(
          result.mode === "firebase"
            ? "Review submitted. It will appear in public ratings after moderation."
            : result.storageAvailable
              ? "Review saved in this browser only; it is not included in public ratings."
              : "Browser storage is blocked; this review will last only for this page session.",
          ""
        );
      } catch (error) {
        console.error("ToolNest could not submit this tool-page review.", error);
        showStatus(error.message || "Review submission failed. Please try again.", "error");
      } finally {
        if (button) button.disabled = false;
      }
    });
  }

  showStatus(api.getStatus().message, "");
  window.addEventListener("toolnest:reviews-status", function (event) {
    if (!event.detail) return;
    showStatus(event.detail.message, event.detail.mode === "error" ? "error" : "");
    renderSummary();
  });
  window.addEventListener("pagehide", function () {
    if (unsubscribeReviews) unsubscribeReviews();
    if (unsubscribeStats) unsubscribeStats();
  }, { once: true });
})();
