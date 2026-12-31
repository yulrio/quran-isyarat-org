// landing page: show one signer at a time and move to the next every few seconds
(function () {
  var controls = document.querySelector(".lp-signers");
  if (!controls) return;

  var takes = document.querySelectorAll(".lp-take");
  var buttons = controls.querySelectorAll("button[data-index]");
  var pause = controls.querySelector(".lp-pause");
  var strip = controls.closest(".lp-strip");
  var current = 0;
  var held = false;
  // people who ask for less motion start paused
  var paused = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function show(index) {
    current = index;
    takes.forEach(function (take, i) {
      take.classList.toggle("is-active", i === index);
    });
    buttons.forEach(function (button, i) {
      button.setAttribute("aria-pressed", i === index ? "true" : "false");
    });
  }

  function label() {
    pause.textContent = paused ? "Play" : "Pause";
  }

  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      // a chosen signer stays on screen
      paused = true;
      label();
      show(Number(button.dataset.index));
    });
  });
  pause.addEventListener("click", function () {
    paused = !paused;
    label();
    // react at once instead of waiting for the next tick
    if (!paused) show((current + 1) % takes.length);
  });
  // do not switch while someone is looking closely
  var reel = strip.querySelector(".lp-reel");
  reel.addEventListener("mouseenter", function () { held = true; });
  reel.addEventListener("mouseleave", function () { held = false; });
  reel.addEventListener("focusin", function () { held = true; });
  reel.addEventListener("focusout", function () { held = false; });

  controls.hidden = false;
  label();
  setInterval(function () {
    if (!paused && !held && !document.hidden) show((current + 1) % takes.length);
  }, 4000);
})();
