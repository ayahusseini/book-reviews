document.addEventListener("DOMContentLoaded", function () {
    document
      .querySelectorAll(".markdown-body, .poem-body")
      .forEach(function (element) {
        renderMathInElement(element, {
          delimiters: [
            { left: "$$", right: "$$", display: true },
            { left: "$", right: "$", display: false }
          ]
        });
    });
  });
});