"use strict";
document.querySelectorAll("[data-copy]").forEach((button) => {
  button.addEventListener("click", async () => {
    const input = button.parentElement.querySelector("input");
    input.select();
    try { await navigator.clipboard.writeText(input.value); } catch { document.execCommand("copy"); }
    button.querySelector("span").textContent = "Copied";
  });
});

// Show value boxes only when needed, with a running total. The server still validates.
document.querySelectorAll("form.split").forEach((form) => {
  const type = form.querySelector("[name=split_type]");
  if (!type || !form.querySelector(".hint")) return;
  const update = () => {
    const equal = type.value === "equal";
    let sum = 0;
    form.querySelectorAll(".row").forEach((row) => {
      const value = row.querySelector(".value");
      value.hidden = equal;
      value.placeholder = type.value === "percentage" ? "%" : "amount";
      const tick = row.querySelector("[type=checkbox]");
      const counted = tick ? tick.checked : row.querySelector("[name=new_name]").value.trim();
      if (counted) sum += Math.round(Number(value.value || 0) * 100);
    });
    const goal = type.value === "percentage" ? 100 : Number(form.querySelector("[name=amount]").value || 0);
    form.querySelector(".hint").textContent = equal ? "Split equally between the ticked people."
      : `Entered ${sum / 100} of ${goal}. Left: ${(Math.round(goal * 100) - sum) / 100}`;
  };
  form.addEventListener("input", update);
  const add = form.querySelector("[data-add-row]");
  if (add) {
    add.hidden = false;
    add.addEventListener("click", () => {
      const list = form.querySelector(".new-people");
      const row = list.firstElementChild.cloneNode(true);
      row.querySelectorAll("input").forEach((input) => { input.value = ""; });
      list.append(row);
      update();
    });
  }
  update();
});
