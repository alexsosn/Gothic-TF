"use strict";
// Canonical URL writer. Identical destinations never create duplicate history entries.
const GothicRouter = (() => {
 function write(destination, {replace=false}={}) {
  const url = new URL(destination, location.href);
  if (url.origin !== location.origin || url.pathname !== location.pathname)
   throw new Error("Unexpected corpus route");
  if (url.href === location.href) return false;
  history[replace ? "replaceState" : "pushState"](null, "", url);
  return true;
 }
 // Until all view state is isolated, restore the canonical URL through the
 // existing initialization path rather than leaving stale asynchronous views.
 window.addEventListener("popstate", () => location.reload());
 return {write};
})();
