// Migration compatibility for the native FixIt theme.
(() => {
  "use strict";
  const article = document.querySelector("#article-content");

  // Imported HTML has no Hugo-generated fragments. Fill FixIt's own TOC
  // before the theme initializes it, retaining the original heading anchors.
  const toc = document.querySelector("#TableOfContents");
  if (article && toc && !toc.children.length) {
    const usedIds = new Set(
      [...document.querySelectorAll("[id]")].map((node) => node.id),
    );
    const headings = [...article.querySelectorAll("h1,h2,h3,h4,h5,h6")];
    const root = document.createElement("ul");
    const baseLevel = Math.min(
      ...headings.map((heading) => Number(heading.tagName.slice(1))),
    );
    const stack = [{ level: baseLevel, list: root }];
    headings.forEach((heading, index) => {
      if (!heading.id) {
        let id = `section-${index + 1}`;
        while (usedIds.has(id)) id += "-";
        heading.id = id;
        usedIds.add(id);
      }
      heading.classList.add("heading-element");
      const level = Number(heading.tagName.slice(1));
      while (stack.length > 1 && level < stack.at(-1).level) stack.pop();
      const parent = stack.at(-1);
      if (level > parent.level && parent.list.lastElementChild) {
        const nested = document.createElement("ul");
        parent.list.lastElementChild.append(nested);
        stack.push({ level, list: nested });
      }
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = "#" + encodeURIComponent(heading.id);
      link.textContent = heading.textContent;
      item.append(link);
      stack.at(-1).list.append(item);
    });
    toc.append(root);
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const field = document.createElement("textarea");
    field.value = text;
    field.style.cssText = "position:fixed;left:-9999px";
    document.body.append(field);
    field.select();
    const copied = document.execCommand("copy");
    field.remove();
    if (!copied) throw new Error("Copy failed");
  }

  article?.querySelectorAll("pre").forEach((pre) => {
    if (pre.closest(".highlight,.chroma,.wp-code-block")) return;
    const wrap = document.createElement("div");
    wrap.className = "wp-code-block";
    pre.before(wrap);
    wrap.append(pre);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "wp-code-copy";
    button.textContent = "复制";
    button.setAttribute("aria-label", "复制代码");
    button.addEventListener("click", async () => {
      const content = (pre.querySelector("code") || pre).cloneNode(true);
      content.querySelectorAll("br").forEach((br) => br.replaceWith("\n"));
      try {
        await copyText(content.textContent);
        button.textContent = "已复制";
      } catch (_) {
        button.textContent = "请手动复制";
      }
      setTimeout(() => (button.textContent = "复制"), 1800);
    });
    wrap.prepend(button);
  });

  if (article?.querySelector("img")) {
    const dialog = document.createElement("dialog");
    dialog.className = "wp-image-dialog";
    dialog.setAttribute("aria-label", "查看大图");
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "×";
    close.setAttribute("aria-label", "关闭大图");
    close.addEventListener("click", () => dialog.close());
    const fullImage = document.createElement("img");
    dialog.append(close, fullImage);
    document.body.append(dialog);
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
    article.querySelectorAll("img").forEach((img) => {
      img.tabIndex = 0;
      img.setAttribute("role", "button");
      img.setAttribute("aria-label", `查看大图：${img.alt || "文章图片"}`);
      const open = (event) => {
        event.preventDefault();
        fullImage.src = img.currentSrc || img.src;
        fullImage.alt = img.alt || "文章图片";
        dialog.showModal();
      };
      img.addEventListener("click", open);
      img.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") open(event);
      });
    });
  }

  document.querySelectorAll(".friend-card img").forEach((img) =>
    img.addEventListener("error", () => (img.src = "/favicon.svg"), {
      once: true,
    }),
  );

  // Keep the stable giscus mapping available when comments are enabled later.
  const giscus = document.querySelector(".giscus[data-giscus-repo]");
  if (giscus) {
    const loadComments = () => {
      if (giscus.querySelector("script")) return;
      const script = document.createElement("script");
      script.src = "https://giscus.app/client.js";
      script.async = true;
      script.crossOrigin = "anonymous";
      Object.entries({
        repo: giscus.dataset.giscusRepo,
        "repo-id": giscus.dataset.giscusRepoId,
        category: giscus.dataset.giscusCategory,
        "category-id": giscus.dataset.giscusCategoryId,
        mapping: "specific",
        term: giscus.dataset.giscusTerm,
        strict: "1",
        "reactions-enabled": "1",
        "emit-metadata": "0",
        "input-position": "top",
        theme:
          document.documentElement.dataset.theme === "dark" ? "dark" : "light",
        lang: "zh-CN",
        loading: "lazy",
      }).forEach(([key, value]) => script.setAttribute("data-" + key, value));
      giscus.append(script);
    };
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver(
        (entries) => {
          if (entries.some((entry) => entry.isIntersecting)) {
            loadComments();
            observer.disconnect();
          }
        },
        { rootMargin: "300px" },
      );
      observer.observe(giscus);
    } else loadComments();
    const updateGiscusTheme = () =>
      giscus.querySelector("iframe")?.contentWindow?.postMessage(
        {
          giscus: {
            setConfig: {
              theme:
                document.documentElement.dataset.theme === "dark"
                  ? "dark"
                  : "light",
            },
          },
        },
        "https://giscus.app",
      );
    new MutationObserver(updateGiscusTheme).observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
  }

  // GitHub Pages cannot redirect old WordPress query URLs on the server.
  const legacyId =
    new URLSearchParams(location.search).get("p") ||
    new URLSearchParams(location.search).get("page_id");
  if (legacyId && /^\d+$/.test(legacyId)) {
    fetch("/legacy-map.json")
      .then((response) => response.json())
      .then((map) => {
        const path = map[legacyId];
        if (
          typeof path === "string" &&
          path.startsWith("/") &&
          !path.startsWith("//")
        ) {
          location.replace(path + location.hash);
        }
      })
      .catch(() => {});
  }
})();
