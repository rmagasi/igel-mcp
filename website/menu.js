/* Menu of igel-mcp.com on screens up to 1080px wide: landing page and docs pages.
   The button is hidden until this script runs. Escape, a click on a link and a click outside
   close the menu. The theme button moves into the menu, it uses the one in the header. */
(function () {
  "use strict";
  var button = document.getElementById("menu"), nav = document.getElementById("nav");
  var theme = document.getElementById("theme");
  if (!button || !nav) return;

  function set(open) {
    nav.classList.toggle("open", open);
    button.setAttribute("aria-expanded", String(open));
  }
  button.addEventListener("click", function () { set(!nav.classList.contains("open")); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && nav.classList.contains("open")) { set(false); button.focus(); }
  });
  document.addEventListener("click", function (e) {
    if (theme && theme.contains(e.target)) return;
    if (!button.contains(e.target) && (!nav.contains(e.target) || e.target.closest("a"))) set(false);
  });

  if (theme) {
    var row = document.createElement("button");
    row.type = "button";
    row.className = "theme theme-row";
    var label = function () {
      row.textContent = theme.textContent;
      row.setAttribute("aria-label", theme.getAttribute("aria-label"));
    };
    row.addEventListener("click", function () { theme.click(); label(); });
    theme.addEventListener("click", label);
    label();
    nav.appendChild(row);
  }
  button.hidden = false;
})();
