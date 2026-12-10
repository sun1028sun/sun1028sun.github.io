// Continue the imported totals with public counter increments; previews stay unchanged.
(() => {
  "use strict";
  function start() {
    const publicHosts = new Set([
      "sun1028sun.github.io",
      "sun1028.top",
      "www.sun1028.top",
    ]);
    if (!publicHosts.has(location.hostname)) return;

    const counters = [
      ["#busuanzi_value_site_pv", "#site-views-total"],
      ["#busuanzi_value_page_pv", "#page-views-total"],
    ]
      .map(([input, output]) => ({
        input: document.querySelector(input),
        output: document.querySelector(output),
      }))
      .filter(({ input, output }) => input && output);
    const format = new Intl.NumberFormat("en-US");
    const updateTotals = () => {
      counters.forEach(({ input, output }) => {
        const raw = input.textContent.trim().replaceAll(",", "");
        if (!/^\d+$/.test(raw)) return;
        const base = Number(output.dataset.viewBase || 0);
        const increment = Number(raw);
        const total = base + increment;
        if (
          Number.isSafeInteger(base) &&
          Number.isSafeInteger(increment) &&
          Number.isSafeInteger(total)
        ) {
          output.textContent = format.format(total);
        }
      });
    };
    const observer = new MutationObserver(updateTotals);
    counters.forEach(({ input }) =>
      observer.observe(input, {
        childList: true,
        subtree: true,
        characterData: true,
      }),
    );
    const script = document.createElement("script");
    script.src = "https://events.vercount.one/js";
    script.defer = true;
    script.addEventListener("error", () => observer.disconnect(), {
      once: true,
    });
    document.head.append(script);
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start, { once: true });
  } else start();
})();
