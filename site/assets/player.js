// One-click playback for the docked Spotify player.
// Uses Spotify's official iFrame API (loaded from open.spotify.com).
// Without JavaScript, the "Play here" links still load into the dock; you just press play yourself.
(function () {
  "use strict";
  var ID = /embed\/(track|playlist|album)\/([A-Za-z0-9]{22})/;
  window.onSpotifyIframeApiReady = function (api) {
    var frame = document.querySelector(".dock iframe");
    if (!frame) return;
    var m = frame.src.match(ID);
    if (!m) return;
    var small = window.matchMedia("(max-width: 640px)").matches;
    api.createController(frame, { uri: "spotify:" + m[1] + ":" + m[2], width: "100%", height: small ? 80 : 152 }, function (ctl) {
      var wantPlay = false;
      ctl.addListener("ready", function () {
        if (wantPlay) { wantPlay = false; ctl.play(); }
      });
      document.addEventListener("click", function (ev) {
        var a = ev.target.closest && ev.target.closest('a[target="player"]');
        if (!a) return;
        var k = a.href.match(ID);
        if (!k) return;
        ev.preventDefault();
        wantPlay = true;
        ctl.loadUri("spotify:" + k[1] + ":" + k[2]);
        ctl.play();
        document.querySelectorAll("a.playing").forEach(function (x) { x.classList.remove("playing"); });
        a.classList.add("playing");
      });
    });
  };
})();
