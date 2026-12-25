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

// Pop-up alerts for new notifications while the app is open.
const shell = document.querySelector("[data-feed]");
if (shell) {
  const key = `cleantally-last-${shell.dataset.user}`;
  const toast = (item) => {
    let stack = document.querySelector(".toasts");
    if (!stack) {
      stack = Object.assign(document.createElement("div"), { className: "toasts" });
      stack.setAttribute("aria-live", "polite");
      document.body.append(stack);
    }
    const link = Object.assign(document.createElement("a"), { className: "toast", href: shell.dataset.inbox });
    link.append(Object.assign(document.createElement("strong"), { textContent: item.title }),
                Object.assign(document.createElement("span"), { textContent: item.message }));
    stack.append(link);
    setTimeout(() => link.remove(), 9000);
    if (window.Notification && Notification.permission === "granted" && document.hidden) {
      new Notification(item.title, { body: item.message });
    }
  };
  const poll = async () => {
    try {
      const after = sessionStorage.getItem(key) ?? -1;
      const response = await fetch(`${shell.dataset.feed}?after=${after}`);
      if (!response.ok || response.redirected) return;
      const data = await response.json();
      sessionStorage.setItem(key, data.last);
      data.items.forEach(toast);
      const nav = document.querySelector('.sidebar a[aria-label="Notifications"]');
      let badge = nav.querySelector(".badge");
      if (data.unread && !badge) badge = nav.appendChild(Object.assign(document.createElement("span"), { className: "badge" }));
      if (badge) { badge.textContent = data.unread; badge.hidden = !data.unread; }
    } catch { /* offline or server stopped: try again next time */ }
  };
  poll();
  setInterval(poll, 10000);
}

const alerts = document.querySelector("[data-alerts]");
if (alerts && window.Notification && Notification.permission === "default") {
  alerts.hidden = false;
  alerts.addEventListener("click", async () => {
    if ((await Notification.requestPermission()) !== "default") alerts.hidden = true;
  });
}
