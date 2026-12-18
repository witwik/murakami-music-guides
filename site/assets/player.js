// One-click playback for the docked Spotify player, using Spotify's official iFrame API.
// If the API doesn't load or doesn't respond, the "Play here" links still load the track
// into the dock (press play yourself), so nothing is ever a dead click.
(function () {
  "use strict";
  var ID = /embed\/(track|playlist|album)\/([A-Za-z0-9]{22})/;
  function frame() { return document.querySelector(".dock iframe"); }

  window.onSpotifyIframeApiReady = function (api) {
    var old = frame();
    if (!old) return;
    var m = old.src.match(ID);
    if (!m) return;
    var box = document.createElement("div");
    old.parentNode.replaceChild(box, old);
    var small = window.matchMedia("(max-width: 640px)").matches;
    api.createController(box, { uri: "spotify:" + m[1] + ":" + m[2], width: "100%", height: small ? 80 : 152 }, function (ctl) {
      var f = frame();
      if (f) f.name = "player";            // keep plain links working as a fallback
      var live = false, heard = 0, playing = false, tries = null;
      function stopTrying() { if (tries) { clearInterval(tries); tries = null; } }
      ctl.addListener("ready", function () { live = true; });
      ctl.addListener("playback_update", function (e) {
        heard = Date.now();
        var d = (e && e.data) || {};
        playing = d.isPaused === false;
        if (playing) stopTrying();
      });
      document.addEventListener("click", function (ev) {
        var a = ev.target.closest && ev.target.closest('a[target="player"]');
        if (!a || !live) return;            // not ready: let the link load the track normally
        var k = a.href.match(ID);
        if (!k) return;
        ev.preventDefault();
        var clicked = Date.now(), n = 0;
        stopTrying();
        playing = false;
        ctl.loadUri("spotify:" + k[1] + ":" + k[2]);
        // The new track takes a moment to load; keep asking it to play until it does (max ~8s).
        tries = setInterval(function () {
          if (playing || ++n > 16) { stopTrying(); return; }
          ctl.play();
        }, 500);
        document.querySelectorAll("a.playing").forEach(function (x) { x.classList.remove("playing"); });
        a.classList.add("playing");
        setTimeout(function () {             // controller silent? load it the plain way
          if (heard < clicked) { stopTrying(); var g = frame(); if (g) g.src = a.href; }
        }, 3000);
      });
    });
  };
})();
