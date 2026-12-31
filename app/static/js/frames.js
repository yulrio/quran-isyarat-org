// frame labelling tools; the page stays savable if this file fails to load
(function () {
  var form = document.getElementById("frame-form");
  if (!form) return;
  var lists = JSON.parse(document.getElementById("frame-options").textContent);
  var selects = Array.prototype.slice.call(form.querySelectorAll("select[data-list]"));
  var labelSelects = form.querySelectorAll('select[name="label_id"]');
  var wordSelects = form.querySelectorAll('select[name="word_id"]');
  var submitting = false;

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

  function refresh() {
    var empty = 0;
    for (var i = 0; i < labelSelects.length; i++) {
      if (labelSelects[i].value === "") empty++;
    }
    document.getElementById("unlabelled").textContent = empty;
    document.getElementById("unsaved").classList.toggle("d-none", !isDirty());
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
    refresh();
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
    refresh();
  });

  form.addEventListener("change", function (event) {
    if (event.target.name === "label_id" || event.target.name === "word_id") refresh();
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
})();
