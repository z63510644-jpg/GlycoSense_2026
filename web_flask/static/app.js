/* GlycoSense Flask edition — minimal vanilla JS.
   Theme toggle, AR/EN switch, demo-data fill and the choice pills.
   The results page itself is rendered on the server, so it needs no JS. */
(function () {
  "use strict";

  var DEMOS = window.GS_DEMOS || {};
  var NUMERIC = ["age", "hba1c", "fasting_glucose", "ogtt_2h", "bmi", "systolic_bp"];
  var QUESTIONS = ["family_history", "smoking", "physical_activity"];

  function app() {
    return document.querySelector(".app");
  }

  function applyTheme(theme) {
    var el = app();
    if (!el) return;
    el.classList.remove("light", "dark");
    el.classList.add(theme === "dark" ? "dark" : "light");
  }

  window.gsToggleTheme = function () {
    var el = app();
    if (!el) return;
    var next = el.classList.contains("dark") ? "light" : "dark";
    applyTheme(next);
    try {
      localStorage.setItem("gs-theme", next);
    } catch (e) {
      /* storage blocked: the toggle still works for this page */
    }
  };

  function form() {
    return document.getElementById("gs-form");
  }

  function inputs() {
    var f = form();
    return f ? f.querySelectorAll("input[type=number]") : [];
  }

  function hidden(name) {
    return document.getElementById("gs-" + name);
  }

  function isComplete() {
    var fields = inputs();
    for (var i = 0; i < fields.length; i += 1) {
      if (!String(fields[i].value).trim()) return false;
    }
    for (var j = 0; j < QUESTIONS.length; j += 1) {
      var h = hidden(QUESTIONS[j]);
      if (!h || !h.value) return false;
    }
    return true;
  }

  function syncSubmit() {
    var f = form();
    if (!f) return;
    var btn = f.querySelector(".primary-button");
    if (btn) btn.disabled = !isComplete();
  }

  function selectPill(name, value) {
    var group = document.querySelector('.choice-group[data-field="' + name + '"]');
    if (!group) return;
    var pills = group.querySelectorAll(".choice");
    for (var i = 0; i < pills.length; i += 1) {
      var pill = pills[i];
      var isYes = pill.textContent.trim() === (window.GS_YES || "Yes");
      var match = (value === "yes" && isYes) || (value === "no" && !isYes);
      pill.classList.toggle("selected", match);
      pill.setAttribute("aria-pressed", match ? "true" : "false");
    }
    var h = hidden(name);
    if (h) h.value = value;
  }

  window.gsChoose = function (btn, value) {
    var group = btn.closest(".choice-group");
    if (!group) return;
    selectPill(group.getAttribute("data-field"), value);
    syncSubmit();
  };

  window.gsOpenDemo = function () {
    var picker = document.getElementById("gs-demo");
    if (picker) picker.hidden = false;
  };

  window.gsCloseDemo = function () {
    var picker = document.getElementById("gs-demo");
    if (picker) picker.hidden = true;
  };

  window.gsApplyDemo = function (key) {
    var data = DEMOS[key];
    if (!data) return;
    var f = form();
    if (f) {
      NUMERIC.forEach(function (name) {
        var field = f.querySelector('input[name="' + name + '"]');
        if (field) field.value = data[name] == null ? "" : data[name];
      });
    }
    selectPill("family_history", data.family_history ? "yes" : "no");
    selectPill("smoking", data.smoking ? "yes" : "no");
    selectPill("physical_activity", data.physical_activity === "yes" ? "yes" : "no");
    window.gsCloseDemo();
    syncSubmit();
  };

  window.gsReset = function () {
    var f = form();
    if (!f) return;
    NUMERIC.forEach(function (name) {
      var field = f.querySelector('input[name="' + name + '"]');
      if (field) field.value = "";
    });
    QUESTIONS.forEach(function (name) {
      var h = hidden(name);
      if (h) h.value = "";
      var group = document.querySelector('.choice-group[data-field="' + name + '"]');
      if (!group) return;
      var pills = group.querySelectorAll(".choice");
      for (var i = 0; i < pills.length; i += 1) {
        pills[i].classList.remove("selected");
        pills[i].setAttribute("aria-pressed", "false");
      }
    });
    syncSubmit();
  };

  window.gsSwitchLang = function () {
    var next = document.documentElement.lang === "ar" ? "en" : "ar";
    var params = new URLSearchParams();
    params.set("next_lang", next);
    var f = form();
    if (f) {
      NUMERIC.forEach(function (name) {
        var field = f.querySelector('input[name="' + name + '"]');
        if (field && field.value) params.set(name, field.value);
      });
      QUESTIONS.forEach(function (name) {
        var h = hidden(name);
        if (h && h.value) params.set(name, h.value);
      });
    } else {
      var editForm = document.getElementById("gs-edit");
      if (editForm) {
        params.set("page", "results");
        new FormData(editForm).forEach(function (value, key) {
          if (value) params.set(key, value);
        });
      }
    }
    window.location.href = "/lang?" + params.toString();
  };

  window.gsEdit = function () {
    var editForm = document.getElementById("gs-edit");
    if (editForm) editForm.submit();
  };

  window.gsSubmit = function () {
    if (!isComplete()) {
      syncSubmit();
      return false;
    }
    return true;
  };

  document.addEventListener("DOMContentLoaded", function () {
    var stored = null;
    try {
      stored = localStorage.getItem("gs-theme");
    } catch (e) {
      stored = null;
    }
    if (stored) applyTheme(stored);

    var fields = inputs();
    for (var i = 0; i < fields.length; i += 1) {
      fields[i].addEventListener("input", syncSubmit);
    }
    syncSubmit();

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") window.gsCloseDemo();
    });
  });
})();
