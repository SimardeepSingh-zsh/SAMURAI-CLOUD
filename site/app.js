// Copy buttons for the "Run it yourself" commands. The page works without
// this script; the buttons stay hidden if it doesn't run.
(function () {
  "use strict";

  var status = document.querySelector(".copy-status");

  function announce(message) {
    if (status) {
      status.textContent = message;
    }
  }

  function selectText(element) {
    var range = document.createRange();
    range.selectNodeContents(element);
    var selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  document.querySelectorAll("button[data-copy]").forEach(function (button) {
    var target = document.getElementById(button.getAttribute("data-copy"));
    if (!target) {
      return;
    }
    var label = button.textContent;
    var timer;
    button.hidden = false;

    button.addEventListener("click", function () {
      var text = target.textContent.trim();
      var done = function () {
        button.textContent = "Copied";
        announce("Commands copied to the clipboard.");
        clearTimeout(timer);
        timer = setTimeout(function () {
          button.textContent = label;
        }, 2000);
      };

      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done, function () {
          selectText(target);
          announce("Copying isn't allowed here. The commands are selected, so press Ctrl+C or Cmd+C.");
        });
      } else {
        selectText(target);
        announce("The commands are selected. Press Ctrl+C or Cmd+C to copy them.");
      }
    });
  });
})();
