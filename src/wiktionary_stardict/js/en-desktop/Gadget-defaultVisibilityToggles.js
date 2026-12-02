// https://en.wiktionary.org/wiki/MediaWiki:Gadget-defaultVisibilityToggles.js
(function defaultVisibilityTogglesIIFE() {
  "use strict";

  if (window.VisibilityToggleInitialized) return;
  window.VisibilityToggleInitialized = true;

  /* == NavBars == */
  const NavigationBarHide = "hide ▲";
  const NavigationBarShow = "show ▼";

  const nbsp = "\u00a0";

  const make = (tag, className, attributes = {}) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    for (const [name, value] of Object.entries(attributes)) {
      element.setAttribute(name, value);
    }
    return element;
  };

  // Check if an element has been activated with a toggle.
  // For convenience, this has the side effect of marking the element as having
  // a toggle, if it is not already marked.
  // Allows the functions to avoid toggleifying elements more than once, which
  // can lead to multiple "show" buttons, for instance.
  // The argument must be an Element, not a jQuery object.
  function checkAndSetToggleified(element) {
    if (element.isToggleified) {
      return true;
    }
    element.isToggleified = true;
    return false;
  }

  function makeToggleLink() {
    return make("a", "", { role: "button", tabindex: "0" });
  }

  function stopLinkClicks(element) {
    element.querySelectorAll("a").forEach(link => {
      link.addEventListener("click", event => {
        event.stopPropagation();
        event.stopImmediatePropagation();
      });
    });
  }

  function makeToggleHandler(show, hide, visibleByDefault = false) {
    let visible = visibleByDefault;

    (visible ? show : hide)();

    return function handleToggle(event) {
      event?.preventDefault();
      visible = !visible;
      (visible ? show : hide)();
    };
  }

  function createNavToggle(navFrame) {
    if (checkAndSetToggleified(navFrame) || navFrame.classList.contains('no-collapse')) {
      return;
    }

    let navHead, navContent;
    for (const child of navFrame.children) {
      if (child.nodeName === "DIV") {
        if (child.classList.contains("NavHead"))
          navHead = child;
        if (child.classList.contains("NavContent"))
          navContent = child;
      }
    }
    if (!(navHead && navContent))
      return;

    // Step 1, don't react when a subitem is clicked.
    stopLinkClicks(navHead);

    // Step 2, toggle visibility when bar is clicked.
    // NOTE This function was chosen due to some funny behaviour in Safari.
    const toggle = makeToggleLink();
    const toggleWrap = make("span", "NavToggle", { "data-nosnippet": "" });
    toggleWrap.append(toggle);
    navHead.prepend(toggleWrap);
    navHead.style.cursor = "pointer";
    navHead.onclick = makeToggleHandler(
      function show() {
        toggle.textContent = NavigationBarHide;
        navContent.style.display = "block";
      },
      function hide() {
        toggle.textContent = NavigationBarShow;
        navContent.style.display = "none";
      });
  }

  function createNavToggleForInflectionTable(it) {
    if (checkAndSetToggleified(it)) {
      return;
    }

    // The table caption is the clickable element
    const itCaption = it.querySelector("caption");
    if (!itCaption) return;

    // Step 1, don't react when a subitem is clicked.
    stopLinkClicks(itCaption);

    // Step 2, toggle visibility when bar is clicked.
    // NOTE This function was chosen due to some funny behaviour in Safari.
    const toggle = makeToggleLink();
    const toggleWrap = make("span", "NavToggle", { "data-nosnippet": "" });
    toggleWrap.append(toggle);
    itCaption.prepend(toggleWrap);
    itCaption.style.cursor = "pointer";
    itCaption.onclick = makeToggleHandler(
      function show() {
        toggle.textContent = NavigationBarHide;
        it.classList.remove("inflection-table-collapsed");
      },
      function hide() {
        toggle.textContent = NavigationBarShow;
        it.classList.add("inflection-table-collapsed");
      }
    );

    // Check to see if we are on a browser that is known to support
    // visibility: collapse, which permits inflection table headings to wrap.
    // WebKit needs to be special-cased, as technically it does support
    // visibility: collapse, but it just implements it as a synonym for
    // visibility: hidden, which is useless. (as of November 2024)
    // Yes, I know User-Agent sniffing is so 2004... but WebKit is the new IE
    const supportsCollapse = CSS?.supports?.("visibility:collapse") &&
      // exclude WebKit/Safari, excepting Blink engines which have a frozen WebKit version number
      (!navigator.userAgent.includes("AppleWebKit/") ||
        navigator.userAgent.includes("AppleWebKit/537.36"));
    if (supportsCollapse) {
      it.classList.remove("no-vc");
    } else {
      // Strange behaviour occurs when you set the table caption to nowrap
      // The [show/hide] toggle crashes into the caption text
      // This spacer element prevents that
      itCaption.append(make("span", "no-vc-spacer"));
    }
  }

  /* ==Hidden Quotes== */
  function setupHiddenQuotes(li) {
    if (checkAndSetToggleified(li))
      return;

    let HQToggleButton, dl;

    function show() {
      HQToggleButton.textContent = "quotations ▲";
      li.querySelector("ul").style.display = "";
    }
    function hide() {
      HQToggleButton.textContent = "quotations ▼";
      li.querySelector("ul").style.display = "none";
    }

    for (const liComp of li.childNodes) {
      // Look at each component of the definition.
      if (liComp.tagName === "DL" && !dl)
        dl = liComp;

      // If we find a ul or dl, we have quotes or example sentences, and thus need a button.
      if (liComp.tagName === "UL") {
        li.querySelector("ul").classList.add("wikt-quote-container");
        HQToggleButton = make("a", "", { "role": "button", "tabindex": "0" });
        let toggle = make("span", "HQToggle", { "data-nosnippet": "" });
        toggle.append(HQToggleButton);
        toggle.style.marginLeft = "5px",
          (dl || liComp).before(toggle);
        HQToggleButton.onclick = makeToggleHandler(show, hide);
        break;
      }
    }
  }

  /* == View Switching == */

  function viewSwitching(rootElement) {
    if (checkAndSetToggleified(rootElement)) {
      return;
    }

    const showButtonText = rootElement.dataset.vsShowtext || "more ▼";
    const hideButtonText = rootElement.dataset.vsHidetext || "less ▲";

    const toSkip = new Set(
      [...rootElement.querySelectorAll(".vsSwitcher")]
        .flatMap(switcher => [...switcher.querySelectorAll("*")])
    );
    const elemsToHide = [...rootElement.querySelectorAll(".vsHide")]
      .filter(el => !toSkip.has(el));
    const elemsToShow = [...rootElement.querySelectorAll(".vsShow")]
      .filter(el => !toSkip.has(el));

    // Find the element to place the toggle button in.
    const toggleElement = [...rootElement.querySelectorAll(".vsToggleElement")]
      .find(element => !toSkip.has(element)) ?? null;
    if (!toggleElement) return;

    // The toggleElement becomes clickable in its entirety, but
    // we need to prevent this if a contained link is clicked instead.
    stopLinkClicks(toggleElement);

    // Add the toggle button.
    const toggleButton = makeToggleLink();
    const span = make("span", "NavToggle", { "data-nosnippet": "" });
    span.append(toggleButton);
    toggleElement.prepend(span);

    // Register the visibility toggle.
    toggleElement.style.cursor = "pointer";
    toggleElement.onclick = makeToggleHandler(
      function show() {
        toggleButton.textContent = hideButtonText;
        elemsToShow.forEach(e => e.style.display = "none");
        elemsToHide.forEach(e => e.style.display = "");
      },
      function hide() {
        toggleButton.textContent = showButtonText;
        elemsToShow.forEach(e => e.style.display = "");
        elemsToHide.forEach(e => e.style.display = "none");
      },
    );
  }

  /* ==List switching== */
  function enableListSwitchGeneric(rootElement) {
    if (checkAndSetToggleified(rootElement)) {
      return;
    }

    // Create a toggle button.
    const toggleElement = make("div", "list-switcher-element");
    const navToggle = make("span", "NavToggle", { "data-nosnippet": "" });
    const toggleButton = makeToggleLink();

    // Add the toggle button to the DOM tree.
    navToggle.append(toggleButton);
    toggleElement.prepend(navToggle);
    rootElement.after(toggleElement);

    // Determine the text for the $toggleButton.
    const showButtonText = "show more ▼";
    const hideButtonText = "show less ▲";

    // Register the visibility toggle.
    toggleElement.onclick = makeToggleHandler(
      function show() {
        toggleButton.textContent = hideButtonText;
        if (rootElement) {
          rootElement.classList.remove("list-switcher-collapsed");
        }
      },
      function hide() {
        toggleButton.textContent = showButtonText;
        if (rootElement) {
          rootElement.classList.add("list-switcher-collapsed");
        }
      },
    );

    // Register a resize observer to see if we need to keep the
    // show/hide toggle visible
    const termList = rootElement.querySelector(':scope > .term-list');
    if (termList && window.ResizeObserver) {
      const resizeObserver = new ResizeObserver(function (entries) {
        if (entries[0] && entries[0].contentBoxSize[0]) {
          // Work out what the max-height would be, in pixels
          // As a hack, this value is stored in the CSS `bottom`
          // property, as `max-height` is only in place when
          // the list is collapsed, but we need to do this check
          // even when the list is not collapsed
          const maxHeightPx = parseFloat(getComputedStyle(rootElement).bottom);

          // If box height is less than its max height + 20 px, suppress
          // collapsibility. The 20 px buffer prevents the situation where
          // clicking "show more" expands the box by just a few pixels
          if (entries[0].contentBoxSize[0].blockSize <= maxHeightPx + 20) {
            toggleElement.style.display = "none";
            if (rootElement.classList.contains("list-switcher-collapsed")) {
              rootElement.classList.remove("list-switcher-collapsed");
              rootElement.classList.add("list-switcher-collapsibility-suppressed");
            }
          } else {
            toggleElement.style.display = "";
            if (rootElement.classList.contains("list-switcher-collapsibility-suppressed")) {
              rootElement.classList.remove("list-switcher-collapsibility-suppressed");
              rootElement.classList.add("list-switcher-collapsed");
            }
          }
        }
      });

      resizeObserver.observe(termList);
    }
  }

  // based on [[User:Erutuon/scripts/semhide.js]], [[User:Jberkel/semhide.js]],
  // [[User:Ungoliant_MMDCCLXIV/synshide.js]]
  function setupNyms(dlTag) {
    // [[Wiktionary:Semantic relations]]
    const relationClasses = [
      "synonym", "antonym", "hypernym", "hyponym", "meronym", "holonym", "troponym",
      "comeronym", "coordinate-term", "near-synonym", "imperfective", "perfective",
      "alternative-form"
    ];

    const relations = [...dlTag.querySelectorAll("dd > .nyms")].filter(
      function (element) {
        const relation = Array.from(element.classList)
          .find(name => relationClasses.includes(name));
        if (!relation) return false;
        element.dataset.relationClass = relation;
        return true;
      });

    function setupToggle(elements, visibleByDefault) {
      if (elements.length === 0) return null;
      const toggler = makeToggleLink();
      const text = elements.map(function (e) {
        const linkCount = e.querySelectorAll("span[lang]").length;
        return e.dataset.relationClass.replace("-", " ") +
          (linkCount > 1 ? "s" : "");
      }).join(", ");

      function show() {
        toggler.textContent = text + nbsp + "▲";
        dlTag.style.display = "";
        elements.forEach(element => element.style.display = "");
      }
      function hide() {
        toggler.textContent = text + nbsp + "▼";
        if (dlTag.children.length === elements.length) {
          dlTag.style.display = "none";
        } else {
          elements.forEach(element => element.style.display = "none");
        }
      }

      const span = make("span", "nyms-toggle", { "data-nosnippet": "" });
      span.append(toggler);
      span.style.marginLeft = "5px";
      dlTag.before(span);
      toggler.onclick = makeToggleHandler(show, hide, visibleByDefault);
    }

    const synonyms = relations.filter(e =>
      ["synonym", "antonym", "near-synonym", "coordinate-term", "alternative-form"]
        .includes(e.dataset.relationClass)
    );
    const other = relations.filter(e => !synonyms.includes(e));

    setupToggle(synonyms, true);
    setupToggle(other, false);
  }

  function apply() {
    // NavToggles
    document.querySelectorAll(".NavFrame").forEach(createNavToggle);
    document.querySelectorAll(".inflection-table-collapsible")
      .forEach(createNavToggleForInflectionTable);
    // order nyms -> usexes -> quotes, to match the conventional order in entries
    // synonyms and such under definitions
    document.querySelectorAll("dl:has(dd > .nyms)").forEach(setupNyms);
    // quotes
    // First, find all the ordered lists, i.e. all the series of definitions.
    document.querySelectorAll("ol > li").forEach(setupHiddenQuotes);
    //view switching
    document.querySelectorAll(".vsSwitcher").forEach(viewSwitching);
    // list switching
    document.querySelectorAll(".list-switcher").forEach(enableListSwitchGeneric);
  }
  document.addEventListener("DOMContentLoaded", apply, { once: true });
})();
