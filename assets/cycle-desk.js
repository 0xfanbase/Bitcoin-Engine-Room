/* cycle-desk.js -- paints the public cycle clock, and a private desk that
 * never leaves the browser. The sentence, the phase, and the windows come
 * from data/cycle_clock.json. Bands typed here stay in localStorage.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else {
    var BER = (root.BER = root.BER || {});
    BER.desk = api;
    if (typeof document !== "undefined") {
      document.addEventListener("DOMContentLoaded", function () {
        api.mount();
      });
    }
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var STORAGE_KEY = "ber.desk.v1";

  function phaseLabel(phase) {
    return String(phase || "")
      .replace(/_/g, " ")
      .toUpperCase();
  }

  function parseBands(text) {
    if (!text) return [];
    return text
      .split(/[^0-9.]+/)
      .map(function (part) {
        return Number(part);
      })
      .filter(function (n) {
        return isFinite(n) && n > 0;
      })
      .sort(function (a, b) {
        return a - b;
      });
  }

  function formatUsd(n) {
    if (!isFinite(n)) return "–";
    return "$" + Math.round(n).toLocaleString("en-US");
  }

  function deskSentence(clock, input) {
    var bands = parseBands(input && input.bands);
    var coins = Number(input && input.coins);
    if (!bands.length) {
      return "No private bands stored. The public clock does not know a position.";
    }
    var phase = clock && clock.phase ? clock.phase : "unknown";
    var trough = clock && clock.top_window && clock.top_window.computable ? clock.top_window.trough_date : "none";
    var illustration = clock && clock.stepped_multiple_illustration;
    var multiple = illustration && illustration.multiple != null ? illustration.multiple.toFixed(2) + "×" : "unavailable";
    var text =
      "Phase is " +
      phase +
      ". Designated trough: " +
      trough +
      ". First private band is " +
      formatUsd(bands[0]) +
      ". The stepped-down multiple, n=" +
      ((illustration && illustration.n) || "?") +
      ", is " +
      multiple +
      " and is not a forecast.";
    if (phase === "unconfirmed_past_window" || phase === "unconfirmed_early" || phase === "confirmed_trough_open") {
      text += " This phase has no add rule.";
    }
    if (isFinite(coins) && coins > 0) {
      text += " At that band, that coin count would mark " + formatUsd(coins * bands[0]) + ".";
    }
    return text;
  }

  function loadInput() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : { bands: "", coins: "" };
    } catch (err) {
      return { bands: "", coins: "" };
    }
  }

  function renderPublic(clock) {
    var sentence = document.getElementById("cycle-sentence");
    if (sentence) sentence.textContent = clock.sentence;
    var phase = document.getElementById("cycle-phase");
    if (phase) phase.textContent = phaseLabel(clock.phase) + " · as of " + clock.as_of;
    var figures = document.getElementById("cycle-figures");
    if (figures) {
      figures.textContent = "";
      (clock.figures || []).forEach(function (fig) {
        var cell = document.createElement("div");
        var value = document.createElement("div");
        value.className = "value numeral";
        value.textContent = fig.value;
        var label = document.createElement("div");
        label.className = "label";
        label.textContent = fig.label;
        cell.appendChild(value);
        cell.appendChild(label);
        figures.appendChild(cell);
      });
    }
    var note = document.getElementById("cycle-amplitude-note");
    if (note) note.textContent = clock.amplitude_note || "";
    var windowCopy = document.getElementById("cycle-window-copy");
    if (windowCopy) windowCopy.textContent = clock.window_copy || "";
    var tbody = document.getElementById("cycle-amplitude-tbody");
    if (tbody) {
      tbody.textContent = "";
      (clock.peak_to_low.samples || []).forEach(function (sample) {
        addRow(tbody, [sample.peak_date, sample.low_date, String(sample.days), sample.drawdown_pct.toFixed(1) + "% down", "yes"]);
      });
      (clock.low_to_peak.samples || []).forEach(function (sample) {
        addRow(tbody, [
          sample.low_date,
          sample.high_date,
          String(sample.days),
          sample.multiple.toFixed(2) + "×",
          sample.high_confirmed ? "yes" : "no",
        ]);
      });
    }
    var chart = document.getElementById("cycle-clock-chart");
    if (chart) {
      chart.setAttribute(
        "aria-label",
        "Cycle clock. Phase " + phaseLabel(clock.phase) + ". Day " + clock.days_since_high + " since the high. Drawdown " + clock.drawdown_pct + " percent."
      );
    }
  }

  function addRow(tbody, cells) {
    var tr = document.createElement("tr");
    cells.forEach(function (text, i) {
      var td = document.createElement("td");
      if (i > 1) td.className = "numeral";
      td.textContent = text;
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  }

  function mount() {
    var sentence = document.getElementById("cycle-sentence");
    fetch("data/cycle_clock.json")
      .then(function (response) {
        if (!response.ok) throw new Error("cycle clock HTTP " + response.status);
        return response.json();
      })
      .then(function (clock) {
        renderPublic(clock);
        var bands = document.getElementById("desk-bands");
        var coins = document.getElementById("desk-coins");
        var out = document.getElementById("desk-out");
        var clear = document.getElementById("desk-clear");
        if (!bands || !out) return;
        var form = document.getElementById("cycle-desk-form");
        if (form) form.addEventListener("submit", function (event) { event.preventDefault(); });
        var saved = loadInput();
        bands.value = saved.bands || "";
        if (coins) coins.value = saved.coins || "";
        var paint = function () {
          var input = { bands: bands.value, coins: coins ? coins.value : "" };
          try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(input));
          } catch (err) {
            /* private mode: the sentence still renders, it just will not persist */
          }
          out.textContent = deskSentence(clock, input);
        };
        bands.addEventListener("input", paint);
        if (coins) coins.addEventListener("input", paint);
        if (clear) {
          clear.addEventListener("click", function () {
            bands.value = "";
            if (coins) coins.value = "";
            try {
              localStorage.removeItem(STORAGE_KEY);
            } catch (err) {}
            paint();
          });
        }
        paint();
      })
      .catch(function () {
        if (sentence) sentence.textContent = "Cycle clock unavailable. The daily file did not load.";
      });
  }

  return { deskSentence: deskSentence, parseBands: parseBands, mount: mount, renderPublic: renderPublic };
});
