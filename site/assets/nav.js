// Top bar: the "Menu" and "Liner notes" lists are <details> and work without this file.
// This only closes an open list on Escape (returning focus to its button) or on a click elsewhere,
// and keeps just one open at a time.
(function () {
  var lists = document.querySelectorAll(".bar details");
  function closeAll(except) {
    for (var i = 0; i < lists.length; i++) if (lists[i] !== except) lists[i].open = false;
  }
  for (var i = 0; i < lists.length; i++) {
    lists[i].addEventListener("toggle", function (ev) { if (ev.target.open) closeAll(ev.target); });
  }
  document.addEventListener("click", function (ev) {
    if (!ev.target.closest || !ev.target.closest(".bar details")) closeAll(null);
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape") return;
    for (var i = 0; i < lists.length; i++) {
      if (lists[i].open) { lists[i].open = false; lists[i].querySelector("summary").focus(); }
    }
  });
})();
