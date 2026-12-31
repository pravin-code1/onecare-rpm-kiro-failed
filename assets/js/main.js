/*
  main.js
  -------
  Lightweight vanilla-JS animation engine for the OneCare RPM /
  FORA IR42 page. No external libraries.

  Responsibilities:
    1. Detect prefers-reduced-motion and add a `.no-motion` class to
       <html> as a belt-and-braces fallback alongside the CSS media
       query (some ambient animations are also gated purely in CSS,
       but entrance reveals are driven here and need a JS-side switch).
    2. Reveal engine: elements with `.reveal` / `.reveal-scale` become
       visible (get `.is-visible`) once they enter the viewport, using
       IntersectionObserver. Each element's `--delay` custom property
       (set inline per-element in HTML) controls stagger timing via the
       CSS transition-delay already wired in base.css.
    3. Under reduced motion (or if IntersectionObserver is unavailable),
       every reveal element is marked visible immediately with no
       transition, so the page renders fully static and fully visible.
*/

(function () {
  "use strict";

  var prefersReducedMotion = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;

  if (prefersReducedMotion) {
    document.documentElement.classList.add("no-motion");
  }

  function revealAllImmediately() {
    var elements = document.querySelectorAll(".reveal, .reveal-scale");
    for (var i = 0; i < elements.length; i++) {
      elements[i].classList.add("is-visible");
    }
  }

  function initRevealEngine() {
    var elements = document.querySelectorAll(".reveal, .reveal-scale");

    if (elements.length === 0) {
      return;
    }

    if (prefersReducedMotion || typeof IntersectionObserver === "undefined") {
      revealAllImmediately();
      return;
    }

    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      {
        root: null,
        rootMargin: "0px 0px -10% 0px",
        threshold: 0.15
      }
    );

    elements.forEach(function (el) {
      observer.observe(el);
    });
  }

  // Re-check the media query at runtime in case the user toggles the
  // OS-level setting while the page is open (rare, but cheap to handle).
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    var handleChange = function (e) {
      if (e.matches) {
        document.documentElement.classList.add("no-motion");
        revealAllImmediately();
      } else {
        document.documentElement.classList.remove("no-motion");
      }
    };
    if (typeof mq.addEventListener === "function") {
      mq.addEventListener("change", handleChange);
    } else if (typeof mq.addListener === "function") {
      // Safari < 14 fallback
      mq.addListener(handleChange);
    }
  }

  /* ---------------------------------------------------------------
     Use Cases interaction: pair each card (data-usecase) with its
     connector line (data-line). Pointer hover and keyboard focus
     activate transiently; tap/click toggles a sticky active state so
     touch users (no hover) get the same connection feedback. Only one
     card stays "pressed" at a time.
     --------------------------------------------------------------- */
  function initUseCases() {
    var cards = document.querySelectorAll(".uc-card[data-usecase]");
    if (cards.length === 0) {
      return;
    }

    function lineFor(key) {
      return document.querySelector('.uc-line[data-line="' + key + '"]');
    }

    function setActive(card, on) {
      var line = lineFor(card.getAttribute("data-usecase"));
      card.classList.toggle("is-active", on);
      if (line) {
        line.classList.toggle("is-active", on);
      }
    }

    function clearAllPressed() {
      cards.forEach(function (c) {
        if (c.getAttribute("aria-pressed") === "true") {
          c.setAttribute("aria-pressed", "false");
          setActive(c, false);
        }
      });
    }

    cards.forEach(function (card) {
      // Transient activation on hover / keyboard focus. If the card is
      // already toggled "pressed", leaving hover should not deactivate it.
      var transientOn = function () {
        setActive(card, true);
      };
      var transientOff = function () {
        if (card.getAttribute("aria-pressed") !== "true") {
          setActive(card, false);
        }
      };

      card.addEventListener("mouseenter", transientOn);
      card.addEventListener("mouseleave", transientOff);
      card.addEventListener("focus", transientOn);
      card.addEventListener("blur", transientOff);

      // Click / tap toggles a sticky pressed state (one at a time).
      card.addEventListener("click", function () {
        var isPressed = card.getAttribute("aria-pressed") === "true";
        clearAllPressed();
        if (!isPressed) {
          card.setAttribute("aria-pressed", "true");
          setActive(card, true);
        } else {
          card.setAttribute("aria-pressed", "false");
          setActive(card, false);
        }
      });
    });
  }

  function init() {
    initRevealEngine();
    initUseCases();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
