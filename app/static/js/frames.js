// frame labelling tools; the page stays savable if this file fails to load
(function () {
  var form = document.getElementById("frame-form");
  if (!form) return;
  var lists = JSON.parse(document.getElementById("frame-options").textContent);
  var selects = Array.prototype.slice.call(form.querySelectorAll("select[data-list]"));
  var labelSelects = form.querySelectorAll('select[name="label_id"]');
  var wordSelects = form.querySelectorAll('select[name="word_id"]');
  var submitting = false;
  // Bootstrap animates every scroll; on this long table that can override a jump to a row
  document.documentElement.style.scrollBehavior = "auto";

  // build each option list once, then clone it into the selects
  var templates = {};
  Object.keys(lists).forEach(function (key) {
    var fragment = document.createDocumentFragment();
    fragment.appendChild(new Option("", ""));
    lists[key].forEach(function (item) {
      fragment.appendChild(new Option(item[1], item[0]));
    });
    templates[key] = fragment;
  });

  function fill(select) {
    if (select.dataset.filled) return;
    var value = select.value;
    select.textContent = "";
    select.appendChild(templates[select.dataset.list].cloneNode(true));
    select.value = value;
    select.dataset.filled = "1";
  }

  function setValue(select, value) {
    // the option must exist first, or the select would not be submitted at all
    fill(select);
    select.value = value;
  }

  // fill selects only when they come near the screen or get used
  if ("IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        fill(entry.target);
        observer.unobserve(entry.target);
      });
    }, { rootMargin: "600px 0px" });
    selects.forEach(function (select) { observer.observe(select); });
  } else {
    selects.forEach(fill);
  }
  ["focusin", "pointerdown", "touchstart"].forEach(function (name) {
    form.addEventListener(name, function (event) {
      if (event.target.dataset && event.target.dataset.list) fill(event.target);
    }, { passive: true });
  });

  function isDirty() {
    return selects.some(function (select) { return select.value !== select.dataset.initial; });
  }

  // label timeline: runs of equal label values (IDs, not names: "ma" and "mā" differ)
  var track = document.getElementById("label-track");
  var labelNames = {};
  var wordNames = {};
  lists.label.forEach(function (item) { labelNames[item[0]] = item[1]; });
  lists.word.forEach(function (item) { wordNames[item[0]] = item[1]; });
  var rows = Array.prototype.map.call(labelSelects, function (select) { return select.closest("tr"); });
  var runs = [];
  var signature = null;
  var current = -1;

  function nameOf(value, names) {
    return names[value] !== undefined ? names[value] : value;
  }

  function describe(run) {
    var where = run.first === run.last ? "frame " + (run.first + 1) : "frames " + (run.first + 1) + " to " + (run.last + 1);
    return (run.value === "" ? "Unlabelled" : nameOf(run.value, labelNames)) + ", " + where;
  }

  function buildTrack() {
    if (!track) return;
    var found = [];
    for (var i = 0; i < labelSelects.length; i++) {
      var value = labelSelects[i].value;
      if (found.length && found[found.length - 1].value === value) found[found.length - 1].last = i;
      else found.push({ value: value, first: i, last: i });
    }
    var next = found.map(function (run) { return run.value + ":" + run.first; }).join(",") + "/" + labelSelects.length;
    if (next === signature) return;
    signature = next;
    runs = found;
    var list = track.querySelector("ol");
    var scrolled = list.scrollLeft;
    var fragment = document.createDocumentFragment();
    found.forEach(function (run) {
      var item = document.createElement("li");
      item.style.flexGrow = run.last - run.first + 1;
      var button = document.createElement("button");
      button.type = "button";
      if (run.value === "") item.className = button.className = "is-empty";
      button.dataset.first = run.first;
      button.setAttribute("aria-label", describe(run));
      button.title = describe(run);
      var name = document.createElement("b");
      name.textContent = run.value === "" ? "unlabelled" : nameOf(run.value, labelNames);
      var start = document.createElement("small");
      start.textContent = run.first + 1;
      button.appendChild(name);
      button.appendChild(start);
      item.appendChild(button);
      fragment.appendChild(item);
    });
    list.textContent = "";
    list.appendChild(fragment);
    list.scrollLeft = scrolled;
    track.hidden = labelSelects.length === 0;
    measure();
  }

  // keeps the preview and jumped-to rows clear of the sticky track and save bar
  function measure() {
    if (!track) return;
    var height = track.offsetHeight + 8;
    document.documentElement.style.setProperty("--track-h", height + "px");
    document.documentElement.style.scrollPaddingTop = height + "px";
    var bar = form.querySelector(".save-bar");
    if (bar) document.documentElement.style.scrollPaddingBottom = bar.offsetHeight + 8 + "px";
  }

  function markSegment() {
    if (!track) return;
    var buttons = track.querySelectorAll("button");
    runs.forEach(function (run, index) {
      if (current >= run.first && current <= run.last) buttons[index].setAttribute("aria-current", "true");
      else buttons[index].removeAttribute("aria-current");
    });
  }

  // large preview of the selected frame (wide screens)
  var wide = window.matchMedia("(min-width: 992px)");
  var preview = document.getElementById("preview-image");
  var missing = document.getElementById("preview-missing");

  function describeCurrent() {
    if (!preview || current < 0) return;
    var label = labelSelects[current].value;
    var word = wordSelects[current].value;
    document.getElementById("preview-label").textContent = label === "" ? "Unlabelled" : nameOf(label, labelNames);
    document.getElementById("preview-detail").textContent = "Frame " + (current + 1) + " of " + rows.length +
      " · word: " + (word === "" ? "none" : nameOf(word, wordNames));
  }

  function selectRow(index) {
    if (index < 0 || index === current) return;
    if (current >= 0) rows[current].classList.remove("is-current");
    current = index;
    rows[current].classList.add("is-current");
    markSegment();
    if (!preview || !wide.matches) return;
    var thumb = rows[current].querySelector("img");
    missing.hidden = true;
    preview.hidden = false;
    preview.alt = "Frame " + (current + 1);
    preview.src = thumb.getAttribute("src");
    describeCurrent();
  }

  if (preview) {
    preview.addEventListener("error", function () {
      preview.hidden = true;
      missing.hidden = false;
      missing.textContent = "Image file missing";
    });
    preview.addEventListener("load", function () {
      preview.hidden = false;
      missing.hidden = true;
    });
  }

  // a broken thumbnail says so instead of showing an empty box
  form.addEventListener("error", function (event) {
    var button = event.target.closest && event.target.closest(".thumb");
    if (button) button.classList.add("is-missing");
  }, true);
  Array.prototype.forEach.call(form.querySelectorAll(".thumb img"), function (image) {
    // errors that happened before this script ran; a deferred lazy image is not "complete"
    if (image.complete && image.getAttribute("src") && image.naturalWidth === 0) {
      image.parentNode.classList.add("is-missing");
    }
  });

  form.addEventListener("focusin", function (event) {
    var row = event.target.closest("tbody tr");
    if (row) selectRow(rows.indexOf(row));
  });

  // preview on wide screens, dialog on phones
  form.addEventListener("click", function (event) {
    var thumb = event.target.closest(".thumb, img.img-thumbnail");
    if (!thumb) return;
    var image = thumb.tagName === "IMG" ? thumb : thumb.querySelector("img");
    selectRow(rows.indexOf(thumb.closest("tr")));
    if (wide.matches && preview) return;
    var large = document.getElementById("frame");
    large.src = image.getAttribute("src");
    large.alt = "Frame " + (current + 1);
    var dialog = document.getElementById("myModal");
    // give keyboard users their place back when the dialog closes
    dialog.addEventListener("hidden.bs.modal", function () { thumb.focus({ preventScroll: true }); }, { once: true });
    bootstrap.Modal.getOrCreateInstance(dialog).show();
  });

  if (track) {
    track.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-first]");
      if (!button) return;
      var index = Number(button.dataset.first);
      // instant: Bootstrap turns on smooth scrolling, too slow over hundreds of rows
      rows[index].scrollIntoView({ block: "start", behavior: "instant" });
      labelSelects[index].focus({ preventScroll: true });
      selectRow(index);
    });
    window.addEventListener("resize", measure);
  }

  // many changes at once (range, restore) redraw only once
  var scheduled = false;
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(function () {
      scheduled = false;
      refresh();
    });
  }

  function refresh() {
    var empty = 0;
    for (var i = 0; i < labelSelects.length; i++) {
      if (labelSelects[i].value === "") empty++;
    }
    document.getElementById("unlabelled").textContent = empty;
    document.getElementById("unsaved").classList.toggle("d-none", !isDirty());
    buildTrack();
    markSegment();
    describeCurrent();
  }

  // range tool
  var from = document.getElementById("range-from");
  var to = document.getElementById("range-to");
  var rangeLabel = document.getElementById("range-label");
  var rangeWord = document.getElementById("range-word");
  var message = document.getElementById("range-message");
  lists.label.forEach(function (item) { rangeLabel.add(new Option(item[1], item[0])); });
  lists.word.forEach(function (item) { rangeWord.add(new Option(item[1], item[0])); });

  function applyRange() {
    var first = Number(from.value);
    var last = Number(to.value);
    var total = labelSelects.length;
    if (!Number.isInteger(first) || !Number.isInteger(last) || first < 1 || last > total || first > last) {
      message.textContent = "Enter a range between 1 and " + total + " (From must not be greater than To).";
      return;
    }
    if (!rangeLabel.value && !rangeWord.value) {
      message.textContent = "Choose a label and/or a word.";
      return;
    }
    for (var i = first - 1; i < last; i++) {
      // a blank choice leaves that column untouched
      if (rangeLabel.value) setValue(labelSelects[i], rangeLabel.value);
      if (rangeWord.value) setValue(wordSelects[i], rangeWord.value);
    }
    message.textContent = "Applied to frames " + first + " to " + last + ". Press Save to keep the changes.";
    schedule();
  }

  document.getElementById("range-apply").addEventListener("click", applyRange);
  [from, to].forEach(function (input) {
    input.addEventListener("keydown", function (event) {
      // Enter must not save the whole form
      if (event.key === "Enter") {
        event.preventDefault();
        applyRange();
      }
    });
  });

  // copy from previous row, blank values are not copied over
  form.addEventListener("click", function (event) {
    var button = event.target.closest(".copy-prev");
    if (!button) return;
    var row = button.closest("tr");
    var previous = row.previousElementSibling;
    ["label_id", "word_id"].forEach(function (name) {
      var source = previous.querySelector('select[name="' + name + '"]');
      if (source.value) setValue(row.querySelector('select[name="' + name + '"]'), source.value);
    });
    schedule();
  });

  form.addEventListener("change", function (event) {
    if (event.target.name === "label_id" || event.target.name === "word_id") schedule();
  });
  form.addEventListener("submit", function () { submitting = true; });
  window.addEventListener("pageshow", function () {
    submitting = false;
    refresh();
  });
  window.addEventListener("beforeunload", function (event) {
    if (submitting || !isDirty()) return;
    event.preventDefault();
    event.returnValue = "";
  });

  document.getElementById("range-tool").classList.remove("d-none");
  Array.prototype.forEach.call(form.querySelectorAll(".copy-prev"), function (button) {
    button.classList.remove("d-none");
  });
  refresh();
  if (wide.matches) selectRow(rows.length ? 0 : -1);
})();
