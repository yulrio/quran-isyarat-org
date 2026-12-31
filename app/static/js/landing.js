// landing page: show one signer at a time and move to the next every few seconds
(function () {
  var controls = document.querySelector(".lp-signers");
  if (!controls) return;

  var takes = document.querySelectorAll(".lp-take");
  var buttons = controls.querySelectorAll("button[data-index]");
  var strip = controls.closest(".lp-strip");
  var current = 0;
  var held = false;
  var timer;
  // people who ask for less motion switch signers by hand only
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function show(index) {
    current = index;
    takes.forEach(function (take, i) {
      take.classList.toggle("is-active", i === index);
    });
    buttons.forEach(function (button, i) {
      button.setAttribute("aria-pressed", i === index ? "true" : "false");
    });
  }

  // (re)start the countdown, so a chosen signer gets its full turn
  function rotate() {
    clearInterval(timer);
    if (still) return;
    timer = setInterval(function () {
      if (!held && !document.hidden) show((current + 1) % takes.length);
    }, 4000);
  }

  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      show(Number(button.dataset.index));
      rotate();
    });
  });
  // do not switch while someone is looking closely
  var reel = strip.querySelector(".lp-reel");
  reel.addEventListener("mouseenter", function () { held = true; });
  reel.addEventListener("mouseleave", function () { held = false; });
  reel.addEventListener("focusin", function () { held = true; });
  reel.addEventListener("focusout", function () { held = false; });

  controls.hidden = false;
  rotate();
})();
