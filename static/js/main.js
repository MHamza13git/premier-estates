/* Premier Estates - vanilla JavaScript (no dependencies) */
(function () {
  "use strict";

  document.documentElement.classList.remove("no-js");

  /* --- Sticky header shadow --------------------------------------------- */
  var header = document.getElementById("site-header");
  if (header) {
    var onScroll = function () {
      header.classList.toggle("scrolled", window.scrollY > 8);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* --- Mobile navigation ------------------------------------------------ */
  var navToggle = document.getElementById("nav-toggle");
  var nav = document.getElementById("site-nav");
  if (navToggle && nav) {
    navToggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
      navToggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) {
        nav.classList.remove("open");
        navToggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  /* --- Listings: filter panel toggle (mobile) & auto-submit sort -------- */
  var filters = document.getElementById("filters");
  if (filters) {
    var ft = filters.querySelector(".filters-toggle");
    ft.addEventListener("click", function () {
      var open = filters.classList.toggle("open");
      ft.setAttribute("aria-expanded", String(open));
    });
  }
  var sortForm = document.getElementById("sort-form");
  if (sortForm) {
    var sortSelect = sortForm.querySelector("select");
    if (sortSelect) {
      sortSelect.addEventListener("change", function () { sortForm.submit(); });
    }
  }

  // Do not send empty filter values: keeps shareable URLs short and clean.
  document.querySelectorAll(".filter-form, .hero-search").forEach(function (form) {
    form.addEventListener("submit", function () {
      form.querySelectorAll("input, select").forEach(function (el) {
        if (el.name && el.value === "") el.disabled = true;
      });
    });
  });
  // Re-enable inputs if the user comes back with the browser's back button.
  window.addEventListener("pageshow", function () {
    document.querySelectorAll(".filter-form [disabled], .hero-search [disabled]").forEach(function (el) {
      el.disabled = false;
    });
  });

  /* --- Gallery + lightbox ---------------------------------------------- */
  var gallery = document.querySelector("[data-gallery]");
  var lightbox = document.getElementById("lightbox");
  if (gallery && lightbox) {
    var mainBtn = gallery.querySelector("[data-gallery-open]");
    var mainImg = document.getElementById("gallery-main-img");
    var thumbs = Array.prototype.slice.call(gallery.querySelectorAll(".thumb"));
    var sources = thumbs.length
      ? thumbs.map(function (t) { return t.getAttribute("data-src"); })
      : (mainImg ? [mainImg.getAttribute("src")] : []);
    var current = 0;
    var lbImg = document.getElementById("lb-img");
    var lbCaption = document.getElementById("lb-caption");
    var lastFocus = null;

    var showMain = function (index) {
      current = index;
      if (!mainImg) return;
      mainBtn.classList.add("fading");
      setTimeout(function () {
        mainImg.src = sources[index];
        mainImg.alt = mainImg.alt.replace(/photo \d+$/, "photo " + (index + 1));
        mainBtn.classList.remove("fading");
      }, 150);
      thumbs.forEach(function (t, i) { t.classList.toggle("active", i === index); });
    };

    thumbs.forEach(function (t, i) {
      t.addEventListener("click", function () { showMain(i); });
    });

    var renderLightbox = function () {
      lbImg.src = sources[current];
      lbImg.alt = "Photo " + (current + 1);
      lbCaption.textContent = (current + 1) + " / " + sources.length;
      var multi = sources.length > 1;
      lightbox.querySelector(".lb-prev").hidden = !multi;
      lightbox.querySelector(".lb-next").hidden = !multi;
    };
    var openLightbox = function () {
      if (!sources.length) return;
      lastFocus = document.activeElement;
      renderLightbox();
      lightbox.hidden = false;
      document.body.classList.add("lb-open");
      lightbox.querySelector(".lb-close").focus();
    };
    var closeLightbox = function () {
      lightbox.hidden = true;
      document.body.classList.remove("lb-open");
      showMain(current);
      if (lastFocus) lastFocus.focus();
    };
    var step = function (dir) {
      current = (current + dir + sources.length) % sources.length;
      renderLightbox();
    };

    if (mainBtn) mainBtn.addEventListener("click", openLightbox);
    lightbox.querySelector(".lb-close").addEventListener("click", closeLightbox);
    lightbox.querySelector(".lb-prev").addEventListener("click", function () { step(-1); });
    lightbox.querySelector(".lb-next").addEventListener("click", function () { step(1); });
    lightbox.addEventListener("click", function (e) {
      if (e.target === lightbox) closeLightbox();
    });
    document.addEventListener("keydown", function (e) {
      if (lightbox.hidden) return;
      if (e.key === "Escape") closeLightbox();
      if (e.key === "ArrowLeft") step(-1);
      if (e.key === "ArrowRight") step(1);
    });

    // Swipe support on touch screens
    var touchX = null;
    lightbox.addEventListener("touchstart", function (e) { touchX = e.touches[0].clientX; }, { passive: true });
    lightbox.addEventListener("touchend", function (e) {
      if (touchX === null) return;
      var dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 50) step(dx > 0 ? -1 : 1);
      touchX = null;
    });
  }

  /* --- AJAX inquiry forms ---------------------------------------------- */
  document.querySelectorAll("[data-ajax-form]").forEach(function (form) {
    var status = form.querySelector(".form-status");
    var button = form.querySelector('button[type="submit"]');

    var clearErrors = function () {
      form.querySelectorAll(".field").forEach(function (f) {
        f.classList.remove("has-error");
        var err = f.querySelector(".field-error");
        if (err) { err.hidden = true; err.textContent = ""; }
      });
    };
    var showStatus = function (ok, text) {
      status.hidden = false;
      status.className = "form-status " + (ok ? "success" : "error");
      status.textContent = text;
      status.scrollIntoView({ behavior: "smooth", block: "nearest" });
    };

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      clearErrors();
      var originalText = button.textContent;
      button.disabled = true;
      button.textContent = "Sending...";

      fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
        credentials: "same-origin"
      })
        .then(function (res) {
          return res.json().catch(function () {
            return { ok: false, message: "Something went wrong. Please try again." };
          });
        })
        .then(function (data) {
          if (data.ok) {
            var keepId = form.querySelector('[name="property_id"]');
            var idValue = keepId ? keepId.value : "";
            form.reset();
            if (keepId) keepId.value = idValue;
          } else if (data.errors) {
            Object.keys(data.errors).forEach(function (name) {
              var field = form.querySelector('[data-field="' + name + '"]');
              if (!field) return;
              field.classList.add("has-error");
              var err = field.querySelector(".field-error");
              if (err) { err.hidden = false; err.textContent = data.errors[name].join(" "); }
            });
          }
          showStatus(!!data.ok, data.message);
        })
        .catch(function () {
          showStatus(false, "Network error. Please check your connection and try again.");
        })
        .finally(function () {
          button.disabled = false;
          button.textContent = originalText;
        });
    });
  });

  /* --- Reveal cards on scroll ------------------------------------------ */
  if ("IntersectionObserver" in window) {
    var targets = document.querySelectorAll(".property-card, .why-card, .agent-card, .city-card");
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          var el = entry.target;
          el.classList.add("visible");
          io.unobserve(el);
          // Hand control back to the element's own hover transitions.
          setTimeout(function () { el.classList.remove("reveal", "visible"); }, 700);
        }
      });
    }, { rootMargin: "0px 0px -40px 0px" });
    targets.forEach(function (el) {
      el.classList.add("reveal");
      io.observe(el);
    });
  }
})();
