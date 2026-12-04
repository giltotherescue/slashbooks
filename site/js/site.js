// Small progressive touches for slashbooks.org. Every page works without this file.
(function () {
  // Live GitHub star count in the top bar. Hidden until a real number arrives.
  var slots = document.querySelectorAll("[data-star-count]");
  if (slots.length && window.fetch) {
    var show = function (count) {
      if (typeof count !== "number") return;
      slots.forEach(function (slot) {
        slot.querySelector("[data-star-number]").textContent = count.toLocaleString("en-US");
        slot.hidden = false;
      });
    };
    var cached = null;
    try { cached = JSON.parse(sessionStorage.getItem("slashbooks-stars") || "null"); } catch (e) {}
    if (cached && Date.now() - cached.at < 3600000) {
      show(cached.count);
    } else {
      fetch("https://api.github.com/repos/giltotherescue/slashbooks")
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (repo) {
          if (!repo || typeof repo.stargazers_count !== "number") return;
          show(repo.stargazers_count);
          try { sessionStorage.setItem("slashbooks-stars", JSON.stringify({ count: repo.stargazers_count, at: Date.now() })); } catch (e) {}
        })
        .catch(function () {});
    }
  }
})();
