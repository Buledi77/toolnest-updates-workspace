(function (global) {
  "use strict";

  var LOCAL_KEY = "toolnest-reviews-v1";
  var FIREBASE_VERSION = "13.4.0";
  var allowedSlugs = new Set();
  var localReviews = [];
  var remoteStats = new Map();
  var requestedStats = new Set();
  var statsListeners = new Set();
  var reviewsListeners = new Set();
  var toolReviewListeners = new Map();
  var toolReviewUnsubscribers = new Map();
  var remoteToolReviews = new Map();
  var statsUnsubscribers = new Map();
  var remoteReviews = [];
  var remote = null;
  var mode = "local";
  var statusMessage = "Reviews are saved only in this browser until Firebase is configured.";
  var localStorageAvailable = true;

  function notifyStatus() {
    var status = { mode: mode, message: statusMessage };
    global.dispatchEvent(new CustomEvent("toolnest:reviews-status", { detail: status }));
  }

  function setStatus(nextMode, message) {
    mode = nextMode;
    statusMessage = message;
    notifyStatus();
  }

  function safeRead(key) {
    if (!localStorageAvailable) return null;
    try {
      return global.localStorage.getItem(key);
    } catch (error) {
      localStorageAvailable = false;
      console.error("ToolNest reviews could not read local storage.", error);
      return null;
    }
  }

  function safeWrite(key, value) {
    if (!localStorageAvailable) return false;
    try {
      global.localStorage.setItem(key, value);
      return true;
    } catch (error) {
      localStorageAvailable = false;
      console.error("ToolNest reviews could not write local storage.", error);
      return false;
    }
  }

  function normalizeReview(review, toolSlug) {
    if (!review || typeof review !== "object") return null;
    var rating = Number(review.rating);
    var note = String(review.note || "").trim();
    if (!Number.isInteger(rating) || rating < 1 || rating > 5 || !note) return null;
    var author = String(review.author || "").trim();
    if (author.toLowerCase() === "verified reader") author = "";
    return {
      toolSlug: toolSlug,
      rating: rating,
      author: author.slice(0, 80),
      verdict: String(review.verdict || "Shared experience").slice(0, 50),
      note: note.slice(0, 2000),
      ts: Number(review.ts) || Date.now()
    };
  }

  function loadLocalReviews() {
    var current = safeRead(LOCAL_KEY);
    if (current) {
      try {
        var parsed = JSON.parse(current);
        if (Array.isArray(parsed)) {
          localReviews = parsed.map(function (row) {
            return normalizeReview(row, row && row.toolSlug);
          }).filter(Boolean);
          return;
        }
      } catch (error) {
        console.error("ToolNest reviews found invalid local review data.", error);
      }
    }

    var catalogElement = document.getElementById("tn-home-catalog");
    if (!catalogElement) return;
    try {
      var catalog = JSON.parse(catalogElement.textContent || "[]");
      var seenSlugs = new Set();
      catalog.forEach(function (tool) {
        if (!tool || !tool.slug || seenSlugs.has(tool.slug)) return;
        seenSlugs.add(tool.slug);
        var legacy = safeRead("tn_rev_" + tool.slug);
        if (!legacy) return;
        try {
          var rows = JSON.parse(legacy);
          if (Array.isArray(rows)) {
            rows.forEach(function (row) {
              var normalized = normalizeReview(row, tool.slug);
              if (normalized) localReviews.push(normalized);
            });
          }
        } catch (error) {
          console.error("ToolNest reviews found invalid legacy review data.", error);
        }
      });
      if (localReviews.length && localStorageAvailable) {
        safeWrite(LOCAL_KEY, JSON.stringify(localReviews));
      }
    } catch (error) {
      console.error("ToolNest reviews could not read the catalog for local migration.", error);
    }
  }

  function localStats(toolSlug) {
    var reviews = localReviews.filter(function (review) {
      return review.toolSlug === toolSlug;
    });
    var total = reviews.reduce(function (sum, review) { return sum + review.rating; }, 0);
    return {
      count: reviews.length,
      averageRating: reviews.length ? total / reviews.length : 0,
      source: "local"
    };
  }

  function getStats(toolSlug) {
    if (remote) {
      return Object.assign(
        { source: "firebase", count: 0, averageRating: 0 },
        remoteStats.get(toolSlug) || {}
      );
    }
    return localStats(toolSlug);
  }

  function notifyStats() {
    statsListeners.forEach(function (listener) { listener(); });
  }

  function subscribeStats(listener) {
    statsListeners.add(listener);
    return function () { statsListeners.delete(listener); };
  }

  function watchStats(toolSlugs) {
    requestedStats = new Set(toolSlugs.filter(Boolean));
    statsUnsubscribers.forEach(function (unsubscribe, toolSlug) {
      if (requestedStats.has(toolSlug)) return;
      unsubscribe();
      statsUnsubscribers.delete(toolSlug);
      remoteStats.delete(toolSlug);
    });
    if (!remote) return;
    requestedStats.forEach(function (toolSlug) {
      if (statsUnsubscribers.has(toolSlug)) return;
      var reference = remote.firestore.doc(remote.db, "toolReviewStats", toolSlug);
      var unsubscribe = remote.firestore.onSnapshot(reference, function (snapshot) {
        var data = snapshot.exists() ? snapshot.data() : {};
        var count = Number(data.reviewCount) || 0;
        var averageRating = Number(data.averageRating) || 0;
        remoteStats.set(toolSlug, { count: count, averageRating: averageRating });
        notifyStats();
      }, function (error) {
        console.error("ToolNest could not load published review statistics for " + toolSlug + ".", error);
        setStatus("firebase", "Published review statistics could not be loaded. Please try again later.");
      });
      statsUnsubscribers.set(toolSlug, unsubscribe);
    });
  }

  function notifyReviews() {
    var reviews = remote ? remoteReviews.slice() : localReviews.slice();
    reviews.sort(function (a, b) { return b.ts - a.ts; });
    reviewsListeners.forEach(function (listener) { listener(reviews.slice(0, 6)); });
  }

  function subscribeReviews(listener) {
    reviewsListeners.add(listener);
    listener(remote ? remoteReviews.slice(0, 6) : localReviews.slice().sort(function (a, b) {
      return b.ts - a.ts;
    }).slice(0, 6));
    return function () { reviewsListeners.delete(listener); };
  }

  function getToolReviews(toolSlug) {
    if (remote) return (remoteToolReviews.get(toolSlug) || []).slice();
    return localReviews.filter(function (review) {
      return review.toolSlug === toolSlug;
    }).sort(function (a, b) { return b.ts - a.ts; }).slice(0, 6);
  }

  function notifyToolReviews(toolSlug) {
    var listeners = toolReviewListeners.get(toolSlug);
    if (!listeners) return;
    var reviews = getToolReviews(toolSlug);
    listeners.forEach(function (listener) { listener(reviews.slice()); });
  }

  function startToolReviewListener(toolSlug) {
    if (!remote || toolReviewUnsubscribers.has(toolSlug)) return;
    var firestore = remote.firestore;
    var reviewQuery = firestore.query(
      firestore.collection(remote.db, "publishedReviews"),
      firestore.where("toolSlug", "==", toolSlug),
      firestore.where("status", "==", "published"),
      firestore.orderBy("publishedAt", "desc"),
      firestore.limit(6)
    );
    var unsubscribe = firestore.onSnapshot(reviewQuery, function (snapshot) {
      var reviews = snapshot.docs.map(function (document) {
        var data = document.data();
        return {
          toolSlug: String(data.toolSlug || ""),
          rating: Number(data.rating) || 0,
          author: String(data.author || ""),
          verdict: String(data.verdict || "Shared experience"),
          note: String(data.note || ""),
          ts: data.publishedAt && typeof data.publishedAt.toMillis === "function"
            ? data.publishedAt.toMillis()
            : 0
        };
      }).filter(function (review) {
        return review.toolSlug === toolSlug && review.rating >= 1 &&
          review.rating <= 5 && review.note;
      });
      remoteToolReviews.set(toolSlug, reviews);
      notifyToolReviews(toolSlug);
    }, function (error) {
      console.error("ToolNest could not load published reviews for " + toolSlug + ".", error);
      setStatus("firebase", "Published reviews could not be loaded. Please try again later.");
    });
    toolReviewUnsubscribers.set(toolSlug, unsubscribe);
  }

  function subscribeToolReviews(toolSlug, listener) {
    if (!allowedSlugs.has(toolSlug)) throw new Error("Cannot subscribe to reviews for an unknown tool.");
    if (!toolReviewListeners.has(toolSlug)) toolReviewListeners.set(toolSlug, new Set());
    var listeners = toolReviewListeners.get(toolSlug);
    listeners.add(listener);
    listener(getToolReviews(toolSlug));
    startToolReviewListener(toolSlug);
    return function () {
      listeners.delete(listener);
      if (listeners.size) return;
      toolReviewListeners.delete(toolSlug);
      var unsubscribe = toolReviewUnsubscribers.get(toolSlug);
      if (unsubscribe) unsubscribe();
      toolReviewUnsubscribers.delete(toolSlug);
      remoteToolReviews.delete(toolSlug);
    };
  }

  function startToolReviewListeners() {
    toolReviewListeners.forEach(function (_, toolSlug) {
      startToolReviewListener(toolSlug);
    });
  }

  function startPublishedReviewListener() {
    var firestore = remote.firestore;
    var reviewQuery = firestore.query(
      firestore.collection(remote.db, "publishedReviews"),
      firestore.where("status", "==", "published"),
      firestore.orderBy("publishedAt", "desc"),
      firestore.limit(6)
    );
    firestore.onSnapshot(reviewQuery, function (snapshot) {
      remoteReviews = snapshot.docs.map(function (document) {
        var data = document.data();
        return {
          toolSlug: String(data.toolSlug || ""),
          rating: Number(data.rating) || 0,
          author: String(data.author || ""),
          verdict: String(data.verdict || "Shared experience"),
          note: String(data.note || ""),
          ts: data.publishedAt && typeof data.publishedAt.toMillis === "function"
            ? data.publishedAt.toMillis()
            : 0
        };
      }).filter(function (review) {
        return allowedSlugs.has(review.toolSlug) && review.rating >= 1 && review.rating <= 5 && review.note;
      });
      notifyReviews();
    }, function (error) {
      console.error("ToolNest could not load published reviews.", error);
      setStatus("firebase", "Published reviews could not be loaded. Please try again later.");
    });
  }

  function isUsableConfig(config) {
    return config && ["apiKey", "authDomain", "projectId", "appId"].every(function (key) {
      return typeof config[key] === "string" && config[key].trim() &&
        config[key].indexOf("YOUR_") === -1;
    });
  }

  async function initializeFirebase() {
    var firebaseEnabled = document.querySelector(
      'meta[name="toolnest-firebase-enabled"][content="true"]'
    );
    if (!firebaseEnabled) {
      setStatus("local", "Reviews are saved only in this browser until Firebase is configured.");
      return;
    }
    try {
      var configModule;
      try {
        configModule = await import("./firebase-config.js");
      } catch (error) {
        setStatus("local", "Firebase configuration is missing or could not be loaded. Reviews are saved only in this browser.");
        return;
      }
      var config = configModule.firebaseConfig;
      if (!isUsableConfig(config)) return;

      var base = "https://www.gstatic.com/firebasejs/" + FIREBASE_VERSION + "/";
      var modules = await Promise.all([
        import(base + "firebase-app.js"),
        import(base + "firebase-auth.js"),
        import(base + "firebase-firestore.js")
      ]);
      var appModule = modules[0];
      var authModule = modules[1];
      var firestoreModule = modules[2];
      var app = appModule.getApps().length
        ? appModule.getApp()
        : appModule.initializeApp(config);
      var auth = authModule.getAuth(app);
      await authModule.signInAnonymously(auth);

      remote = { db: firestoreModule.getFirestore(app), firestore: firestoreModule };
      setStatus("firebase", "Reviews are live. New submissions are held for moderation before publication.");
      startPublishedReviewListener();
      startToolReviewListeners();
      watchStats(Array.from(requestedStats));
      notifyStats();
    } catch (error) {
      console.error("ToolNest Firebase reviews could not initialize; using local-only reviews.", error);
      remote = null;
      remoteStats.clear();
      notifyStats();
      toolReviewListeners.forEach(function (_, toolSlug) {
        notifyToolReviews(toolSlug);
      });
      setStatus(
        "local",
        localStorageAvailable
          ? "Firebase reviews are unavailable. Reviews submitted now are saved only in this browser."
          : "Firebase reviews are unavailable and browser storage is blocked; reviews last only for this page session."
      );
    }
  }

  async function submitReview(input) {
    var toolSlug = String(input.toolSlug || "");
    var rating = Number(input.rating);
    var note = String(input.note || "").trim();
    var author = String(input.author || "").trim();
    var verdict = String(input.verdict || "Shared experience").trim();

    if (!allowedSlugs.has(toolSlug)) throw new Error("Choose a listed tool before submitting a review.");
    if (!Number.isInteger(rating) || rating < 1 || rating > 5) throw new Error("Choose a rating from 1 to 5.");
    if (!note || note.length > 2000) throw new Error("Review text must be between 1 and 2,000 characters.");
    if (author.length > 80) throw new Error("Reviewer name must be 80 characters or fewer.");
    if (!["Strong fit", "Good with trade-offs", "Better suited for other teams"].includes(verdict)) {
      throw new Error("Choose one of the listed fit summaries.");
    }

    if (remote) {
      await remote.firestore.addDoc(
        remote.firestore.collection(remote.db, "reviewSubmissions"),
        {
          toolSlug: toolSlug,
          rating: rating,
          author: author,
          verdict: verdict,
          note: note,
          status: "pending",
          submittedAt: remote.firestore.serverTimestamp()
        }
      );
      return { mode: "firebase", pending: true };
    }

    var review = {
      toolSlug: toolSlug,
      rating: rating,
      author: author,
      verdict: verdict,
      note: note,
      ts: Date.now()
    };
    localReviews.unshift(review);
    localReviews = localReviews.slice(0, 300);
    safeWrite(LOCAL_KEY, JSON.stringify(localReviews));
    notifyStats();
    notifyReviews();
    notifyToolReviews(toolSlug);
    return { mode: "local", pending: false, storageAvailable: localStorageAvailable };
  }

  loadLocalReviews();
  var catalogElement = document.getElementById("tn-home-catalog");
  if (catalogElement) {
    try {
      JSON.parse(catalogElement.textContent || "[]").forEach(function (tool) {
        if (tool && tool.slug) allowedSlugs.add(tool.slug);
      });
    } catch (error) {
      console.error("ToolNest reviews could not read the catalog.", error);
    }
  }
  document.querySelectorAll("[data-tn-live-reviews][data-tool-slug]").forEach(function (section) {
    allowedSlugs.add(section.getAttribute("data-tool-slug"));
  });

  global.ToolNestReviews = {
    getStats: getStats,
    subscribeStats: subscribeStats,
    watchStats: watchStats,
    subscribeReviews: subscribeReviews,
    subscribeToolReviews: subscribeToolReviews,
    submitReview: submitReview,
    getStatus: function () { return { mode: mode, message: statusMessage }; }
  };
  if (!localStorageAvailable) {
    statusMessage = "Browser storage is blocked; local reviews last only for this page session.";
  }
  notifyStatus();
  initializeFirebase();
})(window);
