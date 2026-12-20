import { $, api, field } from "./common";
$("login").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("/api/dev/session", "POST", { pin: field("pin").value });
    location.reload();
  } catch (err) {
    field("pin").value = "";
    $("feedback").textContent = String(err).includes("Locked")
      ? "Incorrect PIN."
      : String(err);
  }
};
