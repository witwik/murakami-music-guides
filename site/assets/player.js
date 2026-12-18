// Mini players: one per track plus the playlist at the top.
// Uses Spotify's official iFrame API so that starting one player pauses all the others.
// Without JavaScript each slot is still an ordinary Spotify embed.
(function () {
  "use strict";
  window.onSpotifyIframeApiReady = function (api) {
    var ctls = [], current = null;
    function make(slot) {
      if (slot.getAttribute("data-ready")) return;
      slot.setAttribute("data-ready", "1");
      var holder = document.createElement("div");
      slot.innerHTML = "";
      slot.appendChild(holder);
      var big = slot.classList.contains("big");
      api.createController(holder, { uri: slot.getAttribute("data-uri"), width: "100%", height: big ? 152 : 80 }, function (c) {
        ctls.push(c);
        c.addListener("playback_update", function (e) {
          var d = (e && e.data) || {};
          if (d.isPaused === false && current !== c) {
            current = c;
            ctls.forEach(function (o) { if (o !== c) o.pause(); });
          } else if (d.isPaused === true && current === c) {
            current = null;
          }
        });
      });
    }
    var slots = document.querySelectorAll(".mini[data-uri]");
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (x) { if (x.isIntersecting) { io.unobserve(x.target); make(x.target); } });
      }, { rootMargin: "600px 0px" });
      slots.forEach(function (s) { io.observe(s); });
    } else {
      slots.forEach(make);
    }
  };
})();
