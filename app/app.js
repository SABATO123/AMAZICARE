fetch("/api/appointments")
  .then((response) => {
    if (!response.ok) throw new Error("Availability is temporarily unavailable.");
    return response.json();
  })
  .then(({appointments}) => {
    const cards = document.getElementById("appointments");
    for (const slot of appointments) {
      const article = document.createElement("article");
      article.className = "card";
      for (const [label, value] of [
        ["Clinic", slot.clinic], ["Service", slot.service],
        ["Date", slot.date], ["Time", slot.time]
      ]) {
        const row = document.createElement("p");
        const key = document.createElement("span");
        key.className = "label";
        key.textContent = label;
        const detail = document.createElement("span");
        detail.textContent = value;
        row.append(key, detail);
        article.append(row);
      }
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = slot.availability;
      article.append(badge);
      cards.append(article);
    }
    document.getElementById("status").textContent =
      `${appointments.length} demo appointments`;
  })
  .catch(() => {
    document.getElementById("status").textContent =
      "Availability is temporarily unavailable.";
  });
