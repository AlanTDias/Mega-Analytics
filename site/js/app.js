const aviso = document.querySelector(".aviso");

new ResizeObserver(() => {
  document.body.style.setProperty("--altura-aviso", `${aviso.offsetHeight}px`);
}).observe(aviso);
