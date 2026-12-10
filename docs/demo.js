const storageKey = "jiyeon-bench-bolt-demo-v1";
const transitions = {
  "Pending review": ["Accepted", "Declined"],
  Accepted: ["Completed"],
  Completed: [],
  Declined: [],
};
const feedback = document.getElementById("feedback");
const form = document.getElementById("intake");
let repairs = [];
function announce(message) {
  feedback.textContent = message;
  feedback.className = "feedback";
}
try {
  const saved = JSON.parse(localStorage.getItem(storageKey) || "[]");
  if (
    !Array.isArray(saved) ||
    !saved.every(
      (item) =>
        item &&
        Number.isSafeInteger(item.id) &&
        typeof item.rider === "string" &&
        typeof item.problem === "string" &&
        ["city", "road", "other"].includes(item.bike_type) &&
        typeof item.preferred_day === "string" &&
        Object.hasOwn(transitions, item.status),
    )
  ) {
    throw new Error("Invalid demo data");
  }
  repairs = saved;
} catch {
  announce(
    "Saved demo data could not be loaded. New inquiries will start a fresh queue.",
  );
}
function save(next) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(next));
  } catch {
    announce(
      "Your browser could not save this change. Allow site storage and try again.",
    );
    return false;
  }
  repairs = next;
  render();
  return true;
}
function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}
function render() {
  const queue = document.getElementById("queue");
  const filter = document.getElementById("filter").value;
  queue.replaceChildren();
  const visible = repairs
    .filter((item) => !filter || item.status === filter)
    .slice()
    .sort((a, b) => b.id - a.id);
  if (!visible.length)
    queue.append(
      element(
        "p",
        "No inquiries in this view. Create one above to try the workflow.",
        "empty",
      ),
    );
  for (const repair of visible) {
    const card = element("article", "", "detail");
    card.append(
      element("h3", "#" + repair.id + " · " + repair.rider),
      element(
        "span",
        repair.status,
        "status " + repair.status.toLowerCase().replaceAll(" ", "-"),
      ),
      element("p", repair.problem),
      element(
        "p",
        repair.bike_type +
          " bike · Preferred day " +
          (repair.preferred_day || "unspecified"),
      ),
    );
    for (const status of transitions[repair.status]) {
      const label = {
        Accepted: "Accept",
        Declined: "Decline",
        Completed: "Mark completed",
      }[status];
      const button = element("button", label);
      button.setAttribute("aria-label", label + " inquiry " + repair.id);
      button.addEventListener("click", () => {
        if (
          save(
            repairs.map((item) =>
              item.id === repair.id ? { ...item, status } : item,
            ),
          )
        )
          announce("Inquiry #" + repair.id + " is now " + status + ".");
      });
      card.append(button, document.createTextNode(" "));
    }
    queue.append(card);
  }
}
form.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  for (const key of Object.keys(data)) data[key] = data[key].trim();
  if (
    !data.rider ||
    !data.problem ||
    data.problem.length > 240 ||
    data.preferred_day.length > 40 ||
    !["city", "road", "other"].includes(data.bike_type)
  ) {
    announce(
      "Enter a rider label, a problem of 1–240 characters, and a preferred day of up to 40 characters.",
    );
    return;
  }
  const id = Math.max(0, ...repairs.map((item) => item.id)) + 1;
  if (save([...repairs, { ...data, id, status: "Pending review" }])) {
    form.reset();
    announce(
      "Repair inquiry #" +
        id +
        " saved. Status is Pending review. This is not an appointment confirmation.",
    );
  }
});
document.getElementById("filter").addEventListener("change", render);
render();
