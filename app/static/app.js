"use strict";
document.querySelectorAll("[data-copy]").forEach((button) => {
  button.addEventListener("click", async () => {
    const input = button.parentElement.querySelector("input");
    input.select();
    try { await navigator.clipboard.writeText(input.value); } catch { document.execCommand("copy"); }
    button.textContent = "Copied ✓";
  });
});

// Show value boxes only when needed, with a running total. The server still validates.
document.querySelectorAll("form.split").forEach((form) => {
  const type = form.querySelector("[name=split_type]");
  if (!type) return;
  const update = () => {
    const equal = type.value === "equal";
    let sum = 0;
    form.querySelectorAll(".row").forEach((row) => {
      const value = row.querySelector(".value");
      value.hidden = equal;
      value.placeholder = type.value === "percentage" ? "%" : "amount";
      if (row.querySelector("[type=checkbox]").checked) sum += Math.round(Number(value.value || 0) * 100);
    });
    const goal = type.value === "percentage" ? 100 : Number(form.querySelector("[name=amount]").value || 0);
    form.querySelector(".hint").textContent = equal ? "Split equally between the ticked people."
      : `Entered ${sum / 100} of ${goal}. Left: ${(Math.round(goal * 100) - sum) / 100}`;
  };
  form.addEventListener("input", update);
  update();
});
