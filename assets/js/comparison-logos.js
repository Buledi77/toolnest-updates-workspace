(function () {
  "use strict";

  var cards = document.querySelectorAll(".comparison-card");
  if (!cards.length) return;

  fetch("/data/tools-v1.json")
    .then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then(function (data) {
      var tools = Array.isArray(data) ? data : data.tools;
      if (!Array.isArray(tools)) throw new Error("Catalog has no tools array");
      var byId = new Map(tools.filter(function (tool) {
        return tool && tool.id && tool.logo;
      }).map(function (tool) {
        return [tool.id, tool];
      }));

      cards.forEach(function (card) {
        var path = card.getAttribute("href") || "";
        var slug = path.split("/").pop().replace(/\.html(?:\?.*)?$/, "");
        var pair = slug.split("-vs-");
        var containers = card.querySelectorAll(".cc-tool");
        if (pair.length !== 2 || containers.length !== 2) return;

        pair.forEach(function (toolId, index) {
          var tool = byId.get(toolId);
          var container = containers[index];
          var logoBox = container && container.querySelector(".cc-logo");
          var fallback = logoBox && logoBox.querySelector(".cc-monogram");
          if (!tool || !logoBox || !fallback) return;

          var image = new Image();
          image.alt = "";
          image.decoding = "async";
          image.loading = "lazy";
          image.addEventListener("load", function () {
            fallback.hidden = true;
          }, { once: true });
          image.addEventListener("error", function () {
            image.remove();
            fallback.hidden = false;
          }, { once: true });
          image.src = tool.logo;
          logoBox.appendChild(image);
        });
      });
    })
    .catch(function (error) {
      console.error("ToolNest comparison logos could not load; initials remain visible.", error);
    });
})();
