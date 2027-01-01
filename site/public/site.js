"use strict";
// The picture follows whichever part of the night you're reading.
const stage = document.querySelector(".stage"), frames = [...stage.querySelectorAll("img")];
const turn = (n) => { frames.forEach((f) => f.classList.toggle("on", f.dataset.at === n)); stage.classList.toggle("morning", n === "4"); };
const seen = new IntersectionObserver((list) => { for (const e of list) if (e.isIntersecting) turn(e.target.dataset.frame); }, { rootMargin: "-50% 0px -50% 0px" });
document.querySelectorAll(".step").forEach((s) => seen.observe(s));

const tabs = [...document.querySelectorAll("[role=tab]")], view = document.getElementById("view"), shot = view.querySelector("img"), says = view.querySelector("figcaption");
function pick(tab, focus) {
  for (const t of tabs) { const on = t === tab; t.setAttribute("aria-selected", on); t.tabIndex = on ? 0 : -1; }
  shot.src = tab.dataset.src; shot.alt = `The ${tab.textContent} page in Afterdark`; says.textContent = tab.dataset.say; view.setAttribute("aria-labelledby", tab.id);
  if (focus) tab.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener("click", () => pick(t));
  t.addEventListener("keydown", (ev) => { const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[ev.key]; if (to !== undefined) { ev.preventDefault(); pick(tabs[(to + tabs.length) % tabs.length], true); } });
});
