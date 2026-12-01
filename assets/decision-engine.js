(function(){
  function parsePrice(txt){
    if(!txt) return null;
    var m = String(txt).match(/\$([0-9]+(?:\.[0-9]+)?)/);
    return m ? parseFloat(m[1]) : null;
  }
  function initBox(box){
    var baseA = parsePrice(box.getAttribute("data-price-a")) || 49;
    var baseB = parsePrice(box.getAttribute("data-price-b")) || 99;
    var nameA = box.getAttribute("data-name-a") || "Tool A";
    var nameB = box.getAttribute("data-name-b") || "Tool B";
    var isCompare = box.getAttribute("data-mode") === "compare";
    var seatsEl = box.querySelector("[data-tn-seats]");
    var annualEl = box.querySelector("[data-tn-annual]");
    var outEl = box.querySelector("[data-tn-calc-out]");
    if(!seatsEl || !outEl) return;
    function render(){
      var seats = Math.max(1, parseInt(seatsEl.value || "1", 10) || 1);
      var annual = annualEl ? annualEl.checked : true;
      var mult = annual ? 0.85 : 1;
      var scale = seats > 3 ? 1 + (seats - 3) * 0.35 : 1;
      var costA = Math.round(baseA * mult * scale);
      var trapA = seats >= 5
        ? "Watch seat/credit tier jumps at " + seats + " seats and verify usage caps."
        : "Check billing cycle lock-in and monthly/annual credit or crawl caps.";
      if(!isCompare){
        outEl.innerHTML = "<strong>Est. " + nameA + " (" + seats + " seat" + (seats>1?"s":"") + ", " + (annual?"annual":"monthly") + "):</strong> ~$" + costA + "/mo &mdash; <span>" + trapA + "</span>";
        return;
      }
      var costB = Math.round(baseB * mult * scale);
      var diff = Math.abs(costA - costB);
      var cheaper = costA <= costB ? nameA : nameB;
      outEl.innerHTML = "<strong>" + nameA + ":</strong> ~$" + costA + "/mo &middot; <strong>" + nameB + ":</strong> ~$" + costB + "/mo &mdash; <span>" + cheaper + " looks ~$" + diff + "/mo lighter at " + seats + " seats (" + (annual?"annual":"monthly") + "). Confirm seat caps, add-ons, and limits on official pricing.</span>";
    }
    box.querySelectorAll("[data-tn-preset]").forEach(function(btn){
      btn.addEventListener("click", function(){
        seatsEl.value = btn.getAttribute("data-tn-preset") || "1";
        render();
      });
    });
    seatsEl.addEventListener("input", render);
    if(annualEl) annualEl.addEventListener("change", render);
    render();
  }
  document.querySelectorAll("[data-tn-calc]").forEach(initBox);
})();
